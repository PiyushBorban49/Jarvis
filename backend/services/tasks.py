"""Celery tasks for background processing"""
from services.celery_config import celery_app
from utils.logging_config import logger

@celery_app.task(name="backup_all_data")
def backup_all_data():
    from services.backup_service import backup_service
    logger.info("Starting backup...")
    return backup_service.backup_all()

@celery_app.task(name="learn_user_patterns")
def learn_user_patterns(user_id: str = "default_user"):
    from services.personalization_engine import personalization_engine
    personalization_engine.learn_from_usage(user_id)
    return {"status": "completed"}

# Periodic tasks
from celery.schedules import crontab

celery_app.conf.beat_schedule = {
    "backup-daily": {
        "task": "backup_all_data",
        "schedule": crontab(hour=2, minute=0),
    },
}
