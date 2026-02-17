"""
Celery configuration for async task processing
"""
from celery import Celery
import os

# Initialize Celery
celery_app = Celery(
    "jarvis",
    broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    backend=os.getenv("REDIS_URL", "redis://localhost:6379/0")
)

# Configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes max
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000
)

# Auto-discover tasks
celery_app.autodiscover_tasks(["services.tasks"])
