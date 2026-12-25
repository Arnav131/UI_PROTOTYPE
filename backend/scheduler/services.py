import logging
from datetime import datetime, timedelta, date, time
from django.utils import timezone

from tasks.models import Task
from tasks.priority import get_user_local_now, get_user_timezone, score_task_instance
from users.models import UserPreferences
from .engine import (
    ScheduleBlock, TimeSlot, TaskRequest, ConflictReport,
    ScheduleProposal, SlotFinder, ConflictDetector, ProposalBuilder, DayPlanner
)

logger = logging.getLogger('scheduler')


class SchedulerService:
    """
    Service layer bridging Django ORM with the pure SchedulingEngine.

    Responsibilities:
    - Enforce user isolation (always filter by user)
    - Map Django ORM models (Task, UserPreferences) to pure dataclasses
    - Invoke engine logic
    - Handle timezone bounds
    """

    @staticmethod
    def get_user_local_now(user) -> datetime:
        """Return current timestamp in the user's configured timezone."""
        return get_user_local_now(user)

    @staticmethod
    def get_working_hours(user, target_date: date) -> tuple[datetime, datetime]:
        """Get the user's working hours as timezone-aware datetimes for a specific date."""
        prefs, _ = UserPreferences.objects.get_or_create(user=user)
        user_tz = get_user_timezone(user)

        start_time = prefs.preferred_work_start
        end_time = prefs.preferred_work_end

        dt_start = datetime.combine(target_date, start_time)
        dt_end = datetime.combine(target_date, end_time)

        work_start = timezone.make_aware(dt_start, user_tz)
        work_end = timezone.make_aware(dt_end, user_tz)

        return work_start, work_end

    @staticmethod
    def _fetch_schedule_blocks(user, start_bound: datetime, end_bound: datetime) -> list[ScheduleBlock]:
        """Fetch tasks within bounds and map to ScheduleBlocks."""
        # Find tasks that overlap the bounds
        tasks = Task.objects.filter(
            user=user,
            status__in=[Task.Status.TODO, Task.Status.IN_PROGRESS],
            scheduled_start__isnull=False,
            scheduled_start__lt=end_bound
        ).exclude(
            scheduled_end__lte=start_bound
        )

        blocks = []
        for t in tasks:
            if not t.scheduled_end:
                # Fallback if scheduled_end is missing (though serializers enforce it)
                end = t.scheduled_start + (t.estimated_duration or timedelta(minutes=60))
            else:
                end = t.scheduled_end
                
            blocks.append(ScheduleBlock(
                task_id=str(t.id),
                title=t.title,
                start=t.scheduled_start,
                end=end,
                priority=t.priority,
                is_locked=t.is_locked,
                is_flexible=t.is_flexible,
            ))
        return blocks

    @staticmethod
    def get_free_slots(user, target_date: date) -> list[TimeSlot]:
        """Find free time slots for a given date."""
        work_start, work_end = SchedulerService.get_working_hours(user, target_date)
        
        # Expand bounds slightly to catch overlapping tasks
        start_bound = work_start - timedelta(hours=12)
        end_bound = work_end + timedelta(hours=12)
        
        blocks = SchedulerService._fetch_schedule_blocks(user, start_bound, end_bound)
        
        slots = SlotFinder.find_free_slots(blocks, work_start, work_end)
        return slots

    @staticmethod
    def check_conflicts_for_date(user, target_date: date) -> ConflictReport:
        """Detect any schedule conflicts on a specific date."""
        work_start, work_end = SchedulerService.get_working_hours(user, target_date)
        
        # Use full 24-hour day for conflict check
        day_start = work_start.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        
        blocks = SchedulerService._fetch_schedule_blocks(user, day_start, day_end)
        
        return ConflictDetector.detect_conflicts(blocks)

    @staticmethod
    def propose_schedule_for_task(user, task: Task) -> ScheduleProposal:
        """
        Generate a scheduling proposal for an existing un-scheduled task.
        """
        now = timezone.now()
        local_now = timezone.localtime(now)
        target_date = local_now.date()
        
        if task.deadline and timezone.localtime(task.deadline).date() >= target_date:
            target_date = timezone.localtime(task.deadline).date()
            
        work_start, work_end = SchedulerService.get_working_hours(user, target_date)
        
        # If it's today and time has passed, clamp work_start to NOW
        if target_date == local_now.date() and now > work_start:
            # Round up to next 15 mins for neatness
            mins = 15 * ((local_now.minute // 15) + 1)
            delta = timedelta(minutes=mins - local_now.minute, seconds=-local_now.second, microseconds=-local_now.microsecond)
            work_start = min(now + delta, work_end)

        # Get existing blocks
        start_bound = work_start - timedelta(hours=12)
        end_bound = work_end + timedelta(hours=12)
        blocks = SchedulerService._fetch_schedule_blocks(user, start_bound, end_bound)
        
        # Don't include the task itself in existing blocks if it already has a time
        blocks = [b for b in blocks if b.task_id != str(task.id)]

        prefs, _ = UserPreferences.objects.get_or_create(user=user)
        duration = task.estimated_duration or timedelta(minutes=prefs.default_task_duration)

        request = TaskRequest(
            task_id=str(task.id),
            title=task.title,
            duration=duration,
            priority=task.priority,
            deadline=task.deadline,
            preferred_time=task.preferred_time,
            is_flexible=task.is_flexible,
        )

        return ProposalBuilder.create_proposal(request, blocks, work_start, work_end)

    @staticmethod
    def propose_schedule_for_new_task(user, task_data: dict) -> ScheduleProposal:
        """
        Generate a scheduling proposal for a hypothetical new task.
        Useful for "previewing" a schedule before creating the task.
        """
        now = timezone.now()
        local_now = timezone.localtime(now)
        deadline = task_data.get('deadline')
        
        target_date = local_now.date()
        if deadline:
            target_date = timezone.localtime(deadline).date()
            
        work_start, work_end = SchedulerService.get_working_hours(user, target_date)
        
        if target_date == local_now.date() and now > work_start:
            mins = 15 * ((local_now.minute // 15) + 1)
            delta = timedelta(minutes=mins - local_now.minute, seconds=-local_now.second, microseconds=-local_now.microsecond)
            work_start = min(now + delta, work_end)

        start_bound = work_start - timedelta(hours=12)
        end_bound = work_end + timedelta(hours=12)
        blocks = SchedulerService._fetch_schedule_blocks(user, start_bound, end_bound)
        
        prefs, _ = UserPreferences.objects.get_or_create(user=user)
        duration = task_data.get('estimated_duration')
        if not duration:
            duration = timedelta(minutes=prefs.default_task_duration)
            
        request = TaskRequest(
            task_id='preview_task',
            title=task_data.get('title', 'New Task'),
            duration=duration,
            priority=task_data.get('priority', 'MEDIUM'),
            deadline=deadline,
            preferred_time=task_data.get('preferred_time'),
            is_flexible=task_data.get('is_flexible', True),
        )

        return ProposalBuilder.create_proposal(request, blocks, work_start, work_end)

    @staticmethod
    def apply_proposal(user, task_id, proposed_start, proposed_end, reschedules=None) -> dict:
        """
        Atomically commit proposed start and end times for the primary task,
        along with any displaced flexible tasks.
        """
        from django.db import transaction
        from django.shortcuts import get_object_or_404
        from rest_framework.exceptions import ValidationError

        if proposed_end <= proposed_start:
            raise ValidationError({'proposed_end': 'End time must be after start time.'})

        with transaction.atomic():
            primary_task = get_object_or_404(
                Task.objects.select_for_update(),
                id=task_id,
                user=user,
            )
            if primary_task.status in (Task.Status.COMPLETED, Task.Status.CANCELLED):
                raise ValidationError({'task_id': 'Cannot schedule a completed or cancelled task.'})

            primary_task.scheduled_start = proposed_start
            primary_task.scheduled_end = proposed_end
            primary_task.save(update_fields=['scheduled_start', 'scheduled_end', 'updated_at'])

            rescheduled_count = 0
            if reschedules:
                for item in reschedules:
                    resched_task_id = item.get('task_id')
                    r_start = item.get('proposed_start')
                    r_end = item.get('proposed_end')
                    if resched_task_id and r_start and r_end:
                        if r_end <= r_start:
                            raise ValidationError({'reschedules': 'Rescheduled end time must be after start time.'})
                        t = get_object_or_404(
                            Task.objects.select_for_update(),
                            id=resched_task_id,
                            user=user,
                        )
                        if t.is_locked:
                            raise ValidationError({'reschedules': f'Cannot move locked task "{t.title}".'})
                        t.scheduled_start = r_start
                        t.scheduled_end = r_end
                        t.save(update_fields=['scheduled_start', 'scheduled_end', 'updated_at'])
                        rescheduled_count += 1

            return {
                'status': 'APPLIED',
                'primary_task_id': str(primary_task.id),
                'scheduled_start': primary_task.scheduled_start,
                'scheduled_end': primary_task.scheduled_end,
                'rescheduled_count': rescheduled_count,
            }

    @staticmethod
    def plan_day(
        user,
        target_date: date | None = None,
        buffer_minutes: int | None = None,
        task_ids: list | None = None,
        max_tasks: int | None = None,
        apply: bool = False,
    ) -> dict:
        """
        Deterministically pack prioritized unscheduled tasks into target_date's
        open slots with buffer gaps. Uses dry-run preview by default (apply=False)
        and atomic DB commit when apply=True.
        """
        from django.db import transaction

        prefs, _ = UserPreferences.objects.get_or_create(user=user)
        local_now = get_user_local_now(user)
        plan_date = target_date or local_now.date()
        effective_buffer = prefs.buffer_minutes if buffer_minutes is None else max(0, min(60, int(buffer_minutes)))

        work_start, work_end = SchedulerService.get_working_hours(user, plan_date)
        if plan_date == local_now.date() and local_now > work_start:
            mins = 15 * ((local_now.minute // 15) + 1)
            delta = timedelta(
                minutes=mins - local_now.minute,
                seconds=-local_now.second,
                microseconds=-local_now.microsecond,
            )
            work_start = min(local_now + delta, work_end)

        start_bound = work_start - timedelta(hours=12)
        end_bound = work_end + timedelta(hours=12)

        def _run_plan():
            existing_blocks = SchedulerService._fetch_schedule_blocks(user, start_bound, end_bound)
            qs = Task.objects.filter(
                user=user,
                status__in=[Task.Status.TODO, Task.Status.IN_PROGRESS],
                scheduled_start__isnull=True,
            )
            if task_ids:
                qs = qs.filter(id__in=task_ids)
            if apply:
                qs = qs.select_for_update()

            tasks = list(qs)
            scored = []
            far_future = datetime(9999, 12, 31, tzinfo=local_now.tzinfo)
            for t in tasks:
                meta = score_task_instance(t, user=user, now=local_now)
                dur = t.estimated_duration or timedelta(minutes=prefs.default_task_duration)
                dl = t.deadline if t.deadline else far_future
                scored.append((t, meta['score'], meta['primary_reason'], dur, dl))

            scored.sort(key=lambda item: (-item[1], item[4], int(item[3].total_seconds()), item[0].created_at))

            candidates = [
                (
                    TaskRequest(
                        task_id=str(t.id),
                        title=t.title,
                        duration=dur,
                        priority=t.priority,
                        deadline=t.deadline,
                        preferred_time=t.preferred_time,
                        is_flexible=t.is_flexible,
                    ),
                    score,
                    reason,
                )
                for (t, score, reason, dur, _dl) in scored
            ]

            plan_result = DayPlanner.plan_day(
                candidates=candidates,
                existing_blocks=existing_blocks,
                work_start=work_start,
                work_end=work_end,
                buffer_minutes=effective_buffer,
                max_tasks=max_tasks,
            )

            if apply and plan_result.planned:
                task_map = {str(t.id): t for t in tasks}
                for item in plan_result.planned:
                    t = task_map[item.task_id]
                    t.scheduled_start = item.start
                    t.scheduled_end = item.end
                    t.save(update_fields=['scheduled_start', 'scheduled_end', 'updated_at'])

            data = plan_result.to_dict()
            data['date'] = plan_date.isoformat()
            data['applied'] = apply
            return data

        if apply:
            with transaction.atomic():
                return _run_plan()
        return _run_plan()

    @staticmethod
    def book_slot(user, task_id, start: datetime, end: datetime | None = None) -> dict:
        """Directly place a task into a chosen time slot without proposal ceremony."""
        from django.db import transaction
        from django.shortcuts import get_object_or_404
        from rest_framework.exceptions import ValidationError

        prefs, _ = UserPreferences.objects.get_or_create(user=user)
        with transaction.atomic():
            task = get_object_or_404(Task.objects.select_for_update(), id=task_id, user=user)
            if task.status in (Task.Status.COMPLETED, Task.Status.CANCELLED):
                raise ValidationError({'task_id': 'Cannot schedule a completed or cancelled task.'})

            duration = task.estimated_duration or timedelta(minutes=prefs.default_task_duration)
            resolved_end = end if end is not None else start + duration
            if resolved_end <= start:
                raise ValidationError({'end': 'End time must be after start time.'})

            # Prevent overlapping with locked tasks
            locked_conflict = Task.objects.filter(
                user=user,
                is_locked=True,
                status__in=[Task.Status.TODO, Task.Status.IN_PROGRESS],
                scheduled_start__lt=resolved_end,
                scheduled_end__gt=start,
            ).exclude(id=task.id).first()
            if locked_conflict:
                raise ValidationError({
                    'start': f'Overlaps with locked task "{locked_conflict.title}".'
                })

            task.scheduled_start = start
            task.scheduled_end = resolved_end
            task.save(update_fields=['scheduled_start', 'scheduled_end', 'updated_at'])
            return {
                'status': 'BOOKED',
                'task_id': str(task.id),
                'title': task.title,
                'scheduled_start': task.scheduled_start,
                'scheduled_end': task.scheduled_end,
            }
