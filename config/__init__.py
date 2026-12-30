# Loads the Celery app with Django, so that tasks use its configuration.
from config.celery import app as celery_app

__all__ = ["celery_app"]
