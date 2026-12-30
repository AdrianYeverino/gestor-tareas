import smtplib
import threading
import time
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from celery.exceptions import Retry
from django.core import mail
from django.core.mail import EmailMessage
from django.core.management import CommandError, call_command
from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from kombu.exceptions import OperationalError

from tasks import notifications, services
from tasks.models import EmailNotification, Task
from tasks.tasks import send_notification
from tasks.tests.helpers import api_client, create_task, create_user

Status = EmailNotification.Status
QUEUE = "tasks.tasks.send_notification.apply_async"
VALID = {"title": "Buy paper", "email": "ana@example.com"}


def create_notification(**fields) -> EmailNotification:
    values = {"event": "created", "recipient": "ana@example.com", "task_title": "Buy paper"}
    return EmailNotification.objects.create(**(values | fields))


class RecordingTests(TestCase):
    """What the API and the services leave in the table and in the queue."""

    def setUp(self):
        self.user = create_user()
        self.client = api_client(self.user)

    def test_create_records_the_email_and_queues_it_after_the_commit(self):
        with patch(QUEUE) as queue:
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post("/api/tasks", VALID, format="json")
                queue.assert_not_called()

        notification = EmailNotification.objects.get()
        self.assertEqual(notification.task, Task.objects.get())
        self.assertEqual(
            (notification.event, notification.recipient, notification.task_title),
            ("created", VALID["email"], VALID["title"]),
        )
        self.assertEqual(queue.call_args.kwargs["args"], [str(notification.id)])

    def test_update_records_the_new_title(self):
        task = create_task(self.user)

        self.client.put(f"/api/tasks/{task.pk}", {"title": "New"}, format="json")

        notification = EmailNotification.objects.get()
        self.assertEqual((notification.event, notification.task_title), ("updated", "New"))

    def test_requests_that_change_nothing_do_not_send_email(self):
        task = create_task(self.user)
        url = f"/api/tasks/{task.pk}"

        self.client.put(url, {"title": task.title}, format="json")
        self.client.put(url, {"title": "x", "email": "other@example.com"}, format="json")
        self.client.post("/api/tasks", {"title": ""}, format="json")

        self.assertFalse(EmailNotification.objects.exists())

    def test_deleting_the_task_keeps_the_email_and_it_is_still_sent(self):
        task = services.create_task(owner=self.user, **VALID)

        services.delete_task(owner=self.user, task_id=task.pk)

        notification = EmailNotification.objects.get()
        self.assertIsNone(notification.task)
        send_notification(str(notification.id))
        self.assertEqual(len(mail.outbox), 1)

    def test_queue_down_returns_201_and_leaves_the_email_pending(self):
        with patch(QUEUE, side_effect=OperationalError("redis is down")):
            with self.assertLogs("tasks.tasks"), self.captureOnCommitCallbacks(execute=True):
                response = self.client.post("/api/tasks", VALID, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(EmailNotification.objects.get().status, Status.PENDING)


class DeliveryTests(TestCase):
    def test_sends_the_email_and_marks_it_as_sent(self):
        for event, subject in (("created", "Tarea creada"), ("updated", "Tarea actualizada")):
            with self.subTest(event=event):
                mail.outbox.clear()
                notification = create_notification(event=event)

                send_notification(str(notification.id))

                notification.refresh_from_db()
                self.assertEqual((notification.status, notification.attempts), (Status.SENT, 1))
                self.assertIsNotNone(notification.sent_at)
                [message] = mail.outbox
                self.assertEqual(message.subject, f"{subject}: Buy paper")
                self.assertEqual(message.to, ["ana@example.com"])
                self.assertIn('la tarea "Buy paper"', message.body)

    def test_unknown_or_finished_notifications_are_ignored(self):
        for status in (Status.SENDING, Status.SENT, Status.FAILED):
            send_notification(str(create_notification(status=status).id))
        send_notification("00000000-0000-0000-0000-000000000000")

        self.assertEqual(mail.outbox, [])

    def test_failure_waits_longer_each_time_and_then_gives_up(self):
        notification = create_notification()
        refused = smtplib.SMTPRecipientsRefused({"ana@example.com": (550, b"no")})
        waits = []
        with patch.object(EmailMessage, "send", side_effect=refused):
            with patch.object(
                send_notification,
                "retry",
                side_effect=lambda countdown: waits.append(countdown) or Retry(),
            ):
                for _ in range(3):
                    with self.assertRaises(Retry):
                        send_notification(str(notification.id))
                    notification.refresh_from_db()
                    self.assertEqual(notification.status, Status.PENDING)
                send_notification(str(notification.id))

        notification.refresh_from_db()
        self.assertEqual(waits, [10, 40, 160])
        self.assertEqual((notification.status, notification.attempts), (Status.FAILED, 4))

    def test_errors_never_store_or_log_the_recipient(self):
        notification = create_notification()
        refused = smtplib.SMTPRecipientsRefused({"ana@example.com": (550, b"no")})
        with patch.object(EmailMessage, "send", side_effect=refused):
            with self.assertLogs("tasks.notifications") as logs:
                notifications.deliver(notification.id)

        notification.refresh_from_db()
        self.assertEqual(notification.last_error, "SMTPRecipientsRefused")
        self.assertNotIn("ana@example.com", "".join(logs.output))


class ResendCommandTests(TestCase):
    def queued_by_command(self, *args) -> set[str]:
        with patch(QUEUE) as queue:
            call_command("resend_pending_emails", *args, stdout=StringIO())
        return {call.kwargs["args"][0] for call in queue.call_args_list}

    def test_queues_pending_and_stuck_emails_only(self):
        pending = create_notification()
        stuck = create_notification(status=Status.SENDING)
        EmailNotification.objects.filter(pk=stuck.pk).update(
            updated_at=timezone.now() - timedelta(minutes=11)
        )
        for status in (Status.SENDING, Status.SENT, Status.FAILED):
            create_notification(status=status)

        self.assertEqual(self.queued_by_command(), {str(pending.id), str(stuck.id)})

    def test_failed_ones_are_queued_on_request(self):
        failed = create_notification(status=Status.FAILED, attempts=4)

        self.assertEqual(self.queued_by_command(), set())
        self.assertEqual(self.queued_by_command("--failed"), {str(failed.id)})

    def test_reports_that_the_queue_is_down(self):
        create_notification()
        with patch(QUEUE, side_effect=OperationalError):
            with self.assertRaisesMessage(CommandError, "The queue is not available"):
                call_command("resend_pending_emails")


class ConcurrentDeliveryTests(TransactionTestCase):
    def test_two_workers_send_the_same_email_only_once(self):
        notification = create_notification()
        start = threading.Barrier(2)
        sent = []

        def slow_send(message):
            time.sleep(0.2)
            sent.append(message)

        def work():
            try:
                start.wait(timeout=5)
                notifications.deliver(notification.id)
            finally:
                connection.close()

        with patch.object(EmailMessage, "send", slow_send):
            workers = [threading.Thread(target=work) for _ in range(2)]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join(timeout=10)

        self.assertEqual(len(sent), 1)
        notification.refresh_from_db()
        self.assertEqual((notification.status, notification.attempts), (Status.SENT, 1))
