"""
Regression tests for API input validation and HTTP error status codes.

Verifies:
- Malformed dates in free-slots return HTTP 400
- Malformed dates in conflicts return HTTP 400
- Invalid UUID in propose schedule returns HTTP 400
- Missing parameters return HTTP 400
- Malformed date filter in /api/tasks/?date=... returns HTTP 400
- Valid dates, parameters, and UUIDs return HTTP 200
- Unauthenticated requests return HTTP 401
- Cross-user resource access returns HTTP 404
"""

import uuid
from datetime import timedelta, time
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from tasks.models import Task
from users.models import UserPreferences

User = get_user_model()


class APIInputValidationTests(APITestCase):
    """Verify input validation and proper HTTP error responses."""

    def setUp(self):
        cache.clear()
        self.user_a = User.objects.create_user(username='user_a', password='Password123!')
        self.user_b = User.objects.create_user(username='user_b', password='Password123!')

        UserPreferences.objects.create(
            user=self.user_a,
            preferred_work_start=time(9, 0),
            preferred_work_end=time(17, 0)
        )
        UserPreferences.objects.create(
            user=self.user_b,
            preferred_work_start=time(9, 0),
            preferred_work_end=time(17, 0)
        )

        self.client.force_authenticate(user=self.user_a)

        self.free_slots_url = reverse('schedule-free-slots')
        self.conflicts_url = reverse('schedule-conflicts')
        self.propose_url = reverse('schedule-propose')
        self.tasks_url = reverse('task-list')

        self.task_a = Task.objects.create(
            user=self.user_a,
            title='Task A',
            estimated_duration=timedelta(hours=1),
            status=Task.Status.TODO
        )

    def tearDown(self):
        cache.clear()

    # --- Free Slots Validation ---

    def test_free_slots_malformed_date_returns_400(self):
        """Malformed date parameter returns HTTP 400."""
        res = self.client.get(self.free_slots_url, {'date': 'invalid-date-format'})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('date', res.data)

    def test_free_slots_missing_date_defaults_safely(self):
        """Omitted date defaults to today and returns HTTP 200."""
        res = self.client.get(self.free_slots_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_free_slots_valid_date(self):
        """Valid YYYY-MM-DD date returns HTTP 200."""
        res = self.client.get(self.free_slots_url, {'date': '2026-10-25'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_free_slots_unauthenticated(self):
        """Unauthenticated request to free-slots returns HTTP 401."""
        self.client.logout()
        res = self.client.get(self.free_slots_url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- Conflicts Validation ---

    def test_conflicts_malformed_date_returns_400(self):
        """Malformed date in conflicts returns HTTP 400."""
        res = self.client.get(self.conflicts_url, {'date': 'not-a-real-date'})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('date', res.data)

    def test_conflicts_missing_date_defaults_safely(self):
        """Omitted date defaults to today and returns HTTP 200."""
        res = self.client.get(self.conflicts_url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_conflicts_valid_date(self):
        """Valid YYYY-MM-DD date in conflicts returns HTTP 200."""
        res = self.client.get(self.conflicts_url, {'date': '2026-10-25'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_conflicts_unauthenticated(self):
        """Unauthenticated request to conflicts returns HTTP 401."""
        self.client.logout()
        res = self.client.get(self.conflicts_url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- Propose Schedule Validation ---

    def test_propose_invalid_uuid_returns_400(self):
        """Non-UUID task_id in propose returns HTTP 400."""
        res = self.client.post(self.propose_url, {'task_id': 'abc-123-not-uuid'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('task_id', res.data)

    def test_propose_missing_task_id_returns_400(self):
        """Missing task_id in propose returns HTTP 400."""
        res = self.client.post(self.propose_url, {}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('task_id', res.data)

    def test_propose_valid_task_id(self):
        """Valid task_id returns HTTP 200."""
        res = self.client.post(self.propose_url, {'task_id': str(self.task_a.id)}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('status', res.data)

    def test_propose_cross_user_access_returns_404(self):
        """Attempting to propose a schedule for another user's task returns HTTP 404."""
        self.client.force_authenticate(user=self.user_b)
        res = self.client.post(self.propose_url, {'task_id': str(self.task_a.id)}, format='json')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_propose_unauthenticated(self):
        """Unauthenticated request to propose returns HTTP 401."""
        self.client.logout()
        res = self.client.post(self.propose_url, {'task_id': str(self.task_a.id)}, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- Tasks Date Filter Validation ---

    def test_tasks_malformed_date_filter_returns_400(self):
        """GET /api/tasks/?date=garbage returns HTTP 400 instead of 500."""
        res = self.client.get(self.tasks_url, {'date': 'garbage'})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('date', res.data)

    def test_tasks_valid_date_filter_returns_200(self):
        """GET /api/tasks/?date=2026-10-25 returns HTTP 200."""
        res = self.client.get(self.tasks_url, {'date': '2026-10-25'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
