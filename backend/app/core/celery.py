from celery import Celery
from app.core.config import settings
from app.core.logging import logger

logger.info("Initializing Celery Application instance...")

celery_app = Celery(
    "aisep_tasks",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

# Apply standard Celery configurations
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600, # 1 hour execution limits
    task_acks_late=True,
    worker_prefetch_multiplier=1, # process one task at a time per worker process
    task_routes={
        "app.workers.tasks.git_sync.*": {"queue": "git-sync"},
        "app.workers.tasks.ai_reviews.*": {"queue": "ai-reviews"},
        "app.workers.tasks.qa_runners.*": {"queue": "qa-runners"},
    }
)
