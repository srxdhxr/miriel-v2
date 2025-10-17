"""
Pydantic schemas for Chat Session model
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
import uuid


class ChatSessionBase(BaseModel):
    """Base chat session schema"""
    tenant_site_id: Optional[int] = Field(None, description="ID of the tenant site")
    tenant_user_id: Optional[int] = Field(None, description="ID of the authenticated tenant user")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Session metadata (user_agent, ip, etc.)")


class ChatSessionCreate(ChatSessionBase):
    """Schema for creating a new chat session"""
    tenant_id: int = Field(..., description="Tenant ID for multi-tenancy")


class ChatSessionUpdate(BaseModel):
    """Schema for updating a chat session"""
    status: Optional[str] = Field(None, description="Session status")
    ended_at: Optional[datetime] = Field(None, description="Session end time")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Updated metadata")


class ChatSessionResponse(ChatSessionBase):
    """Schema for chat session response"""
    id: int
    tenant_id: int
    session_key: str
    status: str
    started_at: datetime
    ended_at: Optional[datetime] = None
    created_at: datetime
    modified_at: datetime

    class Config:
        from_attributes = True


class ChatSessionList(BaseModel):
    """Schema for listing chat sessions with pagination"""
    sessions: list[ChatSessionResponse]
    total: int
    page: int
    per_page: int
