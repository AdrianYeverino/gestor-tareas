import secrets

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from knox.models import AuthToken


class Command(BaseCommand):
    help = "Create the user 'demo' with a new password and a new API key, and print both."

    @transaction.atomic
    def handle(self, *args, **options):
        # A random password: a fixed one would be an open door on a real server.
        password = secrets.token_urlsafe(12)
        user, _ = User.objects.get_or_create(username="demo")
        user.set_password(password)
        user.save()
        _, key = AuthToken.objects.create(user)
        self.stdout.write(f"Username: demo\nPassword: {password}\nAPI key: {key}")
