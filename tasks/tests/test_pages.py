from django.test import TestCase

from tasks.models import Task
from tasks.tests.helpers import api_client, create_task, create_user

VALID = {"title": "Comprar papel", "email": "ana@example.com", "description": "Dos cajas"}


class AnonymousTests(TestCase):
    def test_every_page_redirects_to_login(self):
        task = create_task(create_user())
        for url in ("/", "/tasks/new", f"/tasks/{task.pk}/edit", f"/tasks/{task.pk}/delete"):
            with self.subTest(url=url):
                self.assertRedirects(self.client.get(url), f"/login?next={url}")

    def test_login_and_logout(self):
        create_user()
        data = {"username": "ana", "password": "a-long-test-password"}

        self.assertRedirects(self.client.post("/login", data), "/")
        self.assertRedirects(self.client.post("/logout"), "/login")
        self.assertRedirects(self.client.get("/"), "/login?next=/")


class TaskPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        cls.other = create_user("beto")

    def setUp(self):
        self.client.force_login(self.user)

    def test_list_shows_only_own_tasks(self):
        create_task(self.user, title="Mi tarea")
        create_task(self.other, title="Tarea ajena")

        response = self.client.get("/")

        self.assertContains(response, "Mi tarea")
        self.assertNotContains(response, "Tarea ajena")

    def test_list_escapes_html(self):
        create_task(self.user, title="<script>x</script>", description="<b>y</b>")

        response = self.client.get("/")

        self.assertNotContains(response, "<script>x")
        self.assertNotContains(response, "<b>y")

    def test_create_saves_the_task_and_the_api_shows_it(self):
        self.assertRedirects(self.client.post("/tasks/new", VALID), "/")

        task = Task.objects.get()
        self.assertEqual(task.owner, self.user)
        results = api_client(self.user).get("/api/tasks").json()["results"]
        self.assertEqual([t["title"] for t in results], [VALID["title"]])

    def test_create_with_invalid_data_shows_the_error_in_spanish(self):
        response = self.client.post("/tasks/new", VALID | {"title": "uno\ndos"})

        self.assertContains(response, "El título debe ir en una sola línea.")
        self.assertFalse(Task.objects.exists())

    def test_edit_changes_the_task_but_never_the_email(self):
        task = create_task(self.user)
        data = {"title": "Nuevo", "description": "Otra", "email": "other@example.com"}

        self.assertRedirects(self.client.post(f"/tasks/{task.pk}/edit", data), "/")

        task.refresh_from_db()
        self.assertEqual(
            (task.title, task.description, task.email), ("Nuevo", "Otra", "ana@example.com")
        )

    def test_saving_a_multiline_description_untouched_is_not_a_change(self):
        task = create_task(self.user, description="one\ntwo")
        data = {"title": task.title, "description": "one\r\ntwo"}

        self.client.post(f"/tasks/{task.pk}/edit", data)

        before = task.updated_at
        task.refresh_from_db()
        self.assertEqual(task.updated_at, before)

    def test_delete_asks_first_and_then_deletes(self):
        task = create_task(self.user)

        self.assertContains(self.client.get(f"/tasks/{task.pk}/delete"), task.title)
        self.assertTrue(Task.objects.exists())
        self.assertRedirects(self.client.post(f"/tasks/{task.pk}/delete"), "/")
        self.assertFalse(Task.objects.exists())

    def test_other_users_task_returns_404_and_is_untouched(self):
        task = create_task(self.other)
        for action in ("edit", "delete"):
            with self.subTest(action=action):
                url = f"/tasks/{task.pk}/{action}"
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(url, VALID).status_code, 404)
        self.assertEqual(Task.objects.get().title, "Buy paper")
