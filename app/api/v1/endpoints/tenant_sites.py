"""
Tenant Sites management endpoints
"""

import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.models.tenant_site import TenantSite
from app.models.tenant_user import TenantUser
from app.api.dependencies.auth import get_current_active_user, require_admin
from app.schemas.tenant_site import (
    TenantSiteCreate,
    TenantSiteUpdate,
    TenantSiteResponse,
    TenantSiteList,
    TenantSiteDelete,
    TenantSiteBulkCreate,
    TenantSiteBulkResponse,
    TenantSiteStats
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/", response_model=TenantSiteList)
def get_tenant_sites(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    status_filter: Optional[str] = Query(None, description="Filter by status"),
    search: Optional[str] = Query(None, description="Search in site URLs and descriptions"),
    current_user: TenantUser = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get all tenant sites for the current user's tenant
    
    Supports pagination, filtering by status, and search functionality.
    """
    logger.info(f"🔍 Getting tenant sites for tenant: {current_user.tenant_id}")
    
    try:
        # Base query filtered by tenant
        query = db.query(TenantSite).filter(
            TenantSite.tenant_id == current_user.tenant_id
        )
        
        # Apply status filter
        if status_filter:
            query = query.filter(TenantSite.status == status_filter)
        
        # Apply search filter
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                TenantSite.site_url.ilike(search_term) |
                TenantSite.description.ilike(search_term)
            )
        
        # Get total count
        total = query.count()
        
        # Apply pagination and ordering
        sites = query.order_by(TenantSite.created_at.desc()).offset(skip).limit(limit).all()
        
        # Calculate pagination metadata
        page = (skip // limit) + 1
        has_next = (skip + limit) < total
        has_prev = skip > 0
        
        logger.info(f"✅ Found {total} sites for tenant {current_user.tenant_id}")
        
        return TenantSiteList(
            sites=sites,
            total=total,
            page=page,
            per_page=limit,
            has_next=has_next,
            has_prev=has_prev
        )
        
    except Exception as e:
        logger.error(f"❌ Error getting tenant sites: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve tenant sites"
        )


@router.post("/", response_model=TenantSiteResponse, status_code=201)
def create_tenant_site(
    site_data: TenantSiteCreate,
    current_user: TenantUser = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Create a new tenant site
    
    Adds a new website URL to the current user's tenant for content scraping.
    """
    logger.info(f"🌐 Creating new site for tenant {current_user.tenant_id}: {site_data.base_url}")
    
    try:
        # Check if URL already exists for this tenant
        existing_site = db.query(TenantSite).filter(
            TenantSite.tenant_id == current_user.tenant_id,
            TenantSite.base_url == str(site_data.base_url)
        ).first()
        
        if existing_site:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This URL already exists for your tenant"
            )
        
        # Create new tenant site
        new_site = TenantSite(
            tenant_id=current_user.tenant_id,
            base_url=str(site_data.base_url),
            status='active'
        )
        
        db.add(new_site)
        db.commit()
        db.refresh(new_site)
        
        logger.info(f"✅ Created site {new_site.id} for tenant {current_user.tenant_id}")
        
        return new_site
        
    except HTTPException:
        raise
    except IntegrityError as e:
        db.rollback()
        logger.error(f"❌ Database integrity error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Site URL already exists"
        )
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error creating tenant site: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create tenant site"
        )


@router.get("/{site_id}", response_model=TenantSiteResponse)
def get_tenant_site(
    site_id: int,
    current_user: TenantUser = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get a specific tenant site by ID
    
    Returns the site details if it belongs to the current user's tenant.
    """
    logger.info(f"🔍 Getting site {site_id} for tenant {current_user.tenant_id}")
    
    try:
        site = db.query(TenantSite).filter(
            TenantSite.id == site_id,
            TenantSite.tenant_id == current_user.tenant_id
        ).first()
        
        if not site:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Site not found"
            )
        
        logger.info(f"✅ Found site {site_id}")
        return site
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error getting site {site_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve site"
        )


@router.put("/{site_id}", response_model=TenantSiteResponse)
def update_tenant_site(
    site_id: int,
    site_data: TenantSiteUpdate,
    current_user: TenantUser = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Update a tenant site
    
    Updates the site details if it belongs to the current user's tenant.
    """
    logger.info(f"📝 Updating site {site_id} for tenant {current_user.tenant_id}")
    
    try:
        # Get the site
        site = db.query(TenantSite).filter(
            TenantSite.id == site_id,
            TenantSite.tenant_id == current_user.tenant_id
        ).first()
        
        if not site:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Site not found"
            )
        
        # Check if new URL conflicts with existing URLs (if URL is being updated)
        if site_data.base_url and str(site_data.base_url) != site.base_url:
            existing_site = db.query(TenantSite).filter(
                TenantSite.tenant_id == current_user.tenant_id,
                TenantSite.base_url == str(site_data.base_url),
                TenantSite.id != site_id
            ).first()
            
            if existing_site:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This URL already exists for your tenant"
                )
        
        # Update fields
        update_data = site_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            if field == 'base_url' and value:
                setattr(site, field, str(value))
            else:
                setattr(site, field, value)
        
        db.commit()
        db.refresh(site)
        
        logger.info(f"✅ Updated site {site_id}")
        return site
        
    except HTTPException:
        raise
    except IntegrityError as e:
        db.rollback()
        logger.error(f"❌ Database integrity error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Site URL already exists"
        )
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error updating site {site_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update site"
        )


@router.delete("/{site_id}", response_model=TenantSiteDelete)
def delete_tenant_site(
    site_id: int,
    current_user: TenantUser = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Delete a tenant site
    
    Removes the site if it belongs to the current user's tenant.
    """
    logger.info(f"🗑️ Deleting site {site_id} for tenant {current_user.tenant_id}")
    
    try:
        # Get the site
        site = db.query(TenantSite).filter(
            TenantSite.id == site_id,
            TenantSite.tenant_id == current_user.tenant_id
        ).first()
        
        if not site:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Site not found"
            )
        
        # Delete the site
        db.delete(site)
        db.commit()
        
        logger.info(f"✅ Deleted site {site_id}")
        
        return TenantSiteDelete(
            deleted_site_id=site_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error deleting site {site_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete site"
        )


@router.post("/bulk", response_model=TenantSiteBulkResponse, status_code=201)
def create_bulk_tenant_sites(
    bulk_data: TenantSiteBulkCreate,
    current_user: TenantUser = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Create multiple tenant sites in bulk
    
    Allows creating multiple sites at once with error handling for individual failures.
    """
    logger.info(f"📦 Bulk creating {len(bulk_data.sites)} sites for tenant {current_user.tenant_id}")
    
    created_sites = []
    failed_sites = []
    
    try:
        for i, site_data in enumerate(bulk_data.sites):
            try:
                # Check if URL already exists
                existing_site = db.query(TenantSite).filter(
                    TenantSite.tenant_id == current_user.tenant_id,
                    TenantSite.base_url == str(site_data.base_url)
                ).first()
                
                if existing_site:
                    failed_sites.append({
                        "index": i,
                        "url": str(site_data.base_url),
                        "error": "URL already exists"
                    })
                    continue
                
                # Create new site
                new_site = TenantSite(
                    tenant_id=current_user.tenant_id,
                    base_url=str(site_data.base_url),
                    status='active'
                )
                
                db.add(new_site)
                db.flush()  # Flush to get ID without committing
                created_sites.append(new_site)
                
            except Exception as e:
                failed_sites.append({
                    "index": i,
                    "url": str(site_data.base_url),
                    "error": str(e)
                })
        
        # Commit all successful creations
        if created_sites:
            db.commit()
            # Refresh all created sites
            for site in created_sites:
                db.refresh(site)
        
        logger.info(f"✅ Bulk creation completed: {len(created_sites)} created, {len(failed_sites)} failed")
        
        return TenantSiteBulkResponse(
            created_sites=created_sites,
            failed_sites=failed_sites,
            total_created=len(created_sites),
            total_failed=len(failed_sites)
        )
        
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error in bulk creation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Bulk creation failed"
        )


@router.get("/stats/summary", response_model=TenantSiteStats)
def get_tenant_sites_stats(
    current_user: TenantUser = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get statistics about tenant sites
    
    Returns counts and summary information about the current tenant's sites.
    """
    logger.info(f"📊 Getting site stats for tenant {current_user.tenant_id}")
    
    try:
        # Get total counts by status
        total_sites = db.query(TenantSite).filter(
            TenantSite.tenant_id == current_user.tenant_id
        ).count()
        
        active_sites = db.query(TenantSite).filter(
            TenantSite.tenant_id == current_user.tenant_id,
            TenantSite.status == 'active'
        ).count()
        
        inactive_sites = db.query(TenantSite).filter(
            TenantSite.tenant_id == current_user.tenant_id,
            TenantSite.status == 'inactive'
        ).count()
        
        error_sites = db.query(TenantSite).filter(
            TenantSite.tenant_id == current_user.tenant_id,
            TenantSite.status == 'error'
        ).count()
        
        # Get recent scrape info
        recent_scraped = db.query(TenantSite).filter(
            TenantSite.tenant_id == current_user.tenant_id,
            TenantSite.last_scraped_at.isnot(None)
        ).count()
        
        logger.info(f"✅ Stats retrieved: {total_sites} total sites")
        
        return TenantSiteStats(
            total_sites=total_sites,
            active_sites=active_sites,
            inactive_sites=inactive_sites,
            error_sites=error_sites,
            last_scrape_summary={
                "total_scraped": recent_scraped,
                "never_scraped": total_sites - recent_scraped
            }
        )
        
    except Exception as e:
        logger.error(f"❌ Error getting site stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve site statistics"
        )
