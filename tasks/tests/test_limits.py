from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from redis.exceptions import ConnectionError as RedisConnectionError

from tasks.limits import ApiRateThrottle
from tasks.models import EmailNotification, Task
from tasks.tests.helpers import api_client, create_task, create_user

VALID = {"title": "Buy paper", "email": "ana@example.com"}


class LimitTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = create_user()
        self.api = api_client(self.user)

    def test_requests_per_user_are_limited(self):
        other = api_client(create_user("beto"))
        with patch.object(ApiRateThrottle, "THROTTLE_RATES", {"user": "2/min"}):
            statuses = [self.api.get("/api/tasks").status_code for _ in range(3)]

            self.assertEqual(statuses, [200, 200, 429])
            self.assertEqual(other.get("/api/tasks").status_code, 200)

    @override_settings(EMAILS_PER_USER_PER_DAY=1)
    def test_over_the_email_limit_the_api_returns_429_and_saves_nothing(self):
        task = create_task(self.user)
        self.assertEqual(self.api.post("/api/tasks", VALID, format="json").status_code, 201)

        created = self.api.post("/api/tasks", VALID, format="json")
        updated = self.api.put(f"/api/tasks/{task.pk}", {"title": "New"}, format="json")

        self.assertEqual((created.status_code, updated.status_code), (429, 429))
        self.assertGreater(int(created["Retry-After"]), 0)
        self.assertEqual((Task.objects.count(), EmailNotification.objects.count()), (2, 1))
        task.refresh_from_db()
        self.assertEqual(task.title, "Buy paper")

    @override_settings(EMAILS_PER_USER_PER_DAY=0)
    def test_over_the_email_limit_the_page_explains_it(self):
        self.client.force_login(self.user)
        task = create_task(self.user)
        for url in ("/tasks/new", f"/tasks/{task.pk}/edit"):
            with self.subTest(url=url):
                response = self.client.post(url, VALID | {"title": "New"})

                self.assertContains(response, "Llegaste al límite de avisos")
        self.assertEqual(Task.objects.get().title, "Buy paper")

    def test_without_redis_the_limits_let_requests_through(self):
        down = RedisConnectionError("redis is down")
        with (
            patch.object(ApiRateThrottle, "cache") as throttle_cache,
            patch("tasks.limits.cache") as limit_cache,
            self.assertLogs("tasks.limits", "ERROR"),
        ):
            throttle_cache.get.side_effect = limit_cache.add.side_effect = down
            response = self.api.post("/api/tasks", VALID, format="json")

        self.assertEqual(response.status_code, 201)
