from io import StringIO

from django.core.management import call_command
from django.test import TestCase


class ApiDocsTests(TestCase):
    def test_documentation_is_open(self):
        for url in ("/api/docs", "/api/schema"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_schema_is_valid_and_has_no_warnings(self):
        output = StringIO()
        call_command("spectacular", "--validate", "--fail-on-warn", stdout=output)

        for text in ("list_tasks", "create_task", "update_task", "delete_task", "ApiKey"):
            self.assertIn(text, output.getvalue())
