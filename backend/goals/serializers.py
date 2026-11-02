from rest_framework import serializers
from django.utils import timezone
from .models import Goal
from tasks.models import Task


class GoalTaskSummarySerializer(serializers.ModelSerializer):
    """Compact serializer for tasks associated with a goal."""
    duration_minutes = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            'id',
            'title',
            'status',
            'priority',
            'deadline',
            'scheduled_start',
            'scheduled_end',
            'duration_minutes',
        ]
        read_only_fields = fields

    def get_duration_minutes(self, obj) -> int | None:
        if obj.estimated_duration:
            return int(obj.estimated_duration.total_seconds() // 60)
        return None


class GoalSerializer(serializers.ModelSerializer):
    """Full serializer for Goal CRUD and nested task progress."""
    task_count = serializers.IntegerField(read_only=True)
    completed_task_count = serializers.IntegerField(read_only=True)
    progress_percent = serializers.IntegerField(read_only=True)
    tasks = GoalTaskSummarySerializer(many=True, read_only=True)

    class Meta:
        model = Goal
        fields = [
            'id',
            'title',
            'description',
            'status',
            'target_date',
            'created_at',
            'updated_at',
            'task_count',
            'completed_task_count',
            'progress_percent',
            'tasks',
        ]
        read_only_fields = [
            'id',
            'created_at',
            'updated_at',
            'task_count',
            'completed_task_count',
            'progress_percent',
            'tasks',
        ]

    def to_internal_value(self, data):
        if hasattr(data, 'copy'):
            data = data.copy()
            if 'target_date' in data and data['target_date'] == '':
                data['target_date'] = None
        elif isinstance(data, dict):
            data = dict(data)
            if 'target_date' in data and data['target_date'] == '':
                data['target_date'] = None
        return super().to_internal_value(data)

    def validate_title(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError("Goal title cannot be blank.")
        return value.strip()
