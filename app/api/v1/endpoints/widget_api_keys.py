"""
Widget API Key management endpoints
"""

import logging
import secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.tenant import Tenant
from app.models.widget_api_key import WidgetApiKey
from app.schemas.widget_api_key import WidgetApiKeyCreate, WidgetApiKeyResponse

logger = logging.getLogger(__name__)
router = APIRouter()


def generate_api_key() -> str:
    """Generate a secure API key"""
    return f"wgt_{secrets.token_urlsafe(32)}"


@router.post("/", response_model=WidgetApiKeyResponse, status_code=201)
def create_widget_api_key(
    api_key_data: WidgetApiKeyCreate,
    db: Session = Depends(get_db)
):
    """Create a new widget API key for a tenant"""
    logger.info(f"Creating widget API key for tenant: {api_key_data.tenant_id}")
    
    # Validate tenant exists
    tenant = db.query(Tenant).filter(Tenant.id == api_key_data.tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Check if tenant is active
    if tenant.status != 'active':
        raise HTTPException(status_code=400, detail="Tenant is not active")
    
    # Generate unique API key
    api_key = generate_api_key()
    
    # Create widget API key
    widget_api_key = WidgetApiKey(
        tenant_id=api_key_data.tenant_id,
        api_key=api_key,
        is_active=True
    )
    
    db.add(widget_api_key)
    db.commit()
    db.refresh(widget_api_key)
    
    logger.info(f"Created widget API key: {widget_api_key.id} for tenant: {api_key_data.tenant_id}")
    
    return widget_api_key


@router.get("/{tenant_id}", response_model=list[WidgetApiKeyResponse])
def get_widget_api_keys(
    tenant_id: int,
    db: Session = Depends(get_db)
):
    """Get all widget API keys for a tenant"""
    logger.info(f"Getting widget API keys for tenant: {tenant_id}")
    
    # Validate tenant exists
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Get all API keys for tenant
    api_keys = db.query(WidgetApiKey).filter(WidgetApiKey.tenant_id == tenant_id).all()
    
    return api_keys


@router.delete("/{api_key_id}")
def delete_widget_api_key(
    api_key_id: int,
    db: Session = Depends(get_db)
):
    """Delete (deactivate) a widget API key"""
    logger.info(f"Deactivating widget API key: {api_key_id}")
    
    # Find API key
    api_key = db.query(WidgetApiKey).filter(WidgetApiKey.id == api_key_id).first()
    if not api_key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    # Deactivate instead of delete
    api_key.is_active = False
    db.commit()
    
    logger.info(f"Deactivated widget API key: {api_key_id}")
    
    return {"message": "API key deactivated successfully"}
