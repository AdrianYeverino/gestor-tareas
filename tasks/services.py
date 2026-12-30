"""Rules for changing tasks. The web page and the API both go through here."""

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction

from tasks.models import Task


def create_task(*, owner: AbstractBaseUser, title: str, email: str, description: str = "") -> Task:
    return Task.objects.create(owner=owner, title=title, email=email, description=description)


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

    for field, value in changes.items():
        setattr(task, field, value)
    task.save(update_fields=[*changes, "updated_at"])
    return task


def delete_task(*, owner: AbstractBaseUser, task_id: int) -> None:
    """Raises Task.DoesNotExist if the owner has no such task."""
    deleted, _ = Task.objects.filter(pk=task_id, owner=owner).delete()
    if not deleted:
        raise Task.DoesNotExist
