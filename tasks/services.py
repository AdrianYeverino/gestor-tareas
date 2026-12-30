"""Rules for changing tasks. The web page and the API both go through here."""

from functools import partial

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction

from tasks import limits, notifications
from tasks.models import EmailNotification, Task
from tasks.tasks import enqueue_notification

# Creating and updating raise limits.EmailLimitReached when the user has no emails left today.


@transaction.atomic
def create_task(*, owner: AbstractBaseUser, title: str, email: str, description: str = "") -> Task:
    limits.count_email(owner)
    task = Task.objects.create(owner=owner, title=title, email=email, description=description)
    _notify(task, EmailNotification.Event.CREATED)
    return task


@transaction.atomic
def update_task(
    *,
    owner: AbstractBaseUser,
    task_id: int,
    title: str | None = None,
    description: str | None = None,
) -> Task:
    """Change only the given fields. Raises Task.DoesNotExist if the owner has no such task."""
    # The lock makes simultaneous updates wait, so neither works with stale values.
    task = Task.objects.select_for_update().get(pk=task_id, owner=owner)
    requested = {"title": title, "description": description}
    changes = {
        field: value
        for field, value in requested.items()
        if value is not None and value != getattr(task, field)
    }
    if not changes:
        return task

    limits.count_email(owner)
    for field, value in changes.items():
        setattr(task, field, value)
    task.save(update_fields=[*changes, "updated_at"])
    _notify(task, EmailNotification.Event.UPDATED)
    return task


def delete_task(*, owner: AbstractBaseUser, task_id: int) -> None:
    """Raises Task.DoesNotExist if the owner has no such task. Pending emails are still sent."""
    deleted, _ = Task.objects.filter(pk=task_id, owner=owner).delete()
    if not deleted:
        raise Task.DoesNotExist


def _notify(task: Task, event: EmailNotification.Event) -> None:
    notification = notifications.record(task, event)
    # Only after the commit: before it, the worker could look for a row that is not there yet.
    transaction.on_commit(partial(enqueue_notification, notification.id), robust=True)
