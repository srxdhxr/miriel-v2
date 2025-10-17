"""
Pydantic schemas for Widget API Key model
"""

from datetime import datetime
from pydantic import BaseModel, Field


class WidgetApiKeyResponse(BaseModel):
    """Schema for widget API key response"""
    id: int
    tenant_id: int
    api_key: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class WidgetApiKeyCreate(BaseModel):
    """Schema for creating a widget API key"""
    tenant_id: int = Field(..., description="Tenant ID for the API key")
