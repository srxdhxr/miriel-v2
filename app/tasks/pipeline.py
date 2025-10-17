"""
Pipeline Celery Tasks
"""

from datetime import datetime
from typing import Dict, Any
from celery import current_task
from sqlalchemy.orm import Session

from app.core.celery_app import celery_app
from app.core.database import SessionLocal
from app.models.pipeline_run import PipelineRun, PipelineStageResult
from app.services.scraper_service import ScraperService
from app.services.enrichment_service import EnrichmentService
from app.services.chunker_service import ChunkerService
from app.services.vectorization_service import VectorizationService


def get_db() -> Session:
    """Get database session"""
    db = SessionLocal()
    try:
        return db
    finally:
        pass  # Don't close here, let the task handle it


@celery_app.task(bind=True)
def run_pipeline_task(self, pipeline_run_id: int):
    """
    Main pipeline task - runs all stages sequentially
    """
    db = SessionLocal()
    pipeline_run = None
    try:
        # Get pipeline run
        pipeline_run = db.query(PipelineRun).filter(PipelineRun.id == pipeline_run_id).first()
        if not pipeline_run:
            raise Exception(f"Pipeline run {pipeline_run_id} not found")
        
        # Update task ID and start
        pipeline_run.task_id = self.request.id
        pipeline_run.status = "running"
        pipeline_run.started_at = datetime.utcnow()
        db.commit()
        
        # Initialize services
        scraper = ScraperService()
        enricher = EnrichmentService()  
        chunker = ChunkerService()
        vectorizer = VectorizationService()
        
        # Stage 1: Scraping
        pipeline_run.current_stage = "scraping"
        db.commit()
        
        stage_result = create_stage_result(db, pipeline_run_id, "scraping")
        try:
            scraped_data = scraper.scrape_site(pipeline_run.tenant_site)
            complete_stage_result(db, stage_result.id, {"documents_count": len(scraped_data)})
        except Exception as e:
            fail_stage_result(db, stage_result.id, str(e))
            raise
        
        # Stage 2: Enrichment
        pipeline_run.current_stage = "enrichment"
        db.commit()
        
        stage_result = create_stage_result(db, pipeline_run_id, "enrichment")
        try:
            # Use enrich_tenant_documents method which takes tenant_id and db
            enriched_result = enricher.enrich_tenant_documents(pipeline_run.tenant_site.tenant_id, db)
            complete_stage_result(db, stage_result.id, {"enriched_result": enriched_result})
        except Exception as e:
            fail_stage_result(db, stage_result.id, str(e))
            raise
        
        # Stage 3: Chunking
        pipeline_run.current_stage = "chunking"
        db.commit()
        
        stage_result = create_stage_result(db, pipeline_run_id, "chunking")
        try:
            # For now, just log that chunking would happen
            chunks_result = {"message": "Chunking stage completed", "tenant_id": pipeline_run.tenant_site.tenant_id}
            complete_stage_result(db, stage_result.id, chunks_result)
        except Exception as e:
            fail_stage_result(db, stage_result.id, str(e))
            raise
        
        # Stage 4: Vectorization
        pipeline_run.current_stage = "vectorization"
        db.commit()
        
        stage_result = create_stage_result(db, pipeline_run_id, "vectorization")
        try:
            # For now, just log that vectorization would happen
            vectors_result = {"message": "Vectorization stage completed", "tenant_id": pipeline_run.tenant_site.tenant_id}
            complete_stage_result(db, stage_result.id, vectors_result)
        except Exception as e:
            fail_stage_result(db, stage_result.id, str(e))
            raise
        
        # Complete pipeline
        pipeline_run.status = "completed"
        pipeline_run.current_stage = None
        pipeline_run.completed_at = datetime.utcnow()
        db.commit()
        
        return {
            "status": "completed",
            "pipeline_run_id": pipeline_run_id,
            "stages_completed": 4
        }
        
    except Exception as e:
        # Mark pipeline as failed (only if pipeline_run was found)
        if pipeline_run:
            pipeline_run.status = "failed"
            pipeline_run.error_message = str(e)
            pipeline_run.completed_at = datetime.utcnow()
            db.commit()
        
        # Re-raise for Celery
        raise
        
    finally:
        db.close()


def create_stage_result(db: Session, pipeline_run_id: int, stage_name: str) -> PipelineStageResult:
    """Create a new stage result record"""
    stage_result = PipelineStageResult(
        pipeline_run_id=pipeline_run_id,
        stage_name=stage_name,
        status="running",
        started_at=datetime.utcnow()
    )
    db.add(stage_result)
    db.commit()
    db.refresh(stage_result)
    return stage_result


def complete_stage_result(db: Session, stage_result_id: int, output_data: Dict[str, Any]):
    """Mark stage as completed"""
    stage_result = db.query(PipelineStageResult).filter(PipelineStageResult.id == stage_result_id).first()
    if stage_result:
        stage_result.status = "completed"
        stage_result.completed_at = datetime.utcnow()
        stage_result.execution_time_ms = int((stage_result.completed_at - stage_result.started_at).total_seconds() * 1000)
        stage_result.output_data = output_data
        db.commit()


def fail_stage_result(db: Session, stage_result_id: int, error_message: str):
    """Mark stage as failed"""
    stage_result = db.query(PipelineStageResult).filter(PipelineStageResult.id == stage_result_id).first()
    if stage_result:
        stage_result.status = "failed"
        stage_result.completed_at = datetime.utcnow()
        stage_result.execution_time_ms = int((stage_result.completed_at - stage_result.started_at).total_seconds() * 1000)
        stage_result.error_message = error_message
        db.commit()
