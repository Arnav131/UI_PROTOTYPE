from datetime import date, datetime, time, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from tasks.models import Task
from users.models import UserPreferences

User = get_user_model()


class AISuggestRescheduleTests(TestCase):
    def setUp(self):
        cache.clear()
        self.tz = ZoneInfo("UTC")
        self.user = User.objects.create_user(username="resched_u", password="StrongPassword123!")
        self.other = User.objects.create_user(username="other_r", password="StrongPassword123!")
        UserPreferences.objects.create(
            user=self.user,
            timezone="UTC",
            preferred_work_start=time(9, 0),
            preferred_work_end=time(11, 0),
            buffer_minutes=0,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.target_date = date(2026, 12, 28)

    def test_missed_critical_task_suggests_displacing_low_task_without_mutating_db(self):
        # Fill the entire 09:00-11:00 window with a flexible LOW priority task
        low_task = Task.objects.create(
            user=self.user,
            title="Low priority reading",
            priority="LOW",
            estimated_duration=timedelta(minutes=120),
            scheduled_start=datetime(2026, 12, 28, 9, 0, tzinfo=self.tz),
            scheduled_end=datetime(2026, 12, 28, 11, 0, tzinfo=self.tz),
            is_flexible=True,
            is_locked=False,
        )
        crit_task = Task.objects.create(
            user=self.user,
            title="Critical RAG homework",
            priority="CRITICAL",
            estimated_duration=timedelta(minutes=60),
            scheduled_start=datetime(2026, 12, 20, 9, 0, tzinfo=self.tz),
            scheduled_end=datetime(2026, 12, 20, 10, 0, tzinfo=self.tz),
        )

        # Ensure deterministic fallback runs cleanly (no live network call in test)
        with patch("scheduler.ai_rescheduler.settings.GROQ_API_KEY", ""):
            res = self.client.post(
                "/api/schedule/ai-suggest/",
                {"task_id": str(crit_task.id), "date": self.target_date.isoformat()},
                format="json",
            )

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data["task"]["is_missed"])
        self.assertFalse(res.data["ai_powered"])
        options = res.data["options"]
        self.assertGreaterEqual(len(options), 1)
        top = options[0]
        self.assertEqual(top["strategy"], "SWAP_PRIORITY")
        self.assertTrue(top["recommended"])
        self.assertEqual(top["reschedules"][0]["task_id"], str(low_task.id))
        # Read-only guarantee: DB was NOT modified
        low_task.refresh_from_db()
        self.assertEqual(low_task.scheduled_start, datetime(2026, 12, 28, 9, 0, tzinfo=self.tz))

    def test_cross_tenant_isolation_and_completed_rejection(self):
        other_task = Task.objects.create(user=self.other, title="Other task")
        res_other = self.client.post(
            "/api/schedule/ai-suggest/",
            {"task_id": str(other_task.id)},
            format="json",
        )
        self.assertEqual(res_other.status_code, status.HTTP_404_NOT_FOUND)

        done_task = Task.objects.create(user=self.user, title="Done", status=Task.Status.COMPLETED)
        res_done = self.client.post(
            "/api/schedule/ai-suggest/",
            {"task_id": str(done_task.id)},
            format="json",
        )
        self.assertEqual(res_done.status_code, status.HTTP_400_BAD_REQUEST)
