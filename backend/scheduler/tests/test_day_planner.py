from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from scheduler.engine import DayPlanner, ScheduleBlock, TaskRequest
from tasks.models import Task
from users.models import UserPreferences

User = get_user_model()


class DayPlannerUnitTests(TestCase):
    def setUp(self):
        self.tz = ZoneInfo("UTC")
        self.ws = datetime(2026, 12, 26, 9, 0, tzinfo=self.tz)
        self.we = datetime(2026, 12, 26, 12, 0, tzinfo=self.tz)

    def test_packs_in_priority_order_with_buffer_and_defers_overflow(self):
        candidates = [
            (TaskRequest("1", "Critical", timedelta(minutes=60), "CRITICAL", None, None, True), 100, "Critical"),
            (TaskRequest("2", "High", timedelta(minutes=60), "HIGH", None, None, True), 60, "High"),
            (TaskRequest("3", "Low overflow", timedelta(minutes=60), "LOW", None, None, True), 10, "Low"),
        ]
        result = DayPlanner.plan_day(
            candidates=candidates,
            existing_blocks=[],
            work_start=self.ws,
            work_end=self.we,
            buffer_minutes=15,
        )
        self.assertEqual([p.task_id for p in result.planned], ["1", "2"])
        # Task 1: 09:00-10:00, Task 2: 10:15-11:15 (15m buffer)
        self.assertEqual(result.planned[0].start, self.ws)
        self.assertEqual(result.planned[0].end, self.ws + timedelta(minutes=60))
        self.assertEqual(result.planned[1].start, self.ws + timedelta(minutes=75))
        self.assertEqual(len(result.deferred), 1)
        self.assertEqual(result.deferred[0].task_id, "3")

    def test_respects_locked_existing_block(self):
        locked = ScheduleBlock(
            task_id="locked",
            title="Standup",
            start=datetime(2026, 12, 26, 9, 30, tzinfo=self.tz),
            end=datetime(2026, 12, 26, 10, 0, tzinfo=self.tz),
            priority="HIGH",
            is_locked=True,
            is_flexible=False,
        )
        candidates = [
            (TaskRequest("1", "Deep Work", timedelta(minutes=60), "HIGH", None, None, True), 60, "High"),
        ]
        result = DayPlanner.plan_day(
            candidates=candidates,
            existing_blocks=[locked],
            work_start=self.ws,
            work_end=self.we,
            buffer_minutes=10,
        )
        self.assertEqual(len(result.planned), 1)
        # Must start after locked block end (10:00) + 10m buffer = 10:10
        self.assertEqual(result.planned[0].start, datetime(2026, 12, 26, 10, 10, tzinfo=self.tz))

    def test_max_tasks_cap(self):
        candidates = [
            (TaskRequest("1", "A", timedelta(minutes=30), "HIGH", None, None, True), 60, "High"),
            (TaskRequest("2", "B", timedelta(minutes=30), "MEDIUM", None, None, True), 30, "Medium"),
            (TaskRequest("3", "C", timedelta(minutes=30), "LOW", None, None, True), 10, "Low"),
        ]
        result = DayPlanner.plan_day(
            candidates=candidates,
            existing_blocks=[],
            work_start=self.ws,
            work_end=self.we,
            buffer_minutes=0,
            max_tasks=2,
        )
        self.assertEqual(len(result.planned), 2)
        self.assertEqual(len(result.deferred), 1)
        self.assertEqual(result.deferred[0].reason, "Daily task limit reached")


class DayPlannerAPITests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="planner_u", password="StrongPassword123!")
        self.other = User.objects.create_user(username="other_u", password="StrongPassword123!")
        UserPreferences.objects.create(
            user=self.user,
            timezone="UTC",
            preferred_work_start=time(9, 0),
            preferred_work_end=time(13, 0),
            buffer_minutes=10,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.target_date = date(2026, 12, 27)

    def test_plan_day_dry_run_then_apply_atomically(self):
        t_low = Task.objects.create(
            user=self.user, title="Low", priority="LOW", estimated_duration=timedelta(minutes=60)
        )
        t_crit = Task.objects.create(
            user=self.user, title="Critical", priority="CRITICAL", estimated_duration=timedelta(minutes=60)
        )
        other_task = Task.objects.create(
            user=self.other, title="Other", priority="CRITICAL", estimated_duration=timedelta(minutes=60)
        )

        # Dry run must not mutate DB
        preview = self.client.post(
            "/api/schedule/plan-day/",
            {"date": self.target_date.isoformat(), "apply": False},
            format="json",
        )
        self.assertEqual(preview.status_code, status.HTTP_200_OK)
        self.assertFalse(preview.data["applied"])
        self.assertEqual([p["task_id"] for p in preview.data["planned"]], [str(t_crit.id), str(t_low.id)])
        t_crit.refresh_from_db()
        self.assertIsNone(t_crit.scheduled_start)

        # Apply commits changes and leaves other user untouched
        applied = self.client.post(
            "/api/schedule/plan-day/",
            {"date": self.target_date.isoformat(), "buffer_minutes": 15, "apply": True},
            format="json",
        )
        self.assertEqual(applied.status_code, status.HTTP_200_OK)
        self.assertTrue(applied.data["applied"])
        t_crit.refresh_from_db()
        t_low.refresh_from_db()
        other_task.refresh_from_db()
        self.assertIsNotNone(t_crit.scheduled_start)
        self.assertIsNotNone(t_low.scheduled_start)
        self.assertEqual(int((t_low.scheduled_start - t_crit.scheduled_end).total_seconds() // 60), 15)
        self.assertIsNone(other_task.scheduled_start)

    def test_book_slot_rejects_locked_overlap(self):
        tz = ZoneInfo("UTC")
        Task.objects.create(
            user=self.user,
            title="Locked Meeting",
            scheduled_start=datetime(2026, 12, 27, 10, 0, tzinfo=tz),
            scheduled_end=datetime(2026, 12, 27, 11, 0, tzinfo=tz),
            is_locked=True,
            is_flexible=False,
        )
        t = Task.objects.create(
            user=self.user,
            title="Flexible Task",
            estimated_duration=timedelta(minutes=45),
        )

        # Overlapping locked task -> 400
        bad = self.client.post(
            "/api/schedule/book-slot/",
            {"task_id": str(t.id), "start": "2026-12-27T10:30:00Z"},
            format="json",
        )
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)

        # Non-overlapping slot -> 200
        ok = self.client.post(
            "/api/schedule/book-slot/",
            {"task_id": str(t.id), "start": "2026-12-27T11:00:00Z"},
            format="json",
        )
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.assertEqual(ok.data["status"], "BOOKED")

    def test_apply_proposal_rejects_completed_and_locked_displacement(self):
        tz = ZoneInfo("UTC")
        done = Task.objects.create(
            user=self.user, title="Done", status=Task.Status.COMPLETED
        )
        res_done = self.client.post(
            "/api/schedule/apply/",
            {
                "task_id": str(done.id),
                "proposed_start": "2026-12-27T09:00:00Z",
                "proposed_end": "2026-12-27T10:00:00Z",
            },
            format="json",
        )
        self.assertEqual(res_done.status_code, status.HTTP_400_BAD_REQUEST)

        primary = Task.objects.create(user=self.user, title="Primary")
        locked = Task.objects.create(
            user=self.user,
            title="Locked",
            is_locked=True,
            is_flexible=False,
            scheduled_start=datetime(2026, 12, 27, 9, 0, tzinfo=tz),
            scheduled_end=datetime(2026, 12, 27, 10, 0, tzinfo=tz),
        )
        res_lock = self.client.post(
            "/api/schedule/apply/",
            {
                "task_id": str(primary.id),
                "proposed_start": "2026-12-27T09:00:00Z",
                "proposed_end": "2026-12-27T10:00:00Z",
                "reschedules": [
                    {
                        "task_id": str(locked.id),
                        "proposed_start": "2026-12-27T11:00:00Z",
                        "proposed_end": "2026-12-27T12:00:00Z",
                    }
                ],
            },
            format="json",
        )
        self.assertEqual(res_lock.status_code, status.HTTP_400_BAD_REQUEST)
