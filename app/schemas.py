from typing import List, Literal

from pydantic import BaseModel, ConfigDict
from datetime import datetime

class MessageCreate(BaseModel):
    receiver_id: int
    content: str

class MessageResponse(BaseModel):
    id: int
    sender_id: int
    receiver_id: int
    content: str
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class MessageHistoryResponse(BaseModel):
    messages: List[MessageResponse]
    has_more: bool
    next_before_time: datetime | None

class UserCreate(BaseModel):
    username: str

class UserResponse(BaseModel):
    id: int
    username: str

    model_config = ConfigDict(from_attributes=True)

class ConversationResponse(BaseModel):
    other_user_id: int
    other_username: str
    last_message: str
    last_message_sender_id: int
    last_message_time: datetime
    is_online: bool
    unread_count: int

class ConversationListResponse(BaseModel):
    conversations: list[ConversationResponse]

class MessagePreview(BaseModel):
    sender_id: int
    username: str
    content: str
    created_at: datetime

class UrgentSenderSummary(BaseModel):
    sender_id: int
    username: str
    urgent_count: int

class CatchUpDigestEvent(BaseModel):
    type: Literal["catch_up_digest"]
    missed_count: int
    question_count: int
    urgent_count: int
    urgent_from: list[UrgentSenderSummary]
    questions_waiting: list[MessagePreview]
    urgent_messages: list[MessagePreview]
    latest_message_time: datetime

class LiveMessageEvent(BaseModel):
    type: Literal["live_message"]
    sender_id : int
    receiver_id : int
    content: str
    message_created_at: datetime

class OfflineMessageEvent(BaseModel):
    type: Literal["offline_message"]
    sender_id: int
    content: str
    message_received_at: datetime

class ErrorEvent(BaseModel):
    type: Literal["error"]
    message: str