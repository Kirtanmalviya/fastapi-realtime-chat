import json
from typing import Any

from fastapi import Depends, WebSocket, WebSocketDisconnect, APIRouter
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..connection_manager import manager


router = APIRouter()


def create_catch_up_digest(
        offline_messages: list[models.Message],
        db: Session
) -> dict[str, Any] | None:
    
    if not offline_messages:
        return None
    
    missed_count = len(offline_messages)
    
    urgent_keywords = [
        "urgent",
        "important",
        "fast",
        "asap",
        "call",
        "help",
        "emergency"
    ]

    question_starters = [
        "what",
        "why",
        "when",
        "where",
        "who",
        "how",
        "are",
        "is",
        "can",
        "should",
        "do",
        "did",
        "will"
    ]

    question_count = 0
    urgent_count = 0

    questions_waiting = []
    urgent_messages = []
    urgent_from_count = {}

    sender_ids = {
        message.sender_id 
        for message in offline_messages
    }

    users = db.query(models.User).filter(
        models.User.id.in_(sender_ids)
    ).all()

    user_map = {
        user.id: user.username 
        for user in users
    }

    for message in offline_messages:
        content = message.content.lower().strip()

        is_urgent = False

        for keyword in urgent_keywords:
            if keyword in content:
                is_urgent = True
                break
        
        if is_urgent:
            urgent_count += 1
            urgent_from_count[message.sender_id] = urgent_from_count.get(message.sender_id, 0) + 1

            if len(urgent_messages) < 2:
                urgent_messages.append({
                    "sender_id": message.sender_id,
                    "username": user_map.get(
                        message.sender_id,
                        "unknown"
                    ),
                    "content": message.content,
                    "created_at": f"{message.created_at}"
                })
    

        is_question = False

        if "?" in content:
            is_question = True
        
        for word in question_starters:
            if content.startswith(word + " "):
                is_question = True
                break
        
        if is_question:
            question_count += 1

            if len(questions_waiting) < 2:
                questions_waiting.append({
                    "sender_id": message.sender_id,
                    "username": user_map.get(
                        message.sender_id, 
                        "unknown"
                    ),
                    "content": message.content,
                    "created_at": f"{message.created_at}"
                })
    
    urgent_from = []

    for sender_id, count in urgent_from_count.items():
        urgent_from.append({
            "sender_id": sender_id,
            "username": user_map.get(
                sender_id, 
                "unknown"
            ),
            "urgent_count": count
        })
    
    return {
        "type": "catch_up_digest",
        "missed_count": missed_count,
        "question_count": question_count,
        "urgent_count": urgent_count,
        "urgent_from": urgent_from,
        "questions_waiting": questions_waiting,
        "urgent_messages": urgent_messages,
        "latest_message_time": f"{offline_messages[-1].created_at}"
    }

@router.websocket("/ws/{user_id}")
async def websocket_endpoint(
    websocket: WebSocket, 
    user_id: int, 
    db: Session = Depends(get_db)
):
    await manager.connect(user_id, websocket)

    offline_messages = db.query(models.Message).filter(
        models.Message.receiver_id == user_id, 
        models.Message.is_read == False
    ).order_by(
        models.Message.created_at.asc()
    ).all()

    digest = create_catch_up_digest(
        offline_messages,
        db
    )

    if digest:
        payload = schemas.CatchUpDigestEvent(
            **digest
        )

        await websocket.send_text(
            payload.model_dump_json()
        )

    for message in offline_messages:
        payload = schemas.OfflineMessageEvent(
            type="offline_message",
            sender_id=message.sender_id,
            content=message.content,
            message_received_at=message.created_at
        )

        await websocket.send_text(payload.model_dump_json())


    try:
        while True:
            data = await websocket.receive_text()

            try:
                message_data = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Invalid JSON format"
                }))
                continue

            if not isinstance(message_data, dict):
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Payload must be a JSON object"
                }))
                continue

            event_type = message_data.get("type")

            if not event_type:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Event type is required"
                }))
                continue
        
            if event_type == "send_message":
                receiver_id = message_data.get("receiver_id")
                content = message_data.get("content")

                if receiver_id is None or content is None:
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "message": "receiver_id and content are required"
                    }))
                    continue

                receiver = db.query(models.User).filter(models.User.id == receiver_id).first()

                if not receiver:
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "message": "Receiver user does not exist"
                    }))
                    continue
                
                if not isinstance(content, str):
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "message": "Message content must be text"
                    }))
                    continue

                content = content.strip()

                if not content:
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "message": "Message cannot be empty"
                    }))
                    continue

                new_message = models.Message(
                    sender_id=user_id,
                    is_read=manager.is_online(receiver_id),
                    receiver_id=receiver_id,
                    content=content,
                )

                db.add(new_message)
                db.commit()
                db.refresh(new_message)

                if manager.is_online(receiver_id):
                    payload = schemas.LiveMessageEvent(
                        type="live_message",
                        sender_id = user_id,
                        receiver_id = receiver_id,
                        content = content,
                        message_created_at = new_message.created_at
                    )

                    await manager.send_personal_message(
                        payload.model_dump_json(),
                        receiver_id
                    )
            else:
                await websocket.send_text(json.dumps({
                    "type" : "error",
                    "message" : "Unsupported event type"
                }))
                continue

    except WebSocketDisconnect:
        manager.disconnect(user_id)