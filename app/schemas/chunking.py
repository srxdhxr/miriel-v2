"""
Pydantic schemas for document chunking
"""

from typing import Optional
from pydantic import BaseModel


class ChunkingRequest(BaseModel):
    """Request to chunk enriched documents for a tenant"""
    tenant_id: int


class ChunkingResponse(BaseModel):
    """Response from chunking process"""
    message: str
    tenant_id: int
    documents_processed: int
    chunks_created: int
    chunks_failed: int
    duration_seconds: float
