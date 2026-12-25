import logging
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Goal
from .serializers import GoalSerializer, GoalTaskSummarySerializer
from tasks.models import Task

logger = logging.getLogger(__name__)


class GoalViewSet(viewsets.ModelViewSet):
    """
    CRUD viewset for User Goals with nested task management.
    GET    /api/goals/              - list goals (filterable by status)
    POST   /api/goals/              - create a goal
    GET    /api/goals/{id}/         - retrieve a goal with tasks
    PUT    /api/goals/{id}/         - update a goal
    PATCH  /api/goals/{id}/         - partial update a goal
    DELETE /api/goals/{id}/         - delete a goal
    POST   /api/goals/{id}/link_task/   - link an existing task to this goal
    POST   /api/goals/{id}/unlink_task/ - unlink a task from this goal
    POST   /api/goals/{id}/complete/    - mark goal as completed
    """
    permission_classes = [IsAuthenticated]
    serializer_class = GoalSerializer
    lookup_field = 'id'

    def get_queryset(self):
        """CRITICAL: Enforce strict user isolation and eliminate N+1 goal counts."""
        qs = (
            Goal.objects.filter(user=self.request.user)
            .prefetch_related('tasks')
            .annotate(
                annotated_task_count=Count('tasks', distinct=True),
                annotated_completed_count=Count(
                    'tasks',
                    filter=Q(tasks__status=Task.Status.COMPLETED),
                    distinct=True,
                ),
            )
            .order_by('-created_at')
        )
        status_param = self.request.query_params.get('status')
        if status_param and status_param.upper() in [Goal.Status.ACTIVE, Goal.Status.COMPLETED, Goal.Status.PAUSED]:
            qs = qs.filter(status=status_param.upper())
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['get'])
    def tasks(self, request, id=None):
        """List tasks belonging to this goal."""
        goal = self.get_object()
        tasks_qs = goal.tasks.all().order_by('scheduled_start', 'priority')
        serializer = GoalTaskSummarySerializer(tasks_qs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def link_task(self, request, id=None):
        """Link an existing task owned by the user to this goal."""
        goal = self.get_object()
        task_id = request.data.get('task_id')
        if not task_id:
            return Response({'error': 'task_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            task = Task.objects.get(id=task_id, user=request.user)
        except Task.DoesNotExist:
            return Response({'error': 'Task not found or does not belong to you.'}, status=status.HTTP_404_NOT_FOUND)

        task.goal = goal
        task.save(update_fields=['goal', 'updated_at'])

        # Re-fetch via get_object() so annotated counts reflect the update
        goal = self.get_object()
        return Response(GoalSerializer(goal).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def unlink_task(self, request, id=None):
        """Unlink a task from this goal."""
        goal = self.get_object()
        task_id = request.data.get('task_id')
        if not task_id:
            return Response({'error': 'task_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            task = Task.objects.get(id=task_id, user=request.user)
        except Task.DoesNotExist:
            return Response({'error': 'Task not found or does not belong to you.'}, status=status.HTTP_404_NOT_FOUND)

        if task.goal_id == goal.id:
            task.goal = None
            task.save(update_fields=['goal', 'updated_at'])

        goal = self.get_object()
        return Response(GoalSerializer(goal).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def complete(self, request, id=None):
        """Mark goal status as COMPLETED."""
        goal = self.get_object()
        goal.status = Goal.Status.COMPLETED
        goal.save(update_fields=['status', 'updated_at'])
        return Response(GoalSerializer(goal).data, status=status.HTTP_200_OK)
