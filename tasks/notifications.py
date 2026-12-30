"""Life of an email notification: pending, sending, and then sent or failed."""

import logging
import smtplib
from datetime import timedelta
from uuid import UUID

from django.core.mail import EmailMessage
from django.db.models import F
from django.utils import timezone

from tasks.models import EmailNotification, Task

MAX_ATTEMPTS = 4
# Sending takes seconds. After this long, the worker that took it must have died.
STUCK_AFTER = timedelta(minutes=10)

Event = EmailNotification.Event
Status = EmailNotification.Status

logger = logging.getLogger(__name__)


def record(task: Task, event: Event) -> EmailNotification:
    """Call it in the transaction that saves the task: both are stored or neither is."""
    return EmailNotification.objects.create(
        task=task, event=event, recipient=task.email, task_title=task.title
    )


def deliver(notification_id: UUID) -> EmailNotification | None:
    """Try to send once. Returns None if there is nothing to send or another worker took it."""
    notification = _claim(notification_id)
    if notification is None:
        return None

    try:
        _build_message(notification).send()
    except Exception as error:  # Whatever fails, the notification must not stay in "sending".
        _record_failure(notification, error)
    else:
        notification.status = Status.SENT
        notification.sent_at = timezone.now()
        notification.last_error = ""
        logger.info("Notification %s sent", notification.id)
    notification.save(update_fields=["status", "sent_at", "last_error", "updated_at"])
    return notification


def release_stuck() -> int:
    """Return to pending what a dead worker left half done. It may send a duplicate."""
    return EmailNotification.objects.filter(
        status=Status.SENDING, updated_at__lt=timezone.now() - STUCK_AFTER
    ).update(status=Status.PENDING, updated_at=timezone.now())


def _claim(notification_id: UUID) -> EmailNotification | None:
    # A single UPDATE decides the winner: PostgreSQL lets only one worker change the row.
    claimed = EmailNotification.objects.filter(pk=notification_id, status=Status.PENDING).update(
        status=Status.SENDING, attempts=F("attempts") + 1, updated_at=timezone.now()
    )
    return EmailNotification.objects.get(pk=notification_id) if claimed else None


def _record_failure(notification: EmailNotification, error: Exception) -> None:
    exhausted = notification.attempts >= MAX_ATTEMPTS
    notification.status = Status.FAILED if exhausted else Status.PENDING
    notification.last_error = _describe(error)
    logger.warning(
        "Notification %s not sent on attempt %s: %s",
        notification.id,
        notification.attempts,
        notification.last_error,
    )


def _describe(error: Exception) -> str:
    # The text of SMTP errors can include the recipient, so only the type and code are kept.
    name = type(error).__name__
    if isinstance(error, smtplib.SMTPResponseException):
        return f"{name} {error.smtp_code}"
    return name


def _build_message(notification: EmailNotification) -> EmailMessage:
    if notification.event == Event.CREATED:
        subject, action = "Tarea creada", "Se creó"
    else:
        subject, action = "Tarea actualizada", "Se actualizó"
    title = notification.task_title
    return EmailMessage(
        subject=f"{subject}: {title}",
        body=f'Hola:\n\n{action} la tarea "{title}".\n\nGestor de tareas\n',
        to=[notification.recipient],
    )
