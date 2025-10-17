"""
Pydantic schemas for vectorization API
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class VectorizationCreateRequest(BaseModel):
    """Request schema for creating a vector store"""
    chunk_size: Optional[int] = Field(default=500, description="Size of text chunks")
    chunk_overlap: Optional[int] = Field(default=50, description="Overlap between chunks")
    
    class Config:
        json_schema_extra = {
            "example": {
                "chunk_size": 500,
                "chunk_overlap": 50
            }
        }


class VectorizationResponse(BaseModel):
    """Response schema for vectorization operations"""
    tenant_id: int
    status: str
    message: str
    total_documents: int
    total_chunks: int
    model_used: Optional[str] = None
    dimension: Optional[int] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "tenant_id": 1,
                "status": "completed",
                "message": "Vector store created successfully",
                "total_documents": 25,
                "total_chunks": 156,
                "model_used": "all-MiniLM-L6-v2",
                "dimension": 384
            }
        }


class VectorSearchRequest(BaseModel):
    """Request schema for vector search"""
    query: str = Field(..., description="Search query text")
    top_k: Optional[int] = Field(default=5, ge=1, le=50, description="Number of results to return")
    score_threshold: Optional[float] = Field(default=0.7, ge=0.0, le=1.0, description="Minimum similarity score")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "How do I reset my password?",
                "top_k": 5,
                "score_threshold": 0.7
            }
        }


class VectorSearchResult(BaseModel):
    """Individual search result"""
    document_id: int
    scraped_url: str
    chunk_index: int
    chunk_text: str
    similarity_score: float
    url_hash: str
    created_at: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": 123,
                "scraped_url": "https://example.com/help/password-reset",
                "chunk_index": 0,
                "chunk_text": "To reset your password, click on the 'Forgot Password' link...",
                "similarity_score": 0.92,
                "url_hash": "abc123def456",
                "created_at": "2024-01-15T11:00:00"
            }
        }


class VectorSearchResponse(BaseModel):
    """Response schema for vector search"""
    query: str
    results: List[VectorSearchResult]
    total_results: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "How do I reset my password?",
                "results": [
                    {
                        "document_id": 123,
                        "scraped_url": "https://example.com/help/password-reset",
                        "chunk_index": 0,
                        "chunk_text": "To reset your password, click on the 'Forgot Password' link...",
                        "similarity_score": 0.92,
                        "url_hash": "abc123def456",
                        "created_at": "2024-01-15T11:00:00"
                    }
                ],
                "total_results": 1
            }
        }


class VectorStoreInfo(BaseModel):
    """Vector store information schema"""
    tenant_id: int
    model_name: str
    dimension: int
    total_vectors: int
    total_documents: int
    created_at: str
    index_type: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "tenant_id": 1,
                "model_name": "all-MiniLM-L6-v2",
                "dimension": 384,
                "total_vectors": 156,
                "total_documents": 25,
                "created_at": "2024-01-15T11:00:00",
                "index_type": "IndexFlatIP"
            }
        }
