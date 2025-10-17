"""
Pydantic schemas for Message model
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class MessageBase(BaseModel):
    """Base message schema"""
    content: str = Field(..., description="Message content")


class MessageCreate(MessageBase):
    """Schema for creating a new message"""
    pass


class MessageResponse(MessageBase):
    """Schema for message response"""
    id: int
    session_id: int
    role: str
    
    # Optional telemetry fields
    model: Optional[str] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    latency_ms: Optional[int] = None
    is_error: int = 0
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    
    created_at: datetime

    class Config:
        from_attributes = True


class ChatMessageResponse(BaseModel):
    """Schema for chat message exchange (user + assistant messages)"""
    user_message: MessageResponse
    assistant_message: MessageResponse
    context_chunks: int = Field(0, description="Number of context chunks used")
    source_urls: List[str] = Field(default=[], description="Source URLs from vector search")
