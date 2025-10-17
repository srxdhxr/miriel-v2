"""
Message model for chat conversation messages
"""

from sqlalchemy import Column, BigInteger, String, Enum, Text, DateTime, ForeignKey, Integer, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from .base import Base


class Message(Base):
    """Message model for chat conversation messages"""
    __tablename__ = "messages"
    
    id = Column(BigInteger, primary_key=True, index=True, autoincrement=True)
    session_id = Column(BigInteger, ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(
        Enum('user', 'assistant', 'system', 'tool', name='message_role'),
        nullable=False
    )
    content = Column(Text, nullable=True)  # LONGTEXT - full text; for streaming store final concatenated text
    
    # Optional telemetry for observability & cost
    model = Column(String(128), nullable=True)  # e.g., "gpt-4o-mini"
    input_tokens = Column(Integer, nullable=True)
    output_tokens = Column(Integer, nullable=True)
    latency_ms = Column(Integer, nullable=True)
    is_error = Column(Integer, nullable=False, default=0)
    error_type = Column(String(64), nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Ordering & timing
    created_at = Column(
        DateTime,
        nullable=False,
        default=func.current_timestamp(),
        server_default=func.current_timestamp()
    )
    
    # Relationships
    session = relationship("ChatSession", back_populates="messages")

    # Table arguments for indexes
    __table_args__ = (
        Index('idx_messages_session_time', 'session_id', 'created_at'),
        Index('idx_messages_role', 'session_id', 'role'),
    )
