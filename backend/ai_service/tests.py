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
        """Verify AI tool declarations exclude scheduling/proposal tools."""
        names = [t["function"]["name"] for t in TOOL_DEFINITIONS]
        self.assertEqual(names, ["create_task", "query_tasks"])
        self.assertNotIn("propose_schedule", names)
        self.assertNotIn("reschedule_task", names)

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

    def test_removed_scheduling_tools_rejected(self):
        """Verify propose_schedule and reschedule_task are rejected by dispatcher."""
        res_prop = dispatch_tool_call(self.user, "propose_schedule", {})
        res_resched = dispatch_tool_call(self.user, "reschedule_task", {})
        self.assertFalse(res_prop["success"])
        self.assertFalse(res_resched["success"])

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
