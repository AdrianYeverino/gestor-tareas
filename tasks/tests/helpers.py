from django.contrib.auth.models import User
from knox.models import AuthToken
from rest_framework.test import APIClient

from tasks.models import Task


def create_user(username: str = "ana") -> User:
    return User.objects.create_user(username, password="a-long-test-password")


def create_task(owner: User, **fields) -> Task:
    values = {"title": "Buy paper", "email": "ana@example.com", "description": "Two boxes"}
    return Task.objects.create(owner=owner, **(values | fields))


def api_client(user: User) -> APIClient:
    _, key = AuthToken.objects.create(user)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {key}")
    return client
