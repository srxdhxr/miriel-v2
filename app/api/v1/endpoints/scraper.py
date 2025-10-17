"""
Website scraping endpoints (synchronous only)
"""

import logging
import json
import os
import hashlib
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.models.tenant_site import TenantSite
from app.models.document import Document

from app.schemas.document import ScrapeRequest, ScrapeResponse, DocumentResponse
from app.services.scraper_service import scraper_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/scrape", response_model=ScrapeResponse, status_code=201)
def scrape_website(
    scrape_data: ScrapeRequest,
    db: Session = Depends(get_db)
):
    """Scrape a website and store content in documents table"""
    
    # Validate tenant site exists
    tenant_site = db.query(TenantSite).filter(TenantSite.tenant_id == scrape_data.tenant_id).first()
    if not tenant_site:
        raise HTTPException(status_code=404, detail="Tenant site not found")
    
    # Check if tenant site is active
    if tenant_site.status != 'active':
        raise HTTPException(status_code=400, detail="Tenant site is not active")

    
    try:
        # Perform scraping
        scrape_result = scraper_service.scrape_site(
            tenant_site=tenant_site
        )
        
        # Process scraped JSON files and save to database
        saved_files = scrape_result.get("saved_files", [])
        storage_path = scrape_result.get("storage_path", "")
        
        saved_documents = []
        documents_created = 0
        documents_updated = 0
        
        for file_path in saved_files:
            try:
                # Read JSON file
                with open(file_path, 'r', encoding='utf-8') as f:
                    content_data = json.load(f)
                
                url = content_data.get('url')
                if not url:
                    logger.warning(f"No URL found in {file_path}, skipping")
                    continue
                
                # Generate URL hash
                url_hash = hashlib.md5(url.encode()).hexdigest()
                
                # Check if document already exists
                existing_doc = db.query(Document).filter(
                    Document.tenant_site_id == tenant_site.id,
                    Document.scraped_url == url
                ).first()
                
                # Prepare page metadata with document location
                page_metadata = {
                    'meta_description': content_data.get('meta_description', ''),
                    'word_count': content_data.get('word_count', 0),
                    'scraped_at': content_data.get('scraped_at', ''),
                    'document_location': file_path
                }
                
                if existing_doc:
                    # Update existing document
                    existing_doc.url_hash = url_hash
                    existing_doc.title = content_data.get("title", "")
                    existing_doc.page_metadata = page_metadata
                    existing_doc.updated_at = func.current_timestamp()
                    
                    saved_documents.append(existing_doc)
                    documents_updated += 1
                    logger.info(f"Updated existing document: {url}")
                else:
                    # Create new document
                    document = Document(
                        tenant_site_id=tenant_site.id,
                        scraped_url=url,
                        url_hash=url_hash,
                        title=content_data.get("title", ""),
                        page_metadata=page_metadata
                    )
                    db.add(document)
                    
                    saved_documents.append(document)
                    documents_created += 1
                    logger.info(f"Created new document: {url}")
                    
            except Exception as e:
                logger.error(f"Error processing file {file_path}: {e}")
                continue
        
        # Commit all changes
        db.commit()
        
        # Refresh all documents to get IDs
        for doc in saved_documents:
            db.refresh(doc)
        
        logger.info(f"Scrape completed successfully for site: {tenant_site.base_url}")
        logger.info(f"Created: {documents_created}, Updated: {documents_updated}")
        
        return ScrapeResponse(
            message="Website scraped successfully",
            tenant_site_id=scrape_data.tenant_id,
            pages_scraped=scrape_result.get("pages_scraped", 0),
            documents_created=documents_created,
            documents_updated=documents_updated
        )
        
    except Exception as e:
        logger.error(f"Error during scraping: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")