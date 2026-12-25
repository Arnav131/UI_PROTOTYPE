from rest_framework import serializers
from tasks.serializers import TaskCompactSerializer

class DateFilterQuerySerializer(serializers.Serializer):
    date = serializers.DateField(required=False)

class ProposeScheduleRequestSerializer(serializers.Serializer):
    task_id = serializers.UUIDField(required=True)

class SlotSerializer(serializers.Serializer):
    start = serializers.DateTimeField()
    end = serializers.DateTimeField()
    duration_minutes = serializers.IntegerField()

class RescheduleItemSerializer(serializers.Serializer):
    task_id = serializers.UUIDField()
    title = serializers.CharField()
    current_start = serializers.DateTimeField()
    current_end = serializers.DateTimeField()
    proposed_start = serializers.DateTimeField()
    proposed_end = serializers.DateTimeField()

class ScheduleProposalSerializer(serializers.Serializer):
    status = serializers.CharField()
    task_id = serializers.CharField()
    proposed_start = serializers.DateTimeField(allow_null=True)
    proposed_end = serializers.DateTimeField(allow_null=True)
    reason = serializers.CharField()
    reschedules = RescheduleItemSerializer(many=True)

class ConflictItemSerializer(serializers.Serializer):
    task_a_id = serializers.UUIDField()
    task_a_title = serializers.CharField()
    task_b_id = serializers.UUIDField()
    task_b_title = serializers.CharField()
    overlap_start = serializers.DateTimeField()
    overlap_end = serializers.DateTimeField()
    overlap_minutes = serializers.IntegerField()

class ConflictReportSerializer(serializers.Serializer):
    has_conflict = serializers.BooleanField()
    conflicts = ConflictItemSerializer(many=True)

class RescheduleApplyItemSerializer(serializers.Serializer):
    task_id = serializers.UUIDField(required=True)
    proposed_start = serializers.DateTimeField(required=True)
    proposed_end = serializers.DateTimeField(required=True)

class ApplyScheduleProposalRequestSerializer(serializers.Serializer):
    task_id = serializers.UUIDField(required=True)
    proposed_start = serializers.DateTimeField(required=True)
    proposed_end = serializers.DateTimeField(required=True)
    reschedules = RescheduleApplyItemSerializer(many=True, required=False, default=list)


class PlanDayRequestSerializer(serializers.Serializer):
    date = serializers.DateField(required=False)
    buffer_minutes = serializers.IntegerField(required=False, min_value=0, max_value=60)
    task_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        max_length=100,
    )
    max_tasks = serializers.IntegerField(required=False, min_value=1, max_value=30)
    apply = serializers.BooleanField(required=False, default=False)


class BookSlotRequestSerializer(serializers.Serializer):
    task_id = serializers.UUIDField(required=True)
    start = serializers.DateTimeField(required=True)
    end = serializers.DateTimeField(required=False, allow_null=True)


class AISuggestRescheduleSerializer(serializers.Serializer):
    task_id = serializers.UUIDField(required=True)
    date = serializers.DateField(required=False)

