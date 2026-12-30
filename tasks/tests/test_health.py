from django.test import TestCase


class HealthTests(TestCase):
    def test_health_returns_200_when_database_is_reachable(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_health_rejects_other_methods(self):
        self.assertEqual(self.client.post("/health").status_code, 405)
