"""
Chat Session model for conversation management
"""

from sqlalchemy import Column, BigInteger, String, Enum, DateTime, ForeignKey, LargeBinary, JSON, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from .base import Base


class ChatSession(Base):
    """Chat Session model for conversation management"""
    __tablename__ = "chat_sessions"
    
    id = Column(BigInteger, primary_key=True, index=True, autoincrement=True)
    
    # Multi-tenant scoping
    tenant_id = Column(BigInteger, ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    tenant_site_id = Column(BigInteger, ForeignKey("tenant_sites.id", ondelete="SET NULL"), nullable=True)
    tenant_user_id = Column(BigInteger, ForeignKey("tenant_users.id", ondelete="SET NULL"), nullable=True)
    
    # Visitor identity for website users
    session_key = Column(String(36), nullable=False, unique=True)  # public UUID for API calls
    
    # Lifecycle & metadata
    status = Column(
        Enum('active', 'closed', 'expired', 'deleted', name='session_status'),
        nullable=False,
        default='active'
    )
    started_at = Column(
        DateTime,
        nullable=False,
        default=func.current_timestamp(),
        server_default=func.current_timestamp()
    )
    ended_at = Column(DateTime, nullable=True)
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
    session_metadata = Column("metadata", JSON, nullable=True)  # user_agent, ip, page_referrer, custom tags, etc.
    
    # Relationships
    tenant = relationship("Tenant", back_populates="chat_sessions")
    tenant_site = relationship("TenantSite", back_populates="chat_sessions")
    tenant_user = relationship("TenantUser", back_populates="chat_sessions")
    messages = relationship("Message", back_populates="session")

    # Table arguments for indexes
    __table_args__ = (
        Index('uq_session_key', 'session_key', unique=True),
        Index('idx_sessions_tenant_started', 'tenant_id', 'started_at'),
        Index('idx_sessions_site_started', 'tenant_site_id', 'started_at'),
    )
