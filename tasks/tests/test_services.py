import threading
from unittest.mock import patch

from django.db import connection, transaction
from django.test import TransactionTestCase

from tasks import services
from tasks.models import Task
from tasks.tests.helpers import create_task, create_user


# These tests really commit, so the queue is replaced.
@patch("tasks.services.enqueue_notification")
class ConcurrentUpdateTests(TransactionTestCase):
    def test_update_waits_for_the_one_in_progress_and_keeps_both_changes(self, enqueue):
        user = create_user()
        task = create_task(user)

        def update_description():
            try:
                services.update_task(owner=user, task_id=task.pk, description="Second")
            finally:
                connection.close()

        other = threading.Thread(target=update_description)
        with transaction.atomic():
            services.update_task(owner=user, task_id=task.pk, title="First")
            other.start()
            other.join(timeout=0.5)
            self.assertTrue(other.is_alive(), "the second update should wait for the lock")
        other.join(timeout=10)

        task.refresh_from_db()
        self.assertEqual((task.title, task.description), ("First", "Second"))
        self.assertEqual(Task.objects.count(), 1)
