from datetime import timedelta
from io import StringIO

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from knox.models import AuthToken
from rest_framework.test import APIClient

from tasks.tests.helpers import create_user

NEW_USER = {"username": "carla", "password1": "a-long-test-pass", "password2": "a-long-test-pass"}


def get_tasks(key: str) -> int:
    response = APIClient().get("/api/tasks", HTTP_AUTHORIZATION=f"Token {key}")
    return response.status_code


class RegistrationTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_registering_signs_the_user_in(self):
        self.assertRedirects(self.client.post("/register", NEW_USER), "/")
        self.assertContains(self.client.get("/"), "carla")
        self.assertRedirects(self.client.get("/register"), "/")

    def test_invalid_data_creates_no_account(self):
        create_user("ana")
        cases = [
            {"username": "ana"},
            {"password2": "different"},
            {"password1": "123", "password2": "123"},
        ]
        for change in cases:
            with self.subTest(change=change):
                self.assertEqual(self.client.post("/register", NEW_USER | change).status_code, 200)
        self.assertEqual(User.objects.count(), 1)

    @override_settings(REGISTRATIONS_PER_IP_PER_HOUR=1)
    def test_registrations_per_ip_are_limited(self):
        self.client.post("/register", NEW_USER)
        self.client.logout()

        response = self.client.post("/register", NEW_USER | {"username": "diego"})

        self.assertEqual(response.status_code, 429)
        self.assertFalse(User.objects.filter(username="diego").exists())


class KeyPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        cls.other = create_user("beto")

    def setUp(self):
        self.client.force_login(self.user)

    def test_pages_require_sign_in(self):
        self.client.logout()

        self.assertRedirects(self.client.get("/keys"), "/login?next=/keys")
        self.assertRedirects(self.client.post("/keys/new"), "/login?next=/keys/new")
        self.assertFalse(AuthToken.objects.exists())

    def test_new_key_works_and_is_shown_only_once(self):
        response = self.client.post("/keys/new")

        key = response.context["new_key"]
        self.assertContains(response, key)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(get_tasks(key), 200)
        self.assertNotContains(self.client.get("/keys"), key)

    def test_cancelled_key_stops_working(self):
        token, key = AuthToken.objects.create(self.user)

        self.assertRedirects(self.client.post(f"/keys/{token.digest}/delete"), "/keys")

        self.assertEqual(get_tasks(key), 401)

    def test_other_users_keys_are_hidden_and_cannot_be_cancelled(self):
        token, key = AuthToken.objects.create(self.other)

        self.assertNotContains(self.client.get("/keys"), token.token_key[:8])
        self.assertEqual(self.client.post(f"/keys/{token.digest}/delete").status_code, 404)
        self.assertEqual(get_tasks(key), 200)

    def test_expired_keys_are_not_listed(self):
        AuthToken.objects.create(self.user, expiry=timedelta(seconds=-1))

        self.assertContains(self.client.get("/keys"), "Todavía no tienes llaves")


class CreateDemoTests(TestCase):
    def test_prints_a_password_and_a_key_that_work_every_time(self):
        for _ in range(2):
            output = StringIO()
            call_command("create_demo", stdout=output)
            values = dict(line.split(": ", 1) for line in output.getvalue().splitlines())

            self.assertEqual(get_tasks(values["API key"]), 200)
            self.assertTrue(self.client.login(username="demo", password=values["Password"]))
        self.assertEqual(User.objects.count(), 1)
