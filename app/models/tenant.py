"""
Tenant model for multi-tenancy support
"""

from sqlalchemy import Column, BigInteger, String, Enum, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from .base import Base


class Tenant(Base):
    """Tenant model for multi-tenancy"""
    __tablename__ = "tenants"
    
    id = Column(BigInteger, primary_key=True, index=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    slug = Column(String(255), nullable=False, unique=True, index=True)
    status = Column(
        Enum('active', 'inactive', 'deleted', name='tenant_status'),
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
    users = relationship("TenantUser", back_populates="tenant")
    sites = relationship("TenantSite", back_populates="tenant")
    chat_sessions = relationship("ChatSession", back_populates="tenant")
    widget_api_keys = relationship("WidgetApiKey", back_populates="tenant")
