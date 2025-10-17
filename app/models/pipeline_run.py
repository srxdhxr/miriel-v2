"""
Pipeline Run Models
"""

from sqlalchemy import Column, Integer, BigInteger, String, DateTime, Text, JSON, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.models.base import Base


class PipelineRun(Base):
    """Pipeline execution tracking"""
    __tablename__ = "pipeline_runs"

    id = Column(BigInteger, primary_key=True, index=True)
    tenant_site_id = Column(BigInteger, ForeignKey("tenant_sites.id"), nullable=False)
    
    # Status tracking
    status = Column(String(50), default="scheduled")  # scheduled, running, completed, failed
    current_stage = Column(String(50), nullable=True)  # scraping, enrichment, chunking, vectorization
    
    # Scheduling info
    schedule_config = Column(JSON, nullable=True)
    
    # Timestamps
    scheduled_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Error handling
    error_message = Column(Text, nullable=True)
    
    # Additional metadata
    pipeline_metadata = Column(JSON, nullable=True)
    
    # Celery task ID for tracking
    task_id = Column(String(255), nullable=True, index=True)
    
    # Relationships
    tenant_site = relationship("TenantSite", back_populates="pipeline_runs")
    stage_results = relationship("PipelineStageResult", back_populates="pipeline_run")


class PipelineStageResult(Base):
    """Individual stage execution results"""
    __tablename__ = "pipeline_stage_results"

    id = Column(BigInteger, primary_key=True, index=True)
    pipeline_run_id = Column(BigInteger, ForeignKey("pipeline_runs.id"), nullable=False)
    
    # Stage info
    stage_name = Column(String(50), nullable=False)  # scraping, enrichment, chunking, vectorization
    
    # Execution details
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    
    # Stage-specific data
    input_data = Column(JSON, nullable=True)
    output_data = Column(JSON, nullable=True)
    
    # Status
    status = Column(String(50), default="running")  # running, completed, failed
    error_message = Column(Text, nullable=True)
    
    # Relationships
    pipeline_run = relationship("PipelineRun", back_populates="stage_results")
