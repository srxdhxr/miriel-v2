"""
Document enrichment endpoints
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.tenant_site import TenantSite
from app.models.enriched_document import EnrichedDocument
from app.schemas.enriched_document import (
    EnrichmentRequest, 
    EnrichmentResponse, 
    EnrichedDocumentListResponse
)
from app.services.enrichment_service import EnrichmentService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/enrich", response_model=EnrichmentResponse, status_code=201)
def enrich_documents(
    enrichment_data: EnrichmentRequest,
    db: Session = Depends(get_db)
):
    """Enrich all documents for a tenant using AI"""
    
    # Validate tenant exists and has sites
    tenant_sites = db.query(TenantSite).filter(
        TenantSite.tenant_id == enrichment_data.tenant_id,
        TenantSite.status == 'active'
    ).all()
    
    if not tenant_sites:
        raise HTTPException(
            status_code=404, 
            detail="No active tenant sites found for this tenant"
        )
    
    try:
        # Initialize enrichment service
        enrichment_service = EnrichmentService()
        
        # Enrich documents for tenant
        result = enrichment_service.enrich_tenant_documents(
            tenant_id=enrichment_data.tenant_id,
            db=db
        )
        
        if not result["success"]:
            raise HTTPException(
                status_code=500,
                detail=f"Enrichment failed: {result['error']}"
            )
        
        logger.info(f"Enrichment completed for tenant {enrichment_data.tenant_id}")
        
        return EnrichmentResponse(
            message="Documents enriched successfully",
            tenant_id=enrichment_data.tenant_id,
            documents_processed=result["documents_processed"],
            documents_enriched=result["documents_enriched"],
            documents_failed=result["documents_failed"],
            duration_seconds=result["duration_seconds"]
        )
        
    except Exception as e:
        logger.error(f"Error during enrichment: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Enrichment failed: {str(e)}"
        )


@router.get("/tenant/{tenant_id}", response_model=EnrichedDocumentListResponse)
def get_enriched_documents(
    tenant_id: int,
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    """Get all enriched documents for a tenant"""
    
    # Validate tenant exists
    tenant_sites = db.query(TenantSite).filter(
        TenantSite.tenant_id == tenant_id
    ).first()
    
    if not tenant_sites:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Get enriched documents
    documents = db.query(EnrichedDocument).join(TenantSite).filter(
        TenantSite.tenant_id == tenant_id
    ).offset(skip).limit(limit).all()
    
    # Get total count
    total_count = db.query(EnrichedDocument).join(TenantSite).filter(
        TenantSite.tenant_id == tenant_id
    ).count()
    
    return EnrichedDocumentListResponse(
        documents=documents,
        total_count=total_count,
        tenant_id=tenant_id
    )