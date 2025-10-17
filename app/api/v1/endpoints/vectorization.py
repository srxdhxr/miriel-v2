"""
Simple Vectorization endpoints
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.tenant import Tenant
from app.services.vectorization_service import vectorization_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/create/{tenant_id}")
def create_vector_store(
    tenant_id: int,
    db: Session = Depends(get_db)
):
    """Create vector store for a tenant from document chunks"""
    logger.info(f"Creating vector store for tenant: {tenant_id}")
    
    # Validate tenant exists
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Check tenant is active
    if tenant.status != 'active':
        raise HTTPException(status_code=400, detail="Tenant is not active")
    
    try:
        # Create vector store
        result = vectorization_service.create_vector_store(tenant_id, db)
        
        return {
            "tenant_id": tenant_id,
            "status": result["status"],
            "total_chunks": result.get("total_chunks", 0),
            "path": result.get("path", "")
        }
        
    except Exception as e:
        logger.error(f"Error creating vector store for tenant {tenant_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error creating vector store: {str(e)}")


@router.get("/load/{tenant_id}")
def load_vector_store(
    tenant_id: int,
    db: Session = Depends(get_db)
):
    """Load vector store for a tenant"""
    logger.info(f"Loading vector store for tenant: {tenant_id}")
    
    # Validate tenant exists
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    try:
        index, metadata = vectorization_service.load_vector_store(tenant_id)
        
        if index is None or metadata is None:
            raise HTTPException(status_code=404, detail="Vector store not found")
        
        return {
            "tenant_id": tenant_id,
            "status": "loaded",
            "total_vectors": index.ntotal,
            "total_chunks": len(metadata)
        }
        
    except Exception as e:
        logger.error(f"Error loading vector store for tenant {tenant_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error loading vector store: {str(e)}")


@router.delete("/delete/{tenant_id}")
def delete_vector_store(
    tenant_id: int,
    db: Session = Depends(get_db)
):
    """Delete vector store for a tenant"""
    logger.info(f"Deleting vector store for tenant: {tenant_id}")
    
    # Validate tenant exists
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    try:
        success = vectorization_service.delete_vector_store(tenant_id)
        
        if success:
            return {"message": "Vector store deleted successfully", "tenant_id": tenant_id}
        else:
            raise HTTPException(status_code=404, detail="Vector store not found")
            
    except Exception as e:
        logger.error(f"Error deleting vector store for tenant {tenant_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error deleting vector store: {str(e)}")


@router.get("/health")
def vectorization_health_check():
    """Health check for vectorization service"""
    return {
        "status": "healthy",
        "service": "Simple Vectorization Service",
        "model": vectorization_service.model_name,
        "dimension": vectorization_service.dimension
    }
