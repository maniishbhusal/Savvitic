"""
Celery configuration for Savvitic project.

This module configures Celery for background task processing:
- Reddit post imports (batch processing)
- Scheduled reminder emails
- Token refresh operations
"""

import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

app = Celery('savvitic')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """
    Debug task for testing Celery worker.

    Usage:
        from config.celery import debug_task
        debug_task.delay()
    """
    print(f'Request: {self.request!r}')


# Celery Beat schedule for periodic tasks
app.conf.beat_schedule = {
    # Fallback task to catch missed reminders (safety net)
    # Primary triggering is done via scheduled tasks in reminders/tasks.py
    'cleanup-missed-reminders-every-15-minutes': {
        'task': 'reminders.tasks.cleanup_missed_reminders',
        'schedule': crontab(minute='*/15'),  # Every 15 minutes
    },
}

app.conf.timezone = 'UTC'
