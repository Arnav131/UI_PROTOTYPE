from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from goals.models import Goal
from tasks.models import Task

User = get_user_model()


class TaskSecurityTests(APITestCase):
    """Test security boundaries and multi-tenant isolation on tasks."""

    def setUp(self):
        self.user_a = User.objects.create_user(username='user_a', password='StrongPassword123!')
        self.user_b = User.objects.create_user(username='user_b', password='StrongPassword123!')

        self.goal_b = Goal.objects.create(user=self.user_b, title="User B Secret Goal")
        self.task_list_url = reverse('task-list')

    def test_cross_tenant_goal_assignment_rejected(self):
        """User A cannot assign User B's goal to a newly created task (IDOR prevention)."""
        self.client.force_authenticate(user=self.user_a)
        payload = {
            'title': 'User A Malicious Task',
            'goal': str(self.goal_b.id),
        }
        response = self.client.post(self.task_list_url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('goal', response.data)
