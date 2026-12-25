import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


class Phase4ObservabilityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="obs_user",
            email="obs@example.com",
            password="StrongPassword123!",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_request_id_generated_and_returned(self):
        res = self.client.get("/api/auth/me/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("X-Request-ID", res)
        self.assertGreaterEqual(len(res["X-Request-ID"]), 16)

    def test_valid_client_request_id_is_echoed(self):
        res = self.client.get("/api/auth/me/", HTTP_X_REQUEST_ID="req-abc-12345")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res["X-Request-ID"], "req-abc-12345")

    def test_invalid_request_id_is_replaced(self):
        res = self.client.get("/api/auth/me/", HTTP_X_REQUEST_ID="bad id with spaces\nheader-inject")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertNotIn(" ", res["X-Request-ID"])
        self.assertNotIn("\n", res["X-Request-ID"])

    def test_structured_log_excludes_secrets_and_includes_metadata(self):
        with patch("config.middleware.request_logger.info") as mock_log:
            res = self.client.get("/api/auth/me/", HTTP_AUTHORIZATION="Bearer super-secret-token")
            self.assertEqual(res.status_code, status.HTTP_200_OK)
            mock_log.assert_called_once()
            logged_raw = mock_log.call_args.args[0]
            self.assertNotIn("super-secret-token", logged_raw)
            parsed = json.loads(logged_raw)
            self.assertEqual(parsed["method"], "GET")
            self.assertEqual(parsed["path"], "/api/auth/me/")
            self.assertEqual(parsed["status"], 200)
            self.assertEqual(parsed["request_id"], res["X-Request-ID"])
            self.assertIn("duration_ms", parsed)
