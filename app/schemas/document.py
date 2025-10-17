"""
Pydantic schemas for Document model
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class DocumentBase(BaseModel):
    """Base document schema"""
    scraped_url: str = Field(..., description="URL that was scraped")
    raw_content: Optional[str] = Field(None, description="Raw HTML content")
    normalized_content: Optional[str] = Field(None, description="Cleaned text content")


class DocumentCreate(DocumentBase):
    """Schema for creating a new document"""
    tenant_site_id: int = Field(..., description="ID of the tenant site")


class DocumentUpdate(BaseModel):
    """Schema for updating a document"""
    raw_content: Optional[str] = Field(None, description="Updated raw content")
    normalized_content: Optional[str] = Field(None, description="Updated normalized content")


class DocumentResponse(DocumentBase):
    """Schema for document response"""
    id: int
    tenant_site_id: int
    url_hash: str
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentList(BaseModel):
    """Schema for listing documents with pagination"""
    documents: list[DocumentResponse]
    total: int
    page: int
    per_page: int


class ScrapeRequest(BaseModel):
    """Schema for scrape request"""
    tenant_id: int = Field(..., description="The unique tenant id")


class ScrapeResponse(BaseModel):
    """Schema for scrape response"""
    message: str
    tenant_site_id: int
    pages_scraped: int
    documents_created: int
    documents_updated: int = Field(default=0, description="Number of documents updated")
