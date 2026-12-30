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
