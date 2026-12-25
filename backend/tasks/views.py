"""
Task API views.

All queries are scoped to the authenticated user via get_queryset().
This is the primary security boundary — a user can never see or modify
another user's tasks.
"""

from datetime import datetime, timedelta, date
from django.utils import timezone
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from .models import Task
from .serializers import TaskSerializer
from .reminder_engine import ReminderEngine
from .priority import get_user_day_bounds, get_user_local_now, score_task_instance
from goals.models import Goal


class TaskOrderingFilter(filters.OrderingFilter):
    """
    Ensures ordering by priority uses numeric importance (CRITICAL > HIGH > MEDIUM > LOW)
    rather than alphabetical order.
    """
    def filter_queryset(self, request, queryset, view):
        ordering = self.get_ordering(request, queryset, view)
        if ordering:
            new_ordering = []
            for field in ordering:
                if field == 'priority':
                    new_ordering.extend(['priority_weight', 'scheduled_start', '-created_at', 'id'])
                elif field == '-priority':
                    new_ordering.extend(['-priority_weight', 'scheduled_start', '-created_at', 'id'])
                else:
                    new_ordering.append(field)
            return queryset.order_by(*new_ordering)
        return queryset


class TaskViewSet(viewsets.ModelViewSet):
    """
    Full CRUD for tasks, plus complete/reopen actions.

    GET    /api/tasks/              — list tasks (filterable)
    POST   /api/tasks/              — create task
    GET    /api/tasks/{id}/         — task detail
    PUT    /api/tasks/{id}/         — full update
    PATCH  /api/tasks/{id}/         — partial update
    DELETE /api/tasks/{id}/         — delete task
    POST   /api/tasks/{id}/complete/ — mark completed
    POST   /api/tasks/{id}/reopen/   — reopen task
    GET    /api/tasks/reminders/due/ — check for due reminders
    """

    serializer_class = TaskSerializer
    lookup_field = 'id'
    filter_backends = [TaskOrderingFilter]
    ordering_fields = ['priority', 'deadline', 'scheduled_start', 'created_at']

    def get_queryset(self):
        """CRITICAL: Always scope to authenticated user."""
        qs = Task.objects.filter(user=self.request.user).annotate(
            priority_weight=models.Case(
                models.When(priority=Task.Priority.CRITICAL, then=models.Value(4)),
                models.When(priority=Task.Priority.HIGH, then=models.Value(3)),
                models.When(priority=Task.Priority.MEDIUM, then=models.Value(2)),
                models.When(priority=Task.Priority.LOW, then=models.Value(1)),
                default=models.Value(0),
                output_field=models.IntegerField(),
            )
        )

        # Optional filters via query params
        status_filter = self.request.query_params.get('status')
        if status_filter:
            valid_statuses = {choice[0] for choice in Task.Status.choices}
            if status_filter not in valid_statuses:
                raise ValidationError({'status': [f'Invalid status. Expected one of: {", ".join(sorted(valid_statuses))}.']})
            qs = qs.filter(status=status_filter)

        priority_filter = self.request.query_params.get('priority')
        if priority_filter:
            valid_priorities = {choice[0] for choice in Task.Priority.choices}
            if priority_filter not in valid_priorities:
                raise ValidationError({'priority': [f'Invalid priority. Expected one of: {", ".join(sorted(valid_priorities))}.']})
            qs = qs.filter(priority=priority_filter)

        unscheduled_filter = self.request.query_params.get('unscheduled')
        if unscheduled_filter and unscheduled_filter.lower() in ('true', '1', 'yes'):
            qs = qs.filter(scheduled_start__isnull=True)
            if not status_filter:
                qs = qs.filter(status__in=[Task.Status.TODO, Task.Status.IN_PROGRESS])
        elif unscheduled_filter and unscheduled_filter.lower() in ('false', '0', 'no'):
            qs = qs.filter(scheduled_start__isnull=False)

        date_filter = self.request.query_params.get('date')
        if date_filter:
            try:
                target_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            except ValueError:
                raise ValidationError({'date': ['Invalid date format. Expected YYYY-MM-DD.']})
            day_start, day_end = get_user_day_bounds(self.request.user, target_date)
            qs = qs.filter(scheduled_start__gte=day_start, scheduled_start__lt=day_end)

        return qs

    def list(self, request, *args, **kwargs):
        ordering_param = request.query_params.get('ordering', '')
        if ordering_param == 'smart':
            queryset = self.filter_queryset(self.get_queryset())
            now = get_user_local_now(request.user)
            tasks = list(queryset)
            far_future = datetime(9999, 12, 31, tzinfo=now.tzinfo)
            meta_map = {t.id: score_task_instance(t, user=request.user, now=now) for t in tasks}

            def smart_key(t):
                dur_mins = int(t.estimated_duration.total_seconds() // 60) if t.estimated_duration else 60
                dl = t.deadline if t.deadline else far_future
                return (-meta_map[t.id]['score'], dl, dur_mins, t.created_at)

            tasks.sort(key=smart_key)
            page = self.paginate_queryset(tasks)
            ctx = self.get_serializer_context()
            ctx['_priority_meta_cache'] = meta_map
            if page is not None:
                serializer = self.get_serializer(page, many=True, context=ctx)
                return self.get_paginated_response(serializer.data)
            serializer = self.get_serializer(tasks, many=True, context=ctx)
            return Response(serializer.data)

        return super().list(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def unschedule(self, request, id=None):
        """Remove a task from the timeline, returning it to the unscheduled queue."""
        task = self.get_object()
        task.scheduled_start = None
        task.scheduled_end = None
        task.save(update_fields=['scheduled_start', 'scheduled_end', 'updated_at'])
        return Response(self.get_serializer(task).data)

    @action(detail=True, methods=['post'])
    def complete(self, request, id=None):
        """Mark a task as completed."""
        task = self.get_object()
        if task.status == Task.Status.COMPLETED:
            return Response(
                {'detail': 'Task is already completed.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        task.status = Task.Status.COMPLETED
        task.completed_at = timezone.now()
        task.save(update_fields=['status', 'completed_at', 'updated_at'])
        return Response(TaskSerializer(task).data)

    @action(detail=True, methods=['post'])
    def reopen(self, request, id=None):
        """Reopen a completed or cancelled task."""
        task = self.get_object()
        if task.status not in (Task.Status.COMPLETED, Task.Status.CANCELLED):
            return Response(
                {'detail': 'Task is not completed or cancelled.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        task.status = Task.Status.TODO
        task.completed_at = None
        task.save(update_fields=['status', 'completed_at', 'updated_at'])
        return Response(TaskSerializer(task).data)

    @action(detail=False, methods=['get'], url_path='reminders/due')
    def reminders_due(self, request):
        """
        Check for tasks that are due for a reminder right now.

        The backend is authoritative — this endpoint determines
        reminder eligibility using the ReminderEngine. The frontend
        should NOT decide "19:30 has arrived, therefore reminder is due."

        Idempotent: repeated calls will not produce duplicate reminders
        for the same task occurrence.

        Returns:
            {"reminders": [ReminderEvent, ...]}
        """
        engine = ReminderEngine()
        reminders = engine.check_due_reminders(request.user)
        return Response({'reminders': reminders})

    @action(detail=False, methods=['get'], url_path='analytics/summary')
    def analytics_summary(self, request):
        """
        GET /api/tasks/analytics/summary/
        Server-side productivity metrics:
        - Today's completion rate and counts
        - Active daily completion streak & all-time record
        - Total focus hours
        - 90-day activity heatmap dataset
        - Priority breakdown & Goals summary
        """
        user = request.user
        local_now = get_user_local_now(user)
        today = local_now.date()
        user_tz = local_now.tzinfo
        day_start, day_end = get_user_day_bounds(user, today)

        # 1. Today's stats (timezone-aware ranges, safe on Postgres UTC)
        user_tasks = Task.objects.filter(user=user)
        today_scheduled_or_due = user_tasks.filter(
            Q(scheduled_start__gte=day_start, scheduled_start__lt=day_end) |
            Q(deadline__gte=day_start, deadline__lt=day_end)
        )
        completed_today_qs = user_tasks.filter(
            status=Task.Status.COMPLETED
        ).filter(
            Q(updated_at__gte=day_start, updated_at__lt=day_end) |
            Q(scheduled_start__gte=day_start, scheduled_start__lt=day_end) |
            Q(deadline__gte=day_start, deadline__lt=day_end)
        ).distinct()

        completed_today_count = completed_today_qs.count()
        scheduled_today_count = today_scheduled_or_due.count()
        total_today_denom = max(scheduled_today_count, completed_today_count)
        completion_rate = round((completed_today_count / total_today_denom) * 100) if total_today_denom > 0 else 0

        # 2. Focus Time (completed tasks duration + verified focus tracker hours if present)
        all_completed_qs = user_tasks.filter(status=Task.Status.COMPLETED)
        total_focus_seconds = sum(
            dur.total_seconds()
            for dur in all_completed_qs.filter(estimated_duration__isnull=False)
            .values_list('estimated_duration', flat=True)
        )
        total_focus_minutes = int(total_focus_seconds // 60)

        # 3. Streaks & 90-day counts (using user's timezone)
        completed_dates = set()
        date_counts = {}
        for ts in all_completed_qs.values_list('updated_at', flat=True):
            d = ts.astimezone(user_tz).date()
            completed_dates.add(d)
            date_counts[d] = date_counts.get(d, 0) + 1

        # Integrate verified productive focus tracker data without overwriting date_counts
        try:
            from tracker.models import HourlyAudit
            user_audits = HourlyAudit.objects.filter(user=user)
            tracker_focus_mins = user_audits.aggregate(
                total=models.Sum('productive_minutes')
            )['total'] or 0
            total_focus_minutes += tracker_focus_mins

            for hour_start, prod_mins in user_audits.filter(
                productive_minutes__gte=20
            ).values_list('hour_start', 'productive_minutes'):
                audit_d = hour_start.astimezone(user_tz).date()
                completed_dates.add(audit_d)
                points = max(1, round(prod_mins / 30))
                date_counts[audit_d] = date_counts.get(audit_d, 0) + points
        except Exception:
            pass

        focus_hours = round(total_focus_minutes / 60, 1)

        current_streak = 0
        if today in completed_dates:
            check_date = today
            while check_date in completed_dates:
                current_streak += 1
                check_date -= timedelta(days=1)
        elif (today - timedelta(days=1)) in completed_dates:
            check_date = today - timedelta(days=1)
            while check_date in completed_dates:
                current_streak += 1
                check_date -= timedelta(days=1)

        # Best streak
        best_streak = current_streak
        if completed_dates:
            sorted_dates = sorted(completed_dates)
            temp_streak = 1
            max_streak = 1
            for i in range(1, len(sorted_dates)):
                if sorted_dates[i] == sorted_dates[i - 1] + timedelta(days=1):
                    temp_streak += 1
                    max_streak = max(max_streak, temp_streak)
                else:
                    temp_streak = 1
            best_streak = max(best_streak, max_streak)

        # 4. 90-Day Activity Heatmap (preserves combined task + focus activity counts)
        heatmap_90d = []
        start_date = today - timedelta(days=89)
        for i in range(90):
            cur_d = start_date + timedelta(days=i)
            cnt = date_counts.get(cur_d, 0)
            if cnt == 0:
                intensity = 0
            elif cnt == 1:
                intensity = 1
            elif cnt <= 3:
                intensity = 2
            elif cnt <= 5:
                intensity = 3
            else:
                intensity = 4
            heatmap_90d.append({
                "date": cur_d.isoformat(),
                "count": cnt,
                "intensity": intensity,
            })

        # 5. Priority breakdown of active tasks (single SQL aggregation)
        active_qs = user_tasks.filter(status__in=[Task.Status.TODO, Task.Status.IN_PROGRESS])
        priority_breakdown = {
            Task.Priority.CRITICAL: 0,
            Task.Priority.HIGH: 0,
            Task.Priority.MEDIUM: 0,
            Task.Priority.LOW: 0,
        }
        for row in active_qs.values('priority').annotate(cnt=models.Count('id')):
            if row['priority'] in priority_breakdown:
                priority_breakdown[row['priority']] = row['cnt']

        # 6. Goals Summary (single SQL aggregation)
        user_goals = Goal.objects.filter(user=user)
        goal_counts = {
            row['status']: row['cnt']
            for row in user_goals.values('status').annotate(cnt=models.Count('id'))
        }
        goal_summary = {
            "total": sum(goal_counts.values()),
            "active": goal_counts.get(Goal.Status.ACTIVE, 0),
            "completed": goal_counts.get(Goal.Status.COMPLETED, 0),
            "paused": goal_counts.get(Goal.Status.PAUSED, 0),
        }

        return Response({
            "today_stats": {
                "completed_today": completed_today_count,
                "scheduled_today": scheduled_today_count,
                "completion_rate": completion_rate,
            },
            "streak_stats": {
                "current_streak_days": current_streak,
                "best_streak_days": best_streak,
            },
            "focus_stats": {
                "total_focus_minutes": total_focus_minutes,
                "focus_hours": focus_hours,
            },
            "active_tasks_count": sum(priority_breakdown.values()),
            "total_completed_tasks": all_completed_qs.count(),
            "priority_breakdown": priority_breakdown,
            "goal_summary": goal_summary,
            "heatmap_90d": heatmap_90d,
        }, status=status.HTTP_200_OK)
