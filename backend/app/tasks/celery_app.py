"""
Celery Tasks
For scaling to 10,000+ leads/day, move heavy processing to Celery workers.
"""
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "leadforge",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.tasks.lead_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    # Rate limits per worker
    task_default_rate_limit="30/m",
    # Retry config
    task_max_retries=3,
    task_default_retry_delay=60,
    # Routing
    task_routes={
        "app.tasks.lead_tasks.scrape_and_analyze": {"queue": "scraping"},
        "app.tasks.lead_tasks.send_email_task": {"queue": "email"},
    },
)
