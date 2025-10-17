"""
Pipeline Service - Orchestrates pipeline execution
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy.orm import Session

from app.models.pipeline_run import PipelineRun, PipelineStageResult
from app.schemas.pipeline import PipelineRunCreate, PipelineRunResponse, PipelineStageResultResponse
from app.tasks.pipeline import run_pipeline_task


class PipelineService:
    """Service for managing pipeline execution"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_pipeline_run(self, pipeline_data: PipelineRunCreate) -> PipelineRun:
        """Create a new pipeline run record"""
        pipeline_run = PipelineRun(
            tenant_site_id=pipeline_data.tenant_site_id,
            schedule_config=pipeline_data.schedule_config,
            task_id=pipeline_data.task_id,
            pipeline_metadata=pipeline_data.pipeline_metadata,
            status="scheduled",
            scheduled_at=datetime.utcnow()
        )
        
        self.db.add(pipeline_run)
        self.db.commit()
        self.db.refresh(pipeline_run)
        
        return pipeline_run
    
    def start_pipeline(self, tenant_site_id: int, schedule_config: Optional[dict] = None) -> PipelineRun:
        """Start a new pipeline execution"""
        
        # Create pipeline run record
        pipeline_data = PipelineRunCreate(
            tenant_site_id=tenant_site_id,
            schedule_config=schedule_config
        )
        
        pipeline_run = self.create_pipeline_run(pipeline_data)
        
        # Queue the Celery task
        task = run_pipeline_task.delay(pipeline_run.id)
        
        # Update with task ID
        pipeline_run.task_id = task.id
        self.db.commit()
        
        return pipeline_run
    
    def get_pipeline_run(self, pipeline_run_id: int) -> Optional[PipelineRun]:
        """Get pipeline run by ID"""
        return self.db.query(PipelineRun).filter(PipelineRun.id == pipeline_run_id).first()
    
    def get_pipeline_runs_for_site(self, tenant_site_id: int, limit: int = 10) -> List[PipelineRun]:
        """Get recent pipeline runs for a site"""
        return (
            self.db.query(PipelineRun)
            .filter(PipelineRun.tenant_site_id == tenant_site_id)
            .order_by(PipelineRun.scheduled_at.desc())
            .limit(limit)
            .all()
        )
    
    def get_pipeline_status(self, pipeline_run_id: int) -> Optional[dict]:
        """Get current pipeline status with stage details"""
        pipeline_run = self.get_pipeline_run(pipeline_run_id)
        if not pipeline_run:
            return None
        
        # Get stage results
        stage_results = (
            self.db.query(PipelineStageResult)
            .filter(PipelineStageResult.pipeline_run_id == pipeline_run_id)
            .order_by(PipelineStageResult.started_at)
            .all()
        )
        
        return {
            "pipeline_run": self._to_response(pipeline_run),
            "stage_results": [self._stage_to_response(stage) for stage in stage_results],
            "progress": self._calculate_progress(pipeline_run, stage_results)
        }
    
    def _to_response(self, pipeline_run: PipelineRun) -> PipelineRunResponse:
        """Convert pipeline run to response schema"""
        return PipelineRunResponse(
            id=pipeline_run.id,
            tenant_site_id=pipeline_run.tenant_site_id,
            status=pipeline_run.status,
            current_stage=pipeline_run.current_stage,
            task_id=pipeline_run.task_id,
            scheduled_at=pipeline_run.scheduled_at,
            started_at=pipeline_run.started_at,
            completed_at=pipeline_run.completed_at,
            error_message=pipeline_run.error_message,
            schedule_config=pipeline_run.schedule_config,
            pipeline_metadata=pipeline_run.pipeline_metadata
        )
    
    def _stage_to_response(self, stage: PipelineStageResult) -> PipelineStageResultResponse:
        """Convert stage result to response schema"""
        return PipelineStageResultResponse(
            id=stage.id,
            stage_name=stage.stage_name,
            status=stage.status,
            started_at=stage.started_at,
            completed_at=stage.completed_at,
            execution_time_ms=stage.execution_time_ms,
            error_message=stage.error_message
        )
    
    def _calculate_progress(self, pipeline_run: PipelineRun, stage_results: List[PipelineStageResult]) -> dict:
        """Calculate pipeline progress"""
        total_stages = 4  # scraping, enrichment, chunking, vectorization
        completed_stages = len([s for s in stage_results if s.status == "completed"])
        
        if pipeline_run.status == "completed":
            progress_percent = 100
        elif pipeline_run.status == "failed":
            progress_percent = (completed_stages / total_stages) * 100
        else:
            progress_percent = (completed_stages / total_stages) * 100
        
        return {
            "total_stages": total_stages,
            "completed_stages": completed_stages,
            "progress_percent": round(progress_percent, 1),
            "current_stage": pipeline_run.current_stage
        }
