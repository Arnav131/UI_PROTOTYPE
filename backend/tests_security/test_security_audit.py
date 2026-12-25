"""
Automated Comprehensive Security Audit Test Suite.
Validates:
1. Weak password rejection (complexity & length enforcement)
2. Cross-Tenant IDOR Defenses (Tasks, Goals, Assistant sessions, Tool calls)
3. JWT Authentication & Tampering resistance
4. Timezone isolation across user boundaries
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from datetime import datetime, timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status

from tasks.models import Task
from goals.models import Goal
from assistant.models import ConversationSession, ChatMessage
from users.models import UserPreferences
from ai_service.tools import execute_query_tasks

User = get_user_model()


class ComprehensiveSecurityAuditTestCase(TestCase):
    def setUp(self):
        self.client_a = APIClient()
        self.client_b = APIClient()
        self.anon_client = APIClient()

        # Create two distinct tenants
        self.user_a = User.objects.create_user(
            username="victim_alice",
            email="alice@example.com",
            password="StrongPassword123!"
        )
        self.user_b = User.objects.create_user(
            username="attacker_bob",
            email="bob@example.com",
            password="StrongPassword123!"
        )

        # Authenticate clients
        self.client_a.force_authenticate(user=self.user_a)
        self.client_b.force_authenticate(user=self.user_b)

    def test_sec_01_weak_passwords_rejected(self):
        """Security Check 1: User registration rejects weak passwords."""
        weak_passwords = [
            "short",              # < 8 chars
            "12345678",           # entirely numeric
            "password",           # too common
            "password123",        # common dictionary pattern
        ]

        for weak in weak_passwords:
            res = self.anon_client.post('/api/auth/register/', {
                'username': f'test_{weak[:5]}',
                'email': f'{weak[:5]}@example.com',
                'password': weak,
                'password_confirm': weak,
            }, format='json')
            self.assertEqual(
                res.status_code, status.HTTP_400_BAD_REQUEST,
                f"Password '{weak}' should have been rejected by AUTH_PASSWORD_VALIDATORS!"
            )
            self.assertIn(
                'password', res.data,
                f"Expected password validation error for '{weak}', got: {res.data}"
            )

    def test_sec_02_task_idor_isolation(self):
        """Security Check 2: Attacker Bob cannot read, modify, or delete Alice's tasks."""
        # Alice creates a sensitive task
        task_a = Task.objects.create(
            user=self.user_a,
            title="Alice Confidential Strategy",
            description="Super confidential data"
        )

        # Bob attempts GET
        res_get = self.client_b.get(f'/api/tasks/{task_a.id}/')
        self.assertEqual(res_get.status_code, status.HTTP_404_NOT_FOUND, "IDOR: Bob was able to read Alice's task!")

        # Bob attempts PATCH
        res_patch = self.client_b.patch(f'/api/tasks/{task_a.id}/', {'title': 'Hacked by Bob'})
        self.assertEqual(res_patch.status_code, status.HTTP_404_NOT_FOUND, "IDOR: Bob was able to modify Alice's task!")
        task_a.refresh_from_db()
        self.assertEqual(task_a.title, "Alice Confidential Strategy")

        # Bob attempts DELETE
        res_del = self.client_b.delete(f'/api/tasks/{task_a.id}/')
        self.assertEqual(res_del.status_code, status.HTTP_404_NOT_FOUND, "IDOR: Bob was able to delete Alice's task!")
        self.assertTrue(Task.objects.filter(id=task_a.id).exists())

        # Bob attempts Complete
        res_comp = self.client_b.post(f'/api/tasks/{task_a.id}/complete/')
        self.assertEqual(res_comp.status_code, status.HTTP_404_NOT_FOUND, "IDOR: Bob was able to complete Alice's task!")

    def test_sec_03_goal_idor_isolation(self):
        """Security Check 3: Attacker Bob cannot read, modify, complete, or link Alice's goals."""
        goal_a = Goal.objects.create(user=self.user_a, title="Alice Secret Goal")
        task_b = Task.objects.create(user=self.user_b, title="Bob Task")

        # Bob attempts GET
        res_get = self.client_b.get(f'/api/goals/{goal_a.id}/')
        self.assertEqual(res_get.status_code, status.HTTP_404_NOT_FOUND, "IDOR: Bob read Alice's goal!")

        # Bob attempts to link his task to Alice's goal
        res_link = self.client_b.post(f'/api/goals/{goal_a.id}/link_task/', {'task_id': str(task_b.id)}, format='json')
        self.assertEqual(res_link.status_code, status.HTTP_404_NOT_FOUND, "IDOR: Bob attached to Alice's goal!")

        # Bob attempts to link Alice's task to Bob's goal
        goal_b = Goal.objects.create(user=self.user_b, title="Bob Goal")
        task_a = Task.objects.create(user=self.user_a, title="Alice Task")
        res_cross_link = self.client_b.post(f'/api/goals/{goal_b.id}/link_task/', {'task_id': str(task_a.id)}, format='json')
        self.assertEqual(res_cross_link.status_code, status.HTTP_404_NOT_FOUND, "IDOR: Bob linked Alice's task to his goal!")

    def test_sec_04_assistant_chat_session_isolation(self):
        """Security Check 4: Attacker Bob cannot view or inject messages into Alice's AI chat thread."""
        session_a = ConversationSession.objects.create(user=self.user_a, title="Alice Private Consultation")
        ChatMessage.objects.create(session=session_a, sender=ChatMessage.Sender.USER, text="My private plan")

        # Bob attempts GET session detail
        res_get = self.client_b.get(f'/api/assistant/sessions/{session_a.id}/')
        self.assertEqual(res_get.status_code, status.HTTP_404_NOT_FOUND, "IDOR: Bob read Alice's chat session!")

        # Bob attempts POST message into Alice's session
        res_post = self.client_b.post('/api/assistant/chat/', {
            'message': 'Malicious prompt injection',
            'session_id': str(session_a.id)
        }, format='json')
        self.assertEqual(res_post.status_code, status.HTTP_404_NOT_FOUND, "IDOR: Bob injected message into Alice's session!")

    def test_sec_05_ai_tool_query_tasks_isolation(self):
        """Security Check 5: AI Tool Calling query_tasks strictly respects user boundaries."""
        Task.objects.create(user=self.user_a, title="Alice Secret Project", status=Task.Status.TODO)
        Task.objects.create(user=self.user_b, title="Bob Regular Task", status=Task.Status.TODO)

        # Bob triggers query_tasks tool execution
        tool_res = execute_query_tasks(user=self.user_b, status="ALL")
        self.assertTrue(tool_res["success"])
        returned_titles = [t["title"] for t in tool_res["tasks"]]

        self.assertIn("Bob Regular Task", returned_titles)
        self.assertNotIn("Alice Secret Project", returned_titles, "LEAK: Alice's task was exposed via Bob's AI query_tasks!")

    def test_sec_06_jwt_token_tampering_rejected(self):
        """Security Check 6: Forged or malformed JWT tokens are rejected with 401."""
        tampered_client = APIClient()
        tampered_client.credentials(HTTP_AUTHORIZATION='Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.forged.signature')

        res = tampered_client.get('/api/tasks/')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED, "Forged JWT token was not rejected!")

        res_anon = self.anon_client.get('/api/tasks/')
        self.assertEqual(res_anon.status_code, status.HTTP_401_UNAUTHORIZED, "Unauthenticated request was not rejected!")

    def test_sec_07_timezone_middleware_isolation(self):
        """Security Check 7: Users activate their individual timezone without leaking across sessions."""
        UserPreferences.objects.create(user=self.user_a, timezone="Asia/Kolkata")
        UserPreferences.objects.create(user=self.user_b, timezone="America/New_York")

        # Request as Alice -> time returns in Kolkata
        res_a = self.client_a.get('/api/preferences/')
        self.assertEqual(res_a.data['timezone'], 'Asia/Kolkata')

        # Request as Bob -> time returns in New York
        res_b = self.client_b.get('/api/preferences/')
        self.assertEqual(res_b.data['timezone'], 'America/New_York')

    def test_sec_08_health_check_endpoint(self):
        """Security Check 8: Health checks return 200 OK without exposing sensitive credentials."""
        res_api = self.anon_client.get('/api/health/')
        self.assertEqual(res_api.status_code, status.HTTP_200_OK)
        self.assertEqual(res_api.json().get('status'), 'ok')
        self.assertEqual(res_api.json().get('database'), 'connected')

        res_root = self.anon_client.get('/healthz/')
        self.assertEqual(res_root.status_code, status.HTTP_200_OK)


if __name__ == '__main__':
    from django.test.runner import DiscoverRunner
    runner = DiscoverRunner(verbosity=2)
    failures = runner.run_tests(['tests_security'])
    sys.exit(bool(failures))
