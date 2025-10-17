"""
Tenant Site model for website management
"""

from sqlalchemy import Column, BigInteger, String, Enum, DateTime, ForeignKey, LargeBinary, Index, Computed
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from .base import Base


class TenantSite(Base):
    """Tenant Site model for website management"""
    __tablename__ = "tenant_sites"
    
    id = Column(BigInteger, primary_key=True, index=True, autoincrement=True)
    tenant_id = Column(BigInteger, ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    base_url = Column(String(2048), nullable=False)
    
    # Generated binary hash of the URL for compact unique index
    base_url_sha256 = Column(LargeBinary(32), Computed("SHA2(base_url, 256)"), nullable=True)
    
    status = Column(
        Enum('active', 'paused', 'deleted', name='site_status'),
        nullable=False,
        default='active'
    )
    created_at = Column(
        DateTime,
        nullable=False,
        default=func.current_timestamp(),
        server_default=func.current_timestamp()
    )
    modified_at = Column(
        DateTime,
        nullable=False,
        default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
        server_default=func.current_timestamp()
    )
    
    # Relationships
    tenant = relationship("Tenant", back_populates="sites")
    documents = relationship("Document", back_populates="tenant_site")
    chat_sessions = relationship("ChatSession", back_populates="tenant_site")
    scrape_runs = relationship("ScrapeRun", back_populates="tenant_site")
    pipeline_runs = relationship("PipelineRun", back_populates="tenant_site")

    # Table arguments for indexes
    __table_args__ = (
        Index('uq_tenant_site_hash', 'tenant_id', 'base_url_sha256', unique=True),
        Index('idx_tenant_baseurl_prefix', 'tenant_id', 'base_url'),
    )
