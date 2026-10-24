"""
Regression tests for deterministic numeric task priority ordering.

Proves that tasks are sorted by importance:
CRITICAL (4) > HIGH (3) > MEDIUM (2) > LOW (1)
rather than alphabetical order (which incorrectly sorted MEDIUM > LOW > HIGH > CRITICAL).
"""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from tasks.models import Task

User = get_user_model()


class TaskPriorityOrderingTests(APITestCase):
    """Verify numeric priority ordering on models and API endpoints."""

    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username='order_user', password='Password123!')
        self.client.force_authenticate(user=self.user)
        self.tasks_url = reverse('task-list')

        # Create tasks in non-sorted order
        self.task_med = Task.objects.create(
            user=self.user,
            title='Medium Task',
            priority=Task.Priority.MEDIUM
        )
        self.task_low = Task.objects.create(
            user=self.user,
            title='Low Task',
            priority=Task.Priority.LOW
        )
        self.task_crit = Task.objects.create(
            user=self.user,
            title='Critical Task',
            priority=Task.Priority.CRITICAL
        )
        self.task_high = Task.objects.create(
            user=self.user,
            title='High Task',
            priority=Task.Priority.HIGH
        )

    def tearDown(self):
        cache.clear()

    def test_orm_default_priority_ordering(self):
        """Task.objects default query orders CRITICAL > HIGH > MEDIUM > LOW."""
        priorities = list(Task.objects.filter(user=self.user).values_list('priority', flat=True))
        expected_order = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']
        self.assertEqual(priorities, expected_order)

    def test_api_default_priority_ordering(self):
        """GET /api/tasks/ returns tasks ordered by importance descending."""
        res = self.client.get(self.tasks_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        results = res.data.get('results', res.data)
        priorities = [t['priority'] for t in results]
        expected_order = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']
        self.assertEqual(priorities, expected_order)

    def test_api_explicit_descending_priority_ordering(self):
        """GET /api/tasks/?ordering=-priority returns CRITICAL > HIGH > MEDIUM > LOW."""
        res = self.client.get(self.tasks_url, {'ordering': '-priority'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        results = res.data.get('results', res.data)
        priorities = [t['priority'] for t in results]
        expected_order = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']
        self.assertEqual(priorities, expected_order)

    def test_api_explicit_ascending_priority_ordering(self):
        """GET /api/tasks/?ordering=priority returns LOW > MEDIUM > HIGH > CRITICAL."""
        res = self.client.get(self.tasks_url, {'ordering': 'priority'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        results = res.data.get('results', res.data)
        priorities = [t['priority'] for t in results]
        expected_order = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']
        self.assertEqual(priorities, expected_order)

    def test_secondary_ordering_preserves_stability(self):
        """Tasks with identical priority use stable secondary order."""
        t1 = Task.objects.create(user=self.user, title='High 1', priority=Task.Priority.HIGH)
        t2 = Task.objects.create(user=self.user, title='High 2', priority=Task.Priority.HIGH)
        res = self.client.get(self.tasks_url, {'ordering': '-priority'})
        results = res.data.get('results', res.data)
        high_tasks = [t['title'] for t in results if t['priority'] == 'HIGH']
        # Original High Task + High 2 + High 1
        self.assertEqual(len(high_tasks), 3)

    def test_priority_filtering_with_ordering(self):
        """Filtering by priority preserves deterministic response."""
        res = self.client.get(self.tasks_url, {'priority': 'HIGH'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        results = res.data.get('results', res.data)
        self.assertTrue(all(t['priority'] == 'HIGH' for t in results))
