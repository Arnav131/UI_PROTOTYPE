from django.contrib import admin
from .models import UserPreferences, UserFeedback


@admin.register(UserPreferences)
class UserPreferencesAdmin(admin.ModelAdmin):
    list_display = ('user', 'timezone', 'preferred_work_start', 'preferred_work_end', 'buffer_minutes')


@admin.register(UserFeedback)
class UserFeedbackAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'category', 'page', 'message')
    list_filter = ('category', 'created_at')
    search_fields = ('user__username', 'message', 'page')
    readonly_fields = ('created_at',)
