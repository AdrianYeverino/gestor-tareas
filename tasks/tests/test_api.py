from datetime import timedelta

from django.test import TestCase
from knox.models import AuthToken
from rest_framework.test import APIClient

from tasks.models import Task
from tasks.tests.helpers import api_client, create_task, create_user

VALID = {"title": "Buy paper", "email": "ana@example.com", "description": "Two boxes"}


class AuthenticationTests(TestCase):
    def test_every_endpoint_without_key_returns_401_with_help(self):
        task = create_task(create_user())
        client = APIClient()
        requests = [
            ("get", "/api/tasks"),
            ("post", "/api/tasks"),
            ("put", f"/api/tasks/{task.pk}"),
            ("delete", f"/api/tasks/{task.pk}"),
        ]
        for method, url in requests:
            with self.subTest(method=method):
                response = getattr(client, method)(url)

                self.assertEqual(response.status_code, 401)
                self.assertEqual(response["WWW-Authenticate"], "Token")
                self.assertIn("http://testserver/keys", response.json()["help"])

    def test_unusable_keys_return_401(self):
        user = create_user()
        _, expired = AuthToken.objects.create(user, expiry=timedelta(seconds=-1))
        for key in ("wrong", expired, "\xff\xfe", "a\x00b", "two words", ""):
            with self.subTest(key=key):
                response = APIClient().get("/api/tasks", HTTP_AUTHORIZATION=f"Token {key}")

                self.assertEqual(response.status_code, 401)

    def test_web_session_does_not_give_access_to_the_api(self):
        client = APIClient()
        client.login(username=create_user().username, password="a-long-test-password")

        self.assertEqual(client.get("/api/tasks").status_code, 401)

    def test_key_lasts_90_days_and_is_not_stored_in_clear(self):
        stored, key = AuthToken.objects.create(create_user())

        lifetime = stored.expiry - stored.created
        self.assertAlmostEqual(lifetime, timedelta(days=90), delta=timedelta(minutes=1))
        self.assertNotIn(key, [str(value) for value in AuthToken.objects.values().get().values()])


class TaskApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        cls.other = create_user("beto")

    def setUp(self):
        self.client = api_client(self.user)

    def put(self, task, data):
        return self.client.put(f"/api/tasks/{task.pk}", data, format="json")

    def test_list_returns_only_own_tasks_newest_first(self):
        first, second = create_task(self.user), create_task(self.user)
        create_task(self.other)

        response = self.client.get("/api/tasks")

        self.assertEqual(response.status_code, 200)
        self.assertEqual([t["id"] for t in response.json()["results"]], [second.pk, first.pk])
        self.assertEqual(
            set(response.json()["results"][0]),
            {"id", "title", "email", "description", "created_at", "updated_at"},
        )

    def test_list_has_50_tasks_per_page(self):
        for _ in range(51):
            create_task(self.user)

        first = self.client.get("/api/tasks").json()
        second = self.client.get("/api/tasks?page=2").json()

        self.assertEqual(
            (first["count"], len(first["results"]), len(second["results"])), (51, 50, 1)
        )
        self.assertEqual(self.client.get("/api/tasks?page=9").status_code, 404)

    def test_post_creates_a_task_for_the_owner_of_the_key(self):
        response = self.client.post("/api/tasks", VALID, format="json")

        self.assertEqual(response.status_code, 201)
        task = Task.objects.get(pk=response.json()["id"])
        self.assertEqual(task.owner, self.user)
        self.assertEqual({field: getattr(task, field) for field in VALID}, VALID)

    def test_post_accepts_a_task_without_description(self):
        data = {"title": "Buy paper", "email": "ana@example.com"}

        response = self.client.post("/api/tasks", data, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["description"], "")

    def test_post_with_invalid_data_returns_400_and_names_the_field(self):
        cases = [
            ("title", ""),
            ("title", "   "),
            ("title", None),
            ("title", "x" * 201),
            ("title", "one\ntwo"),
            ("email", "not-an-email"),
            ("email", ""),
            ("description", "x" * 5001),
        ]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                response = self.client.post("/api/tasks", VALID | {field: value}, format="json")

                self.assertEqual(response.status_code, 400)
                self.assertEqual(list(response.json()), [field])
        self.assertFalse(Task.objects.exists())

    def test_errors_are_in_english(self):
        response = self.client.post("/api/tasks", {"title": "a\nb"}, format="json")

        self.assertEqual(
            response.json(),
            {"title": ["The title must be a single line."], "email": ["This field is required."]},
        )

    def test_malformed_json_returns_400(self):
        response = self.client.post("/api/tasks", "{", content_type="application/json")

        self.assertEqual(response.status_code, 400)

    def test_put_changes_only_the_given_field(self):
        for field in ("title", "description"):
            with self.subTest(field=field):
                task = create_task(self.user)
                before = {f: getattr(task, f) for f in VALID}

                response = self.put(task, {field: "New text"})

                self.assertEqual(response.status_code, 200)
                task.refresh_from_db()
                self.assertEqual({f: getattr(task, f) for f in VALID}, before | {field: "New text"})

    def test_put_can_empty_the_description(self):
        task = create_task(self.user)

        self.assertEqual(self.put(task, {"description": ""}).json()["description"], "")

    def test_put_with_the_same_email_is_accepted(self):
        task = create_task(self.user)

        self.assertEqual(self.put(task, {"title": "New", "email": task.email}).status_code, 200)

    def test_put_with_another_email_returns_400_and_changes_nothing(self):
        task = create_task(self.user)

        response = self.put(task, {"title": "New", "email": "other@example.com"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(list(response.json()), ["email"])
        task.refresh_from_db()
        self.assertEqual((task.title, task.email), (VALID["title"], VALID["email"]))

    def test_put_without_changes_to_apply_returns_400(self):
        task = create_task(self.user)
        for data in ({}, {"email": task.email}, {"unknown": 1}, {"title": ""}, []):
            with self.subTest(data=data):
                self.assertEqual(self.put(task, data).status_code, 400)

    def test_put_with_identical_values_keeps_updated_at(self):
        task = create_task(self.user)

        response = self.put(task, {"title": task.title})

        self.assertEqual(response.status_code, 200)
        before = task.updated_at
        task.refresh_from_db()
        self.assertEqual(task.updated_at, before)

    def test_delete_returns_204_and_then_404(self):
        task = create_task(self.user)

        self.assertEqual(self.client.delete(f"/api/tasks/{task.pk}").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/tasks/{task.pk}").status_code, 404)

    def test_other_users_task_returns_404_and_is_untouched(self):
        task = create_task(self.other)

        self.assertEqual(self.put(task, {"title": "Mine"}).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/tasks/{task.pk}").status_code, 404)
        task.refresh_from_db()
        self.assertEqual(task.title, VALID["title"])

    def test_id_larger_than_the_database_allows_returns_404(self):
        self.assertEqual(self.client.delete(f"/api/tasks/{10**30}").status_code, 404)
        response = self.client.put(f"/api/tasks/{10**30}", {"title": "x"}, format="json")
        self.assertEqual(response.status_code, 404)
