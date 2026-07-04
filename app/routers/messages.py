from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db
from ..connection_manager import manager
from datetime import datetime
from sqlalchemy import or_,and_

router = APIRouter()

@router.get(
        "/conversations/{user_id}", 
        response_model=schemas.ConversationListResponse
)
def fetch_conversations(
    user_id: int,
    db: Session = Depends(get_db)
):
    
    conversations = db.query(models.Message).filter(
        or_(
            models.Message.sender_id == user_id,
            models.Message.receiver_id == user_id
        )
    ).order_by(
        models.Message.created_at.desc()
    ).all()

    seen_users = set()
    conversation_list = []

    for convo in conversations:
        other_user_id = (
            convo.sender_id 
            if user_id == convo.receiver_id 
            else convo.receiver_id
        )

        if other_user_id not in seen_users:
            seen_users.add(other_user_id)

            conversation_list.append({
                "other_user_id" : other_user_id,
                "last_message" : convo.content,
                "last_message_sender_id" : convo.sender_id,
                "last_message_time" : convo.created_at
            })
            
    if not seen_users:
        return {
            "conversations": []
        }
    
    users = db.query(models.User).filter(
        models.User.id.in_(seen_users)
    ).all()

    user_map = {
        user.id : user.username 
        for user in users
    }

    unread_messages = db.query(models.Message).filter(
        models.Message.receiver_id == user_id,
        models.Message.sender_id.in_(seen_users),
        models.Message.is_read == False
    ).all()

    unread_map = {}

    for message in unread_messages:
        unread_map[message.sender_id] = (
            unread_map.get(message.sender_id,0) + 1
        )
    
    for conversation in conversation_list:
        other_user_id = conversation["other_user_id"]

        conversation["other_username"] = user_map.get(
            other_user_id,
            "unknown"
        )

        conversation["is_online"] = manager.is_online(
            other_user_id
        )

        conversation["unread_count"] = unread_map.get(
            other_user_id,
            0
        )

    return {
        "conversations" : conversation_list
    }


@router.get(
        "/messages/{user1_id}/{user2_id}", 
        response_model=schemas.MessageHistoryResponse
)
def fetch_messages(
    user1_id: int, 
    user2_id:int, 
    limit: int = 20,
    before_time: datetime | None = None,
    db: Session = Depends(get_db)
):
    
    message_query = db.query(models.Message).filter(
        or_(
            and_(
                models.Message.sender_id == user1_id, 
                models.Message.receiver_id == user2_id
            ),
            and_(
                models.Message.sender_id == user2_id, 
                models.Message.receiver_id == user1_id
            )
        )
    )

    if before_time:
        message_query = message_query.filter(
            models.Message.created_at < before_time
        )
    
    messages = message_query.order_by(
        models.Message.created_at.desc()
        ).limit(
            limit+1
        ).all()
    
    has_more = len(messages) > limit

    messages = messages[:limit]
    messages.reverse()

    next_before_time = None
    
    if messages:
        next_before_time = messages[0].created_at
    
    db.query(models.Message).filter(
        models.Message.sender_id == user2_id,
        models.Message.receiver_id == user1_id,
        models.Message.is_read == False
    ).update(
        {models.Message.is_read: True},
        synchronize_session=False
    )

    db.commit()
    
    return {
        "messages" : messages,
        "has_more" : has_more,
        "next_before_time" : next_before_time
    }


