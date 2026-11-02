from datetime import date, timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status

from goals.models import Goal
from tasks.models import Task

User = get_user_model()


class GoalAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username="goaluser", email="goal@example.com", password="Password123!")
        self.other_user = User.objects.create_user(username="otheruser", email="other@example.com", password="Password123!")
        self.client.force_authenticate(user=self.user)

    def test_unauthenticated_request_fails(self):
        """Unauthenticated requests must be rejected."""
        anon = APIClient()
        res = anon.get('/api/goals/')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_goal_crud_authenticated(self):
        """Verify full CRUD operations on goals."""
        # 1. Create
        create_res = self.client.post('/api/goals/', {
            'title': 'Learn TypeScript',
            'description': 'Master advanced types and generics',
            'target_date': (date.today() + timedelta(days=30)).isoformat(),
        }, format='json')
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        goal_id = create_res.data['id']
        self.assertEqual(create_res.data['title'], 'Learn TypeScript')
        self.assertEqual(create_res.data['status'], Goal.Status.ACTIVE)

        # 2. List
        list_res = self.client.get('/api/goals/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        goals = list_res.data.get('results', list_res.data)
        self.assertEqual(len(goals), 1)

        # 3. Retrieve
        detail_res = self.client.get(f'/api/goals/{goal_id}/')
        self.assertEqual(detail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_res.data['title'], 'Learn TypeScript')

        # 4. Update
        update_res = self.client.patch(f'/api/goals/{goal_id}/', {
            'title': 'Master TypeScript & Node',
        }, format='json')
        self.assertEqual(update_res.status_code, status.HTTP_200_OK)
        self.assertEqual(update_res.data['title'], 'Master TypeScript & Node')

        # 5. Complete
        complete_res = self.client.post(f'/api/goals/{goal_id}/complete/')
        self.assertEqual(complete_res.status_code, status.HTTP_200_OK)
        self.assertEqual(complete_res.data['status'], Goal.Status.COMPLETED)

        # 6. Delete
        del_res = self.client.delete(f'/api/goals/{goal_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Goal.objects.filter(id=goal_id).exists())

    def test_goal_user_isolation(self):
        """User B cannot see, modify, or delete User A's goals."""
        user_goal = Goal.objects.create(user=self.user, title="User A Goal")
        other_goal = Goal.objects.create(user=self.other_user, title="User B Goal")

        # User A only sees their goal
        res = self.client.get('/api/goals/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        goals = res.data.get('results', res.data)
        self.assertEqual(len(goals), 1)
        self.assertEqual(goals[0]['id'], str(user_goal.id))

        # User A cannot retrieve User B's goal
        res_detail = self.client.get(f'/api/goals/{other_goal.id}/')
        self.assertEqual(res_detail.status_code, status.HTTP_404_NOT_FOUND)

        # User A cannot patch User B's goal
        res_patch = self.client.patch(f'/api/goals/{other_goal.id}/', {'title': 'Hacked'})
        self.assertEqual(res_patch.status_code, status.HTTP_404_NOT_FOUND)

        # User A cannot delete User B's goal
        res_del = self.client.delete(f'/api/goals/{other_goal.id}/')
        self.assertEqual(res_del.status_code, status.HTTP_404_NOT_FOUND)

    def test_goal_progress_percent_calculation(self):
        """Goal progress percentage dynamically reflects task completion."""
        goal = Goal.objects.create(user=self.user, title="Cert Exam")

        # 0 tasks -> 0%
        res = self.client.get(f'/api/goals/{goal.id}/')
        self.assertEqual(res.data['task_count'], 0)
        self.assertEqual(res.data['progress_percent'], 0)

        # Add 1 TODO task and 1 COMPLETED task -> 50%
        Task.objects.create(user=self.user, goal=goal, title="Module 1", status=Task.Status.COMPLETED)
        Task.objects.create(user=self.user, goal=goal, title="Module 2", status=Task.Status.TODO)

        res = self.client.get(f'/api/goals/{goal.id}/')
        self.assertEqual(res.data['task_count'], 2)
        self.assertEqual(res.data['completed_task_count'], 1)
        self.assertEqual(res.data['progress_percent'], 50)

        # Complete second task -> 100%
        t2 = Task.objects.get(title="Module 2")
        t2.status = Task.Status.COMPLETED
        t2.save()

        res = self.client.get(f'/api/goals/{goal.id}/')
        self.assertEqual(res.data['completed_task_count'], 2)
        self.assertEqual(res.data['progress_percent'], 100)

    def test_link_and_unlink_task(self):
        """Test linking and unlinking tasks to goals with cross-tenant check."""
        goal = Goal.objects.create(user=self.user, title="Fitness Goal")
        task = Task.objects.create(user=self.user, title="Morning Run")
        other_task = Task.objects.create(user=self.other_user, title="Other's Run")

        # Link user's task
        link_res = self.client.post(f'/api/goals/{goal.id}/link_task/', {'task_id': str(task.id)}, format='json')
        self.assertEqual(link_res.status_code, status.HTTP_200_OK)
        task.refresh_from_db()
        self.assertEqual(task.goal, goal)
        self.assertEqual(link_res.data['task_count'], 1)

        # Unlink user's task
        unlink_res = self.client.post(f'/api/goals/{goal.id}/unlink_task/', {'task_id': str(task.id)}, format='json')
        self.assertEqual(unlink_res.status_code, status.HTTP_200_OK)
        task.refresh_from_db()
        self.assertIsNone(task.goal)
        self.assertEqual(unlink_res.data['task_count'], 0)

        # Linking other user's task must fail with 404 (IDOR prevented)
        bad_link_res = self.client.post(f'/api/goals/{goal.id}/link_task/', {'task_id': str(other_task.id)}, format='json')
        self.assertEqual(bad_link_res.status_code, status.HTTP_404_NOT_FOUND)

    def test_analytics_summary_endpoint(self):
        """Test server-side productivity analytics aggregation."""
        now = timezone.now()
        # Create a task completed today
        Task.objects.create(
            user=self.user,
            title="Completed Focus Task",
            status=Task.Status.COMPLETED,
            estimated_duration=timedelta(minutes=45),
            scheduled_start=now,
            scheduled_end=now + timedelta(minutes=45),
        )
        # Create an active task
        Task.objects.create(
            user=self.user,
            title="Pending Task",
            status=Task.Status.TODO,
            priority=Task.Priority.HIGH,
        )
        # Create a goal
        Goal.objects.create(user=self.user, title="Q4 Milestone", status=Goal.Status.ACTIVE)

        res = self.client.get('/api/tasks/analytics/summary/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        data = res.data
        self.assertIn('today_stats', data)
        self.assertIn('streak_stats', data)
        self.assertIn('focus_stats', data)
        self.assertIn('heatmap_90d', data)
        self.assertIn('goal_summary', data)

        self.assertGreaterEqual(data['today_stats']['completed_today'], 1)
        self.assertGreaterEqual(data['streak_stats']['current_streak_days'], 1)
        self.assertEqual(data['focus_stats']['total_focus_minutes'], 45)
        self.assertEqual(len(data['heatmap_90d']), 90)
        self.assertEqual(data['goal_summary']['active'], 1)
