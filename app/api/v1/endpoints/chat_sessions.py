"""
Chat Session management endpoints
"""

import logging
import uuid
import time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.chat_session import ChatSession
from app.models.message import Message
from app.models.tenant import Tenant
from app.models.tenant_site import TenantSite
from app.models.tenant_user import TenantUser
from app.models.widget_api_key import WidgetApiKey
from app.schemas.chat_session import ChatSessionCreate, ChatSessionResponse
from app.schemas.message import MessageCreate, ChatMessageResponse
from app.services.ai_service import ai_service

logger = logging.getLogger(__name__)
router = APIRouter()


def validate_widget_api_key(x_api_key: str, db: Session) -> Optional[int]:
    """Validate widget API key and return tenant_id"""
    if not x_api_key:
        return None
    
    # Query the widget_api_keys table
    api_key_record = db.query(WidgetApiKey).filter(
        WidgetApiKey.api_key == x_api_key,
        WidgetApiKey.is_active == True
    ).first()
    
    if api_key_record:
        return api_key_record.tenant_id
    
    return None


@router.post("/", response_model=ChatSessionResponse, status_code=201)
def create_chat_session(
    session_data: ChatSessionCreate, 
    db: Session = Depends(get_db),
    x_api_key: str = Header(None)
):
    """Create a new chat session"""
    
    # Check if using API key authentication
    if x_api_key:
        tenant_id = validate_widget_api_key(x_api_key, db)
        if not tenant_id:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        # Override tenant_id from API key
        session_data.tenant_id = tenant_id
        logger.info(f"Creating chat session for tenant: {tenant_id} (via API key)")
    else:
        logger.info(f"Creating chat session for tenant: {session_data.tenant_id}")
    
    # Validate tenant exists
    tenant = db.query(Tenant).filter(Tenant.id == session_data.tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Validate tenant_site_id if provided
    if session_data.tenant_site_id:
        tenant_site = db.query(TenantSite).filter(
            TenantSite.id == session_data.tenant_site_id,
            TenantSite.tenant_id == session_data.tenant_id
        ).first()
        if not tenant_site:
            raise HTTPException(status_code=404, detail="Tenant site not found or doesn't belong to tenant")
    
    # Validate tenant_user_id if provided
    if session_data.tenant_user_id:
        tenant_user = db.query(TenantUser).filter(
            TenantUser.id == session_data.tenant_user_id,
            TenantUser.tenant_id == session_data.tenant_id
        ).first()
        if not tenant_user:
            raise HTTPException(status_code=404, detail="Tenant user not found or doesn't belong to tenant")
    
    # Generate unique session key
    session_key = str(uuid.uuid4())
    
    
    
    # Create new chat session
    chat_session = ChatSession(
        tenant_id=session_data.tenant_id,
        tenant_site_id=session_data.tenant_site_id,
        tenant_user_id=session_data.tenant_user_id,
        session_key=session_key,
        status='active',
        session_metadata=session_data.metadata
    )
    
    db.add(chat_session)
    db.commit()
    db.refresh(chat_session)
    
    # Convert binary UUID back to string for response and handle metadata field mapping
    session_dict = {
        "id": chat_session.id,
        "tenant_id": chat_session.tenant_id,
        "tenant_site_id": chat_session.tenant_site_id,
        "tenant_user_id": chat_session.tenant_user_id,
        "session_key": chat_session.session_key,
        "status": chat_session.status,
        "started_at": chat_session.started_at,
        "ended_at": chat_session.ended_at,
        "created_at": chat_session.created_at,
        "modified_at": chat_session.modified_at,
        "metadata": chat_session.session_metadata,
    }
    
    response_data = ChatSessionResponse(**session_dict)
    
    logger.info(f"Created chat session: {chat_session.id} with key: {session_key}")
    return response_data


@router.post("/{session_key}/messages", response_model=ChatMessageResponse, status_code=201)
def send_message(
    session_key: str, 
    message_data: MessageCreate, 
    db: Session = Depends(get_db),
    x_api_key: str = Header(None)
):
    """Send a message and get AI response"""
    logger.info(f"Sending message to session: {session_key}")
    
    # Validate API key if provided
    if x_api_key:
        tenant_id = validate_widget_api_key(x_api_key, db)
        if not tenant_id:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        # Verify session belongs to the API key's tenant
        chat_session = db.query(ChatSession).filter(
            ChatSession.session_key == session_key,
            ChatSession.tenant_id == tenant_id
        ).first()
        
        if not chat_session:
            raise HTTPException(status_code=404, detail="Chat session not found")
    else:
        # Find the chat session (existing behavior)
        chat_session = db.query(ChatSession).filter(ChatSession.session_key == session_key).first()
        if not chat_session:
            raise HTTPException(status_code=404, detail="Chat session not found")
    
    # Check if session is active
    if chat_session.status != 'active':
        raise HTTPException(status_code=400, detail="Chat session is not active")
    
    start_time = time.time()
    
    # Step 1: Save user message
    user_message = Message(
        session_id=chat_session.id,
        role='user',
        content=message_data.content
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)
    
    # Step 2: Generate AI response using AI service
    ai_response_data = ai_service.generate_response(message_data.content, chat_session)
    
    # Calculate latency
    latency_ms = int((time.time() - start_time) * 1000)
    
    # Step 3: Save AI message
    ai_message = Message(
        session_id=chat_session.id,
        role='assistant',
        content=ai_response_data["content"],
        model=ai_response_data["model"],
        input_tokens=ai_response_data.get("input_tokens", 0),
        output_tokens=ai_response_data.get("output_tokens", 0),
        latency_ms=latency_ms
    )
    db.add(ai_message)
    db.commit()
    db.refresh(ai_message)
    
    logger.info(f"Message exchange completed for session: {session_key}")
    
    # Return both messages with source information
    return ChatMessageResponse(
        user_message=user_message,
        assistant_message=ai_message,
        context_chunks=ai_response_data.get("context_chunks", 0),
        source_urls=ai_response_data.get("source_urls", [])
    )



