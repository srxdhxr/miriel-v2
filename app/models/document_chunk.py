"""
Document chunk model for storing segmented document content
"""

from sqlalchemy import Column, BigInteger, String, Text, DateTime, ForeignKey, Integer, JSON, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from .base import Base


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    
    id = Column(BigInteger, primary_key=True, index=True)
    document_id = Column(BigInteger, ForeignKey("documents.id"), nullable=False)
    chunk_text = Column(Text, nullable=False)
    chunk_normalized = Column(Text)
    chunk_index = Column(Integer, nullable=False)
    chunk_type = Column(String(50), default='paragraph')
    token_count = Column(Integer)
    chunk_metadata = Column(JSON)
    created_at = Column(DateTime, default=func.current_timestamp())
    
    # Relationships
    document = relationship("Document", back_populates="chunks")