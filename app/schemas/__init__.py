"""
Pydantic schemas for request/response models
"""

from .tenant import TenantCreate, TenantUpdate, TenantResponse, TenantList
from .chat_session import ChatSessionCreate, ChatSessionUpdate, ChatSessionResponse, ChatSessionList
from .message import MessageCreate, MessageResponse, ChatMessageResponse
from .document import DocumentCreate, DocumentUpdate, DocumentResponse, DocumentList, ScrapeRequest, ScrapeResponse

# Import schemas here
# Example: from .user import UserCreate, UserUpdate, UserResponse
# Example: from .post import PostCreate, PostUpdate, PostResponse

__all__ = [
    "TenantCreate", "TenantUpdate", "TenantResponse", "TenantList",
    "ChatSessionCreate", "ChatSessionUpdate", "ChatSessionResponse", "ChatSessionList",
    "MessageCreate", "MessageResponse", "ChatMessageResponse",
    "DocumentCreate", "DocumentUpdate", "DocumentResponse", "DocumentList", "ScrapeRequest", "ScrapeResponse"
]
