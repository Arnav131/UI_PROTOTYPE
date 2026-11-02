from django.contrib import admin
from .models import Goal


@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'status', 'target_date', 'task_count', 'progress_percent', 'created_at')
    list_filter = ('status', 'created_at', 'target_date')
    search_fields = ('title', 'description', 'user__username', 'user__email')
