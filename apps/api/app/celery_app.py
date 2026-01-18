"""
Celery application configuration for NiceHouse RD.
Handles background task processing for notifications, analytics, and other async operations.
"""

from celery import Celery

from app.config import get_settings

settings = get_settings()

# Create Celery instance
celery_app = Celery(
    "nicehouse",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.notifications",
        "app.tasks.analytics",
        "app.tasks.verification",
        "app.tasks.tours",
        "app.tasks.zone_stats",  # Zone statistics aggregation
        "app.tasks.zone_analytics_materialization",  # Zone analytics cache with Pandas
        "app.background_tasks",  # Include existing background tasks
    ],
)

# Celery configuration
celery_app.conf.update(
    # Task routing
    task_routes={
        "app.tasks.notifications.*": {"queue": "notifications"},
        "app.tasks.analytics.*": {"queue": "analytics"},
        "app.tasks.verification.*": {"queue": "verification"},
        "app.tasks.tours.*": {"queue": "tours"},
    },
    # Task serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    # Task execution
    task_always_eager=settings.ENVIRONMENT == "test",
    task_eager_propagates=True,
    task_ignore_result=False,
    # Task retry configuration
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    # Task time limits
    task_soft_time_limit=300,  # 5 minutes
    task_time_limit=600,  # 10 minutes
    # Beat schedule for periodic tasks
    beat_schedule={
        "cleanup-expired-verifications": {
            "task": "app.tasks.verification.cleanup_expired_verifications",
            "schedule": 3600.0,  # Every hour
        },
        "process-analytics-batch": {
            "task": "app.tasks.analytics.process_analytics_batch",
            "schedule": 300.0,  # Every 5 minutes
        },
        "send-tour-reminders": {
            "task": "app.tasks.tours.send_tour_reminders",
            "schedule": 900.0,  # Every 15 minutes
        },
        "materialize-zone-analytics-daily": {
            "task": "app.tasks.zone_analytics_materialization.materialize_zone_analytics",
            "schedule": 86400.0,  # Every 24 hours (3 AM configured in task)
            "options": {"queue": "analytics"},
        },
    },
    timezone="America/Santo_Domingo",
)

# Task autodiscovery
celery_app.autodiscover_tasks()

if __name__ == "__main__":
    celery_app.start()
