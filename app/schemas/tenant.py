"""
Pydantic schemas for Tenant model
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class TenantBase(BaseModel):
    """Base tenant schema with common fields"""
    name: str = Field(..., max_length=255, description="Tenant name")
    slug: str = Field(..., max_length=255, description="Tenant slug for subdomain/lookup")
    status: Optional[str] = Field(default="active", description="Tenant status")


class TenantCreate(TenantBase):
    """Schema for creating a new tenant"""
    pass


class TenantUpdate(BaseModel):
    """Schema for updating a tenant"""
    name: Optional[str] = Field(None, max_length=255, description="Tenant name")
    slug: Optional[str] = Field(None, max_length=255, description="Tenant slug")
    status: Optional[str] = Field(None, description="Tenant status")


class TenantResponse(TenantBase):
    """Schema for tenant response"""
    id: int
    created_at: datetime
    modified_at: datetime

    class Config:
        from_attributes = True  # For Pydantic v2 (was orm_mode in v1)


class TenantList(BaseModel):
    """Schema for listing tenants with pagination"""
    tenants: list[TenantResponse]
    total: int
    page: int
    per_page: int
