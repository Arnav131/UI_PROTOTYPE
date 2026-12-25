from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from assistant.models import ChatMessage, ConversationSession
from tasks.models import Task
from users.models import UserPreferences

User = get_user_model()


class ProductionHardeningRegressionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="prod_user",
            email="prod@example.com",
            password="StrongPassword123!",
        )
        UserPreferences.objects.create(user=self.user, timezone="UTC")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_logout_blacklists_refresh_token(self):
        refresh = RefreshToken.for_user(self.user)
        res = self.client.post("/api/auth/logout/", {"refresh": str(refresh)}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        # Reusing blacklisted refresh token must fail
        anon = APIClient()
        ref_res = anon.post("/api/auth/refresh/", {"refresh": str(refresh)}, format="json")
        self.assertEqual(ref_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_duplicate_email_registration_rejected(self):
        anon = APIClient()
        res = anon.post(
            "/api/auth/register/",
            {
                "username": "second_user",
                "email": "PROD@example.com",
                "password": "StrongPassword123!",
                "password_confirm": "StrongPassword123!",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", res.data)

    def test_preferences_validation_rejects_bad_timezone_and_hours(self):
        res_tz = self.client.put("/api/preferences/", {"timezone": "Mars/Olympus"}, format="json")
        self.assertEqual(res_tz.status_code, status.HTTP_400_BAD_REQUEST)

        res_hours = self.client.put(
            "/api/preferences/",
            {"preferred_work_start": "18:00:00", "preferred_work_end": "09:00:00"},
            format="json",
        )
        self.assertEqual(res_hours.status_code, status.HTTP_400_BAD_REQUEST)

        res_dur = self.client.put("/api/preferences/", {"default_task_duration": -5}, format="json")
        self.assertEqual(res_dur.status_code, status.HTTP_400_BAD_REQUEST)

    def test_task_partial_patch_rejects_start_after_existing_end(self):
        tz = ZoneInfo("UTC")
        task = Task.objects.create(
            user=self.user,
            title="Bounded task",
            scheduled_start=datetime(2026, 12, 27, 10, 0, tzinfo=tz),
            scheduled_end=datetime(2026, 12, 27, 11, 0, tzinfo=tz),
        )
        res = self.client.patch(
            f"/api/tasks/{task.id}/",
            {"scheduled_start": "2026-12-27T12:00:00Z"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_health_check_does_not_leak_exception_details(self):
        anon = APIClient()
        with patch("config.urls.connection.cursor", side_effect=RuntimeError("SECRET_DB_PASSWORD=boom")):
            res = anon.get("/api/health/")
        self.assertEqual(res.status_code, 503)
        self.assertNotIn("SECRET_DB_PASSWORD", res.content.decode())

    def test_assistant_null_title_and_invalid_clear_uuid(self):
        res_null = self.client.post("/api/assistant/sessions/", {"title": None}, format="json")
        self.assertEqual(res_null.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_null.data["title"], "New Conversation")

        res_bad = self.client.post("/api/assistant/clear/", {"session_id": "not-a-uuid"}, format="json")
        self.assertEqual(res_bad.status_code, status.HTTP_400_BAD_REQUEST)

    def test_assistant_passes_newest_20_messages_chronologically(self):
        session = ConversationSession.objects.create(user=self.user, title="Long chat")
        base_time = datetime(2026, 12, 25, 10, 0, 0, tzinfo=ZoneInfo("UTC"))
        for i in range(25):
            msg = ChatMessage.objects.create(
                session=session,
                sender=ChatMessage.Sender.USER,
                text=f"msg-{i}",
            )
            ChatMessage.objects.filter(id=msg.id).update(
                created_at=base_time + timedelta(seconds=i)
            )

        with patch("assistant.views.ai_service_instance.generate_chat_response") as mock_ai:
            mock_ai.return_value = {
                "reply": "ok",
                "tool_calls": [],
                "tool_results": [],
                "proposals": [],
            }
            res = self.client.post(
                "/api/assistant/chat/",
                {"session_id": str(session.id), "message": "latest"},
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_200_OK)
            history = mock_ai.call_args.kwargs["conversation_history"]
            self.assertEqual(len(history), 20)
            self.assertEqual(history[0]["content"], "msg-5")
            self.assertEqual(history[-1]["content"], "msg-24")
