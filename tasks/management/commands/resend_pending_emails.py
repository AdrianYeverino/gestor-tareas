from django.core.management.base import BaseCommand, CommandError

from tasks import notifications
from tasks.models import EmailNotification
from tasks.tasks import enqueue_notification

Status = EmailNotification.Status


class Command(BaseCommand):
    help = "Queue again the emails left pending, for example because Redis was down."

    def add_arguments(self, parser):
        parser.add_argument(
            "--failed", action="store_true", help="also give one more try to the failed ones"
        )

    def handle(self, *args, **options):
        notifications.release_stuck()
        if options["failed"]:
            EmailNotification.objects.filter(status=Status.FAILED).update(status=Status.PENDING)

        # Queueing one twice is harmless: only one worker can claim it.
        pending = EmailNotification.objects.filter(status=Status.PENDING)
        queued = 0
        for notification_id in list(pending.values_list("id", flat=True)):
            if not enqueue_notification(notification_id):
                raise CommandError(f"The queue is not available. Emails queued: {queued}.")
            queued += 1
        self.stdout.write(f"Emails queued: {queued}.")
