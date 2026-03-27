from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "tariff_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.ai_tasks", "app.tasks.cleanup_tasks"]
)

celery_app.conf.beat_schedule = {
    'purge-expired-templates-daily': {
        'task': 'app.tasks.cleanup_tasks.purge_expired_templates',
        'schedule': crontab(hour=0, minute=0),  # Run daily at midnight
    },
}
celery_app.conf.timezone = 'UTC'

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

celery_app.conf.beat_schedule = {
    'cleanup-every-day': {
        'task': 'app.tasks.cleanup_tasks.cleanup_expired_templates_task',
        'schedule': crontab(hour=0, minute=0),  # Runs daily at midnight UTC
    },
}
