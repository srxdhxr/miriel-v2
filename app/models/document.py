"""
Document model for scraped content storage
"""

from sqlalchemy import Column, BigInteger, String, Text, DateTime, ForeignKey, Index, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from .base import Base


class Document(Base):
    __tablename__ = "documents"
    
    id = Column(BigInteger, primary_key=True, index=True)
    tenant_site_id = Column(BigInteger, ForeignKey("tenant_sites.id"), nullable=False)
    scraped_url = Column(String(2048), nullable=False)
    url_hash = Column(String(64), nullable=False)
    title = Column(String(500))
    #raw_content = Column(Text)
    #normalized_content = Column(Text)
    #structured_content = Column(JSON)
    page_metadata = Column(JSON)
    created_at = Column(DateTime, default=func.current_timestamp())
    updated_at = Column(DateTime, default=func.current_timestamp(), onupdate=func.current_timestamp())
    
    # Relationships
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")
    tenant_site = relationship("TenantSite", back_populates="documents")