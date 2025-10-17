"""
Pipeline API Endpoints
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.database import get_db
from app.models.tenant_user import TenantUser
from app.schemas.pipeline import (
    PipelineRunRequest,
    PipelineRunResponse, 
    PipelineTaskResponse
)
from app.services.pipeline_service import PipelineService

router = APIRouter()


@router.post("/run", response_model=PipelineTaskResponse)
async def start_pipeline(
    request: PipelineRunRequest,
    db: Session = Depends(get_db),
    current_user: TenantUser = Depends(get_current_user)
):
    """Start a new pipeline execution"""
    
    # TODO: Add permission check - user should have access to the tenant_site
    
    pipeline_service = PipelineService(db)
    
    try:
        pipeline_run = pipeline_service.start_pipeline(
            tenant_site_id=request.tenant_site_id,
            schedule_config=request.schedule_config.dict() if request.schedule_config else None
        )
        
        return PipelineTaskResponse(
            task_id=pipeline_run.task_id,
            pipeline_run_id=pipeline_run.id,
            status="scheduled",
            message=f"Pipeline started for tenant site {request.tenant_site_id}"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start pipeline: {str(e)}"
        )


@router.get("/status/{pipeline_run_id}")
async def get_pipeline_status(
    pipeline_run_id: int,
    db: Session = Depends(get_db),
    current_user: TenantUser = Depends(get_current_user)
):
    """Get pipeline execution status and progress"""
    
    pipeline_service = PipelineService(db)
    
    status_data = pipeline_service.get_pipeline_status(pipeline_run_id)
    if not status_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pipeline run not found"
        )
    
    # TODO: Add permission check - user should have access to this pipeline run
    
    return status_data


@router.get("/site/{tenant_site_id}/runs", response_model=List[PipelineRunResponse])
async def get_site_pipeline_runs(
    tenant_site_id: int,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: TenantUser = Depends(get_current_user)
):
    """Get recent pipeline runs for a site"""
    
    # TODO: Add permission check - user should have access to the tenant_site
    
    pipeline_service = PipelineService(db)
    
    pipeline_runs = pipeline_service.get_pipeline_runs_for_site(tenant_site_id, limit)
    
    return [pipeline_service._to_response(run) for run in pipeline_runs]


@router.get("/run/{pipeline_run_id}", response_model=PipelineRunResponse)
async def get_pipeline_run(
    pipeline_run_id: int,
    db: Session = Depends(get_db),
    current_user: TenantUser = Depends(get_current_user)
):
    """Get detailed pipeline run information"""
    
    pipeline_service = PipelineService(db)
    
    pipeline_run = pipeline_service.get_pipeline_run(pipeline_run_id)
    if not pipeline_run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pipeline run not found"
        )
    
    # TODO: Add permission check - user should have access to this pipeline run
    
    return pipeline_service._to_response(pipeline_run)
