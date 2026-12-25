from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from tasks.models import Task
from tasks.priority import compute_priority_score
from users.models import UserPreferences

User = get_user_model()


class PriorityScoringUnitTests(TestCase):
    def setUp(self):
        self.tz = ZoneInfo("UTC")
        self.now = datetime(2026, 12, 25, 10, 0, 0, tzinfo=self.tz)

    def test_base_priority_order(self):
        scores = {
            p: compute_priority_score(priority=p, now=self.now, tz=self.tz)["score"]
            for p in ("CRITICAL", "HIGH", "MEDIUM", "LOW")
        }
        self.assertGreater(scores["CRITICAL"], scores["HIGH"])
        self.assertGreater(scores["HIGH"], scores["MEDIUM"])
        self.assertGreater(scores["MEDIUM"], scores["LOW"])

    def test_overdue_medium_beats_unconstrained_high(self):
        overdue_med = compute_priority_score(
            priority="MEDIUM",
            deadline=self.now - timedelta(hours=2),
            now=self.now,
            tz=self.tz,
        )
        plain_high = compute_priority_score(
            priority="HIGH",
            now=self.now,
            tz=self.tz,
        )
        self.assertGreater(overdue_med["score"], plain_high["score"])
        self.assertEqual(overdue_med["primary_reason"], "Overdue")

    def test_due_today_and_tomorrow_boosts(self):
        due_today = compute_priority_score(
            priority="MEDIUM",
            deadline=self.now + timedelta(hours=4),
            now=self.now,
            tz=self.tz,
        )
        due_tomorrow = compute_priority_score(
            priority="MEDIUM",
            deadline=self.now + timedelta(days=1),
            now=self.now,
            tz=self.tz,
        )
        no_deadline = compute_priority_score(priority="MEDIUM", now=self.now, tz=self.tz)
        self.assertGreater(due_today["score"], due_tomorrow["score"])
        self.assertGreater(due_tomorrow["score"], no_deadline["score"])
        self.assertEqual(due_today["primary_reason"], "Due today")
        self.assertEqual(due_tomorrow["primary_reason"], "Due tomorrow")

    def test_quick_win_tiebreaker(self):
        quick = compute_priority_score(
            priority="MEDIUM",
            estimated_duration=timedelta(minutes=15),
            now=self.now,
            tz=self.tz,
        )
        long_task = compute_priority_score(
            priority="MEDIUM",
            estimated_duration=timedelta(minutes=90),
            now=self.now,
            tz=self.tz,
        )
        self.assertGreater(quick["score"], long_task["score"])
        self.assertEqual(quick["primary_reason"], "Quick win")

    def test_aging_nudge_only_for_unscheduled(self):
        old_unscheduled = compute_priority_score(
            priority="LOW",
            created_at=self.now - timedelta(days=10),
            scheduled_start=None,
            now=self.now,
            tz=self.tz,
        )
        old_scheduled = compute_priority_score(
            priority="LOW",
            created_at=self.now - timedelta(days=10),
            scheduled_start=self.now + timedelta(hours=1),
            now=self.now,
            tz=self.tz,
        )
        self.assertGreater(old_unscheduled["score"], old_scheduled["score"])
        self.assertIn("Aging", old_unscheduled["reasons"])

    def test_completed_task_score_is_zero(self):
        done = compute_priority_score(
            priority="CRITICAL",
            status="COMPLETED",
            deadline=self.now - timedelta(days=2),
            now=self.now,
            tz=self.tz,
        )
        self.assertEqual(done["score"], 0)
        self.assertEqual(done["primary_reason"], "Done")


class PriorityTaskAPITests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="prio_user", password="StrongPassword123!")
        UserPreferences.objects.create(user=self.user, timezone="UTC")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_unscheduled_filter_and_smart_ordering(self):
        now = timezone.now()
        low = Task.objects.create(user=self.user, title="Low later", priority="LOW")
        overdue = Task.objects.create(
            user=self.user,
            title="Overdue medium",
            priority="MEDIUM",
            deadline=now - timedelta(hours=3),
        )
        scheduled = Task.objects.create(
            user=self.user,
            title="Already scheduled",
            priority="CRITICAL",
            scheduled_start=now + timedelta(hours=2),
            scheduled_end=now + timedelta(hours=3),
        )
        high = Task.objects.create(user=self.user, title="Plain high", priority="HIGH")

        res = self.client.get("/api/tasks/?unscheduled=true&ordering=smart")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        titles = [t["title"] for t in res.data["results"]]
        self.assertNotIn(scheduled.title, titles)
        self.assertEqual(titles[0], overdue.title)
        self.assertEqual(titles[1], high.title)
        self.assertEqual(titles[2], low.title)
        self.assertIn("priority_score", res.data["results"][0])
        self.assertEqual(res.data["results"][0]["priority_reason"], "Overdue")

    def test_unschedule_action_clears_slot(self):
        now = timezone.now()
        task = Task.objects.create(
            user=self.user,
            title="Scheduled Task",
            scheduled_start=now + timedelta(hours=1),
            scheduled_end=now + timedelta(hours=2),
        )
        res = self.client.post(f"/api/tasks/{task.id}/unschedule/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        task.refresh_from_db()
        self.assertIsNone(task.scheduled_start)
        self.assertIsNone(task.scheduled_end)

    def test_invalid_status_or_priority_returns_400(self):
        self.assertEqual(self.client.get("/api/tasks/?status=NOPE").status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.client.get("/api/tasks/?priority=ULTRA").status_code, status.HTTP_400_BAD_REQUEST)
