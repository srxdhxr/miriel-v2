"""
Scrape Run model for tracking scraping operations
"""

from sqlalchemy import Column, BigInteger, String, Enum, DateTime, ForeignKey, Integer, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from .base import Base


class ScrapeRun(Base):
    """Scrape Run model for tracking scraping operations"""
    __tablename__ = "scrape_runs"
    
    id = Column(BigInteger, primary_key=True, index=True, autoincrement=True)
    tenant_site_id = Column(BigInteger, ForeignKey("tenant_sites.id", ondelete="CASCADE"), nullable=False)
    run_id = Column(String(36), nullable=False, unique=True, index=True)  # UUID for tracking
    status = Column(
        Enum('pending', 'running', 'completed', 'failed', 'cancelled', name='scrape_status'),
        nullable=False,
        default='pending'
    )
    
    # Scraping parameters
    start_url = Column(String(2048), nullable=True)
    max_pages = Column(Integer, nullable=False, default=10)
    max_depth = Column(Integer, nullable=False, default=10)
    
    # Results
    pages_found = Column(Integer, nullable=False, default=0)
    pages_scraped = Column(Integer, nullable=False, default=0)
    documents_created = Column(Integer, nullable=False, default=0)
    documents_updated = Column(Integer, nullable=False, default=0)
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    
    # Timing
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(
        DateTime,
        nullable=False,
        default=func.current_timestamp(),
        server_default=func.current_timestamp()
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
        server_default=func.current_timestamp()
    )
    
    # Relationships
    tenant_site = relationship("TenantSite", back_populates="scrape_runs")
