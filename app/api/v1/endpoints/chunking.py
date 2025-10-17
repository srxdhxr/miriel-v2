"""
Document chunking endpoints
"""

import logging
import time
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.tenant_site import TenantSite
from app.models.enriched_document import EnrichedDocument
from app.models.document_chunk import DocumentChunk
from app.schemas.chunking import ChunkingRequest, ChunkingResponse
from app.services.chunker_service import chunker_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/chunk", response_model=ChunkingResponse, status_code=201)
def chunk_enriched_documents(
    chunking_data: ChunkingRequest,
    db: Session = Depends(get_db)
):
    """Chunk all enriched documents for a tenant"""
    
    # Validate tenant exists
    tenant_sites = db.query(TenantSite).filter(
        TenantSite.tenant_id == chunking_data.tenant_id
    ).all()
    
    if not tenant_sites:
        raise HTTPException(
            status_code=404, 
            detail="No tenant sites found for this tenant"
        )
    
    try:
        start_time = time.time()
        
        # Get all enriched documents for the tenant
        enriched_docs = db.query(EnrichedDocument).join(TenantSite).filter(
            TenantSite.tenant_id == chunking_data.tenant_id
        ).all()
        
        if not enriched_docs:
            raise HTTPException(
                status_code=404,
                detail="No enriched documents found for this tenant"
            )
        
        logger.info(f"🚀 Starting chunking for tenant {chunking_data.tenant_id}: {len(enriched_docs)} enriched documents")
        
        documents_processed = 0
        chunks_created = 0
        chunks_failed = 0
        
        for enriched_doc in enriched_docs:
            try:
                # Get enriched file location from metadata
                enriched_file_location = None
                if enriched_doc.page_metadata:
                    enriched_file_location = enriched_doc.page_metadata.get('enriched_file_location')
                
                if not enriched_file_location:
                    logger.warning(f"❌ No enriched file location for document {enriched_doc.document_id}")
                    chunks_failed += 1
                    continue
                
                # Clear existing chunks for this document
                db.query(DocumentChunk).filter(
                    DocumentChunk.document_id == enriched_doc.document_id
                ).delete()
                
                # Create new chunks using chunker service
                chunk_data_list = chunker_service.process_enriched_document_for_vectorization(
                    enriched_file_location, 
                    enriched_doc.document_id
                )
                
                if not chunk_data_list:
                    logger.warning(f"❌ No chunks created for document {enriched_doc.document_id}")
                    chunks_failed += 1
                    continue
                
                # Insert chunks into database
                for chunk_data in chunk_data_list:
                    chunk = DocumentChunk(
                        document_id=chunk_data['document_id'],
                        chunk_text=chunk_data['chunk_text'],
                        chunk_normalized=chunk_data['chunk_normalized'],
                        chunk_index=chunk_data['chunk_index'],
                        chunk_type=chunk_data['chunk_type'],
                        token_count=chunk_data['token_count'],
                        chunk_metadata=chunk_data['chunk_metadata']
                    )
                    db.add(chunk)
                    chunks_created += 1
                
                documents_processed += 1
                logger.info(f"✅ Created {len(chunk_data_list)} chunks for document {enriched_doc.document_id}")
                
                # Commit after each document to avoid losing work
                db.commit()
                
            except Exception as e:
                logger.error(f"❌ Error processing enriched document {enriched_doc.id}: {e}")
                chunks_failed += 1
                db.rollback()
                continue
        
        duration = time.time() - start_time
        
        logger.info(f"🎉 Chunking completed for tenant {chunking_data.tenant_id}")
        logger.info(f"📊 Results: {documents_processed} documents, {chunks_created} chunks created, {chunks_failed} failed in {duration:.2f}s")
        
        return ChunkingResponse(
            message="Documents chunked successfully",
            tenant_id=chunking_data.tenant_id,
            documents_processed=documents_processed,
            chunks_created=chunks_created,
            chunks_failed=chunks_failed,
            duration_seconds=duration
        )
        
    except Exception as e:
        logger.error(f"Error during chunking: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=500, 
            detail=f"Chunking failed: {str(e)}"
        )
