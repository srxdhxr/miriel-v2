"""
Schemas for tenant site management
"""

from pydantic import BaseModel, Field, HttpUrl, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class SiteStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive" 
    ERROR = "error"


class TenantSiteCreate(BaseModel):
    """Schema for creating a new tenant site"""
    base_url: HttpUrl = Field(..., description="Website URL to scrape")
    
    @validator('base_url')
    def validate_url(cls, v):
        """Validate URL format and requirements"""
        url_str = str(v)
        
        # Ensure it's HTTP or HTTPS
        if not url_str.startswith(('http://', 'https://')):
            raise ValueError('URL must start with http:// or https://')
        
        # Basic domain validation
        if len(url_str) < 10:
            raise ValueError('URL appears to be too short')
            
        return v


class TenantSiteUpdate(BaseModel):
    """Schema for updating a tenant site"""
    base_url: Optional[HttpUrl] = Field(None, description="Website URL to scrape")
    status: Optional[SiteStatus] = Field(None, description="Site status")
    
    @validator('base_url')
    def validate_url(cls, v):
        """Validate URL format and requirements"""
        if v is None:
            return v
            
        url_str = str(v)
        
        # Ensure it's HTTP or HTTPS
        if not url_str.startswith(('http://', 'https://')):
            raise ValueError('URL must start with http:// or https://')
        
        # Basic domain validation
        if len(url_str) < 10:
            raise ValueError('URL appears to be too short')
            
        return v


class TenantSiteResponse(BaseModel):
    """Schema for tenant site response"""
    id: int
    tenant_id: int
    base_url: str
    status: SiteStatus
    created_at: datetime
    modified_at: datetime
    
    class Config:
        from_attributes = True


class TenantSiteList(BaseModel):
    """Schema for listing tenant sites"""
    sites: List[TenantSiteResponse]
    total: int
    page: int
    per_page: int
    has_next: bool
    has_prev: bool


class TenantSiteDelete(BaseModel):
    """Schema for tenant site deletion response"""
    success: bool = True
    message: str = "Site deleted successfully"
    deleted_site_id: int


class TenantSiteError(BaseModel):
    """Schema for tenant site error responses"""
    success: bool = False
    message: str
    error_code: Optional[str] = None
    details: Optional[dict] = None


# Bulk operations schemas
class TenantSiteBulkCreate(BaseModel):
    """Schema for creating multiple tenant sites"""
    sites: List[TenantSiteCreate] = Field(..., min_items=1, max_items=10)


class TenantSiteBulkResponse(BaseModel):
    """Schema for bulk creation response"""
    success: bool = True
    message: str = "Bulk operation completed"
    created_sites: List[TenantSiteResponse]
    failed_sites: List[dict] = []
    total_created: int
    total_failed: int


# Site statistics schema
class TenantSiteStats(BaseModel):
    """Schema for tenant site statistics"""
    total_sites: int
    active_sites: int
    inactive_sites: int
    error_sites: int
    last_scrape_summary: dict
