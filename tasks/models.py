import uuid

from django.conf import settings
from django.db import models

from tasks.validators import validate_single_line

TITLE_MAX_LENGTH = 200
DESCRIPTION_MAX_LENGTH = 5000


class Task(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tasks"
    )
    title = models.CharField(
        "título", max_length=TITLE_MAX_LENGTH, validators=[validate_single_line]
    )
    email = models.EmailField("correo")
    description = models.TextField("descripción", max_length=DESCRIPTION_MAX_LENGTH, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # The id breaks ties, so pages never repeat or skip a task.
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["owner", "-created_at", "-id"])]

    def __str__(self) -> str:
        return self.title


class EmailNotification(models.Model):
    """An email to send. It keeps its own copy of the data and outlives its task."""

    class Event(models.TextChoices):
        CREATED = "created"
        UPDATED = "updated"

    class Status(models.TextChoices):
        PENDING = "pending"
        SENDING = "sending"
        SENT = "sent"
        FAILED = "failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(
        Task, on_delete=models.SET_NULL, null=True, related_name="notifications"
    )
    event = models.CharField(max_length=10, choices=Event)
    recipient = models.EmailField()
    task_title = models.CharField(max_length=TITLE_MAX_LENGTH)
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDING)
    attempts = models.PositiveSmallIntegerField(default=0)
    last_error = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["status", "updated_at"])]

    def __str__(self) -> str:
        return f"{self.id} ({self.status})"
