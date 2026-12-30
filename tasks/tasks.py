import logging
from uuid import UUID

from celery import Task, shared_task
from kombu.exceptions import OperationalError

from tasks import notifications
from tasks.models import EmailNotification

RETRY_BASE_SECONDS = 10

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=None)
def send_notification(self: Task, notification_id: str) -> None:
    notification = notifications.deliver(UUID(notification_id))
    if notification and notification.status == EmailNotification.Status.PENDING:
        # Waits 10, 40 and 160 seconds. deliver() decides when to stop trying.
        raise self.retry(countdown=RETRY_BASE_SECONDS * 4 ** (notification.attempts - 1))


def enqueue_notification(notification_id: UUID) -> bool:
    """Ask a worker to send it. If Redis is down it stays pending and nobody gets an error."""
    try:
        send_notification.apply_async(args=[str(notification_id)], retry=False)
    except OperationalError:
        logger.error("Queue unavailable: notification %s stays pending", notification_id)
        return False
    return True
