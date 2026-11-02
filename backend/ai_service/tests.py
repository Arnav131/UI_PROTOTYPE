from datetime import datetime, timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone

from tasks.models import Task
from users.models import UserPreferences
from ai_service.tools import (
    TOOL_DEFINITIONS,
    dispatch_tool_call,
    execute_create_task,
    execute_query_tasks,
    execute_propose_schedule,
    execute_reschedule_task,
)
from ai_service.client import build_system_prompt, AssistantAIService

User = get_user_model()


class AIServiceToolsTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", email="test@example.com", password="Password123!")
        self.other_user = User.objects.create_user(username="otheruser", email="other@example.com", password="Password123!")
        self.prefs, _ = UserPreferences.objects.get_or_create(
            user=self.user,
            assistant_tone="friendly",
            timezone="Asia/Kolkata"
        )

    def test_tool_definitions_schema(self):
        """Verify tool declarations conform to required schema."""
        self.assertGreaterEqual(len(TOOL_DEFINITIONS), 4)
        names = [t["function"]["name"] for t in TOOL_DEFINITIONS]
        self.assertIn("create_task", names)
        self.assertIn("query_tasks", names)
        self.assertIn("propose_schedule", names)
        self.assertIn("reschedule_task", names)

    def test_execute_create_task(self):
        """Verify task creation via tool call."""
        res = execute_create_task(
            user=self.user,
            title="Write documentation",
            priority="HIGH",
            duration_minutes=45,
            description="Write API specs"
        )
        self.assertTrue(res["success"])
        self.assertEqual(res["task"]["title"], "Write documentation")
        self.assertEqual(res["task"]["priority"], Task.Priority.HIGH)
        self.assertEqual(res["task"]["duration_minutes"], 45)

        # Verify DB persistence
        task = Task.objects.get(id=res["task"]["id"])
        self.assertEqual(task.user, self.user)
        self.assertEqual(task.estimated_duration, timedelta(minutes=45))

    def test_execute_query_tasks_isolation(self):
        """Verify query_tasks only returns the calling user's tasks."""
        Task.objects.create(user=self.user, title="My Task 1", status=Task.Status.TODO)
        Task.objects.create(user=self.user, title="My Task 2", status=Task.Status.COMPLETED)
        Task.objects.create(user=self.other_user, title="Other Task", status=Task.Status.TODO)

        # Default query retrieves only active tasks of self.user
        res = execute_query_tasks(user=self.user, status="ACTIVE")
        self.assertTrue(res["success"])
        titles = [t["title"] for t in res["tasks"]]
        self.assertIn("My Task 1", titles)
        self.assertNotIn("My Task 2", titles)
        self.assertNotIn("Other Task", titles)

    def test_execute_propose_schedule(self):
        """Verify propose_schedule returns structured proposal with requires_confirmation."""
        task = Task.objects.create(
            user=self.user,
            title="Deep Work Session",
            estimated_duration=timedelta(minutes=60)
        )
        res = execute_propose_schedule(user=self.user, task_id=str(task.id))
        self.assertTrue(res["success"])
        self.assertIn("proposal", res)
        proposal = res["proposal"]
        self.assertEqual(proposal["task_id"], str(task.id))
        self.assertTrue(proposal["requires_confirmation"])
        self.assertIn("proposed_start", proposal)
        self.assertIn("proposed_end", proposal)

    def test_execute_reschedule_task(self):
        """Verify reschedule_task prepares a proposal requiring confirmation."""
        now = timezone.now()
        task = Task.objects.create(
            user=self.user,
            title="Existing Meeting",
            scheduled_start=now + timedelta(hours=1),
            scheduled_end=now + timedelta(hours=2)
        )
        target_start = (now + timedelta(days=1, hours=3)).isoformat()
        res = execute_reschedule_task(user=self.user, task_id=str(task.id), new_start=target_start)
        self.assertTrue(res["success"])
        self.assertTrue(res["proposal"]["requires_confirmation"])
        self.assertEqual(res["proposal"]["task_id"], str(task.id))

    def test_build_system_prompt(self):
        """Verify system prompt includes user tone and timezone."""
        prompt = build_system_prompt(self.user)
        self.assertIn("Asia/Kolkata", prompt)
        self.assertIn("Friendly", prompt)

    def test_offline_fallback_when_no_api_key(self):
        """Verify offline response when API key is blank."""
        service = AssistantAIService()
        service.api_key = ""
        res = service.generate_chat_response(self.user, [], "Hello")
        self.assertIn("offline mode", res["reply"].lower())
