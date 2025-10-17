"""
Pydantic schemas for enriched documents
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel
from datetime import datetime


class EnrichmentRequest(BaseModel):
    """Request to enrich documents for a tenant"""
    tenant_id: int


class EnrichmentResponse(BaseModel):
    """Response from enrichment process"""
    message: str
    tenant_id: int
    documents_processed: int
    documents_enriched: int
    documents_failed: int
    duration_seconds: float


class EnrichedDocumentResponse(BaseModel):
    """Response model for enriched document"""
    id: int
    document_id: int
    tenant_site_id: int
    scraped_url: str
    url_hash: str
    title: Optional[str]
    page_metadata: Optional[Dict[str, Any]]  # Contains enriched_file_location
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True





class EnrichedDocumentListResponse(BaseModel):
    """Response for listing enriched documents"""
    documents: List[EnrichedDocumentResponse]
    total_count: int
    tenant_id: int
