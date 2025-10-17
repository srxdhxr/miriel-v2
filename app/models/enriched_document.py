"""
Enriched Document model for AI-enhanced content storage
"""

from sqlalchemy import Column, BigInteger, String, Text, DateTime, ForeignKey, Index, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from .base import Base


class EnrichedDocument(Base):
    __tablename__ = "enriched_documents"
    
    id = Column(BigInteger, primary_key=True, index=True)
    document_id = Column(BigInteger, ForeignKey("documents.id"), nullable=False)
    tenant_site_id = Column(BigInteger, ForeignKey("tenant_sites.id"), nullable=False)
    scraped_url = Column(String(2048), nullable=False)
    url_hash = Column(String(64), nullable=False)
    title = Column(String(500))
    page_metadata = Column(JSON)    # Original metadata + enrichment metadata + enriched_file_location
    created_at = Column(DateTime, default=func.current_timestamp())
    updated_at = Column(DateTime, default=func.current_timestamp(), onupdate=func.current_timestamp())
    
    # Relationships
    document = relationship("Document")
    tenant_site = relationship("TenantSite")
    
    # Indexes for better query performance
    __table_args__ = (
        Index('idx_enriched_tenant_site', 'tenant_site_id'),
        Index('idx_enriched_url_hash', 'url_hash'),
        Index('idx_enriched_document', 'document_id'),
    )
