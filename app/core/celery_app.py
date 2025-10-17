# ===========================
# Celery Configuration
# ===========================

from celery import Celery
from app.core.config import settings

# Create Celery instance
celery_app = Celery(
    "miriel",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.tasks.pipeline"]
)

# Basic configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    # Remove custom routing - use default queue
    # task_routes={
    #     "app.tasks.pipeline.*": {"queue": "pipeline"},
    # }
)
