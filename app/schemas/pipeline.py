"""
Pipeline API Schemas
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field


class PipelineScheduleConfig(BaseModel):
    """Pipeline scheduling configuration"""
    frequency: str = Field(..., description="Frequency: daily, weekly, monthly")
    time: str = Field(..., description="Time in HH:MM format")
    timezone: str = Field(default="UTC", description="Timezone")
    enabled: bool = Field(default=True, description="Whether schedule is active")


class PipelineRunRequest(BaseModel):
    """Request to run a pipeline"""
    tenant_site_id: int = Field(..., description="Tenant site ID")
    schedule_config: Optional[PipelineScheduleConfig] = Field(None, description="Optional scheduling config")
    run_immediately: bool = Field(default=True, description="Run now or just schedule")


class PipelineStageResultResponse(BaseModel):
    """Pipeline stage result response"""
    id: int
    stage_name: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime]
    execution_time_ms: Optional[int]
    error_message: Optional[str]


class PipelineRunResponse(BaseModel):
    """Pipeline run response"""
    id: int
    tenant_site_id: int
    status: str
    current_stage: Optional[str]
    task_id: Optional[str]
    scheduled_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    error_message: Optional[str]
    schedule_config: Optional[Dict[str, Any]]
    pipeline_metadata: Optional[Dict[str, Any]]
    stage_results: List[PipelineStageResultResponse] = []


class PipelineRunCreate(BaseModel):
    """Create pipeline run"""
    tenant_site_id: int
    schedule_config: Optional[Dict[str, Any]] = None
    task_id: Optional[str] = None
    pipeline_metadata: Optional[Dict[str, Any]] = None


class PipelineTaskResponse(BaseModel):
    """Response for pipeline task creation"""
    task_id: str
    pipeline_run_id: int
    status: str
    message: str
