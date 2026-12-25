from rest_framework import viewsets, status, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone
from dataclasses import asdict

from tasks.models import Task
from .services import SchedulerService
from .ai_rescheduler import suggest_reschedule_options
from users.throttles import AIChatRateThrottle
from .serializers import (
    SlotSerializer, ConflictReportSerializer, ScheduleProposalSerializer,
    DateFilterQuerySerializer, ProposeScheduleRequestSerializer,
    ApplyScheduleProposalRequestSerializer, PlanDayRequestSerializer,
    BookSlotRequestSerializer, AISuggestRescheduleSerializer,
)


class FreeSlotsView(views.APIView):
    """GET /api/schedule/free-slots/?date=YYYY-MM-DD"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        query_serializer = DateFilterQuerySerializer(data=request.query_params)
        if not query_serializer.is_valid():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        target_date = query_serializer.validated_data.get('date') or SchedulerService.get_user_local_now(request.user).date()
        slots = SchedulerService.get_free_slots(request.user, target_date)
        
        # Convert TimeSlot dataclasses to dicts for serializer
        slot_dicts = [
            {'start': s.start, 'end': s.end, 'duration_minutes': s.duration_minutes}
            for s in slots
        ]
        
        serializer = SlotSerializer(slot_dicts, many=True)
        return Response(serializer.data)


class ConflictsView(views.APIView):
    """GET /api/schedule/conflicts/?date=YYYY-MM-DD"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        query_serializer = DateFilterQuerySerializer(data=request.query_params)
        if not query_serializer.is_valid():
            return Response(query_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        target_date = query_serializer.validated_data.get('date') or SchedulerService.get_user_local_now(request.user).date()
        report = SchedulerService.check_conflicts_for_date(request.user, target_date)
        
        report_dict = {
            'has_conflict': report.has_conflict,
            'conflicts': [
                {
                    'task_a_id': c.task_a_id,
                    'task_a_title': c.task_a_title,
                    'task_b_id': c.task_b_id,
                    'task_b_title': c.task_b_title,
                    'overlap_start': c.overlap_start,
                    'overlap_end': c.overlap_end,
                    'overlap_minutes': c.overlap_minutes,
                }
                for c in report.conflicts
            ]
        }
        
        serializer = ConflictReportSerializer(report_dict)
        return Response(serializer.data)


class ProposeScheduleView(views.APIView):
    """POST /api/schedule/propose/ - Generate proposal for an existing task"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        req_serializer = ProposeScheduleRequestSerializer(data=request.data)
        if not req_serializer.is_valid():
            return Response(req_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        task_id = req_serializer.validated_data['task_id']
        task = get_object_or_404(Task, id=task_id, user=request.user)
        
        proposal = SchedulerService.propose_schedule_for_task(request.user, task)
        
        serializer = ScheduleProposalSerializer(asdict(proposal))
        return Response(serializer.data)


class ApplyScheduleProposalView(views.APIView):
    """POST /api/schedule/apply/ - Atomically commit schedule proposal times"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        req_serializer = ApplyScheduleProposalRequestSerializer(data=request.data)
        if not req_serializer.is_valid():
            return Response(req_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = req_serializer.validated_data
        result = SchedulerService.apply_proposal(
            user=request.user,
            task_id=data['task_id'],
            proposed_start=data['proposed_start'],
            proposed_end=data['proposed_end'],
            reschedules=data.get('reschedules', []),
        )
        return Response(result, status=status.HTTP_200_OK)


class PlanDayView(views.APIView):
    """POST /api/schedule/plan-day/ - Preview or atomically apply a priority-packed day plan."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        req_serializer = PlanDayRequestSerializer(data=request.data)
        req_serializer.is_valid(raise_exception=True)
        data = req_serializer.validated_data
        result = SchedulerService.plan_day(
            user=request.user,
            target_date=data.get('date'),
            buffer_minutes=data.get('buffer_minutes'),
            task_ids=data.get('task_ids'),
            max_tasks=data.get('max_tasks'),
            apply=data.get('apply', False),
        )
        return Response(result, status=status.HTTP_200_OK)


class BookSlotView(views.APIView):
    """POST /api/schedule/book-slot/ - Directly place a task into a chosen time slot."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        req_serializer = BookSlotRequestSerializer(data=request.data)
        req_serializer.is_valid(raise_exception=True)
        data = req_serializer.validated_data
        result = SchedulerService.book_slot(
            user=request.user,
            task_id=data['task_id'],
            start=data['start'],
            end=data.get('end'),
        )
        return Response(result, status=status.HTTP_200_OK)


class AISuggestRescheduleView(views.APIView):
    """POST /api/schedule/ai-suggest/ - AI-assisted slot & priority-swap suggestions (read-only)."""
    permission_classes = [IsAuthenticated]
    throttle_classes = [AIChatRateThrottle]

    def post(self, request):
        req_serializer = AISuggestRescheduleSerializer(data=request.data)
        req_serializer.is_valid(raise_exception=True)
        data = req_serializer.validated_data
        task = get_object_or_404(Task, id=data['task_id'], user=request.user)
        if task.status in (Task.Status.COMPLETED, Task.Status.CANCELLED):
            return Response(
                {'detail': 'Cannot reschedule a completed or cancelled task.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = suggest_reschedule_options(
            user=request.user,
            task=task,
            target_date=data.get('date'),
        )
        return Response(result, status=status.HTTP_200_OK)
