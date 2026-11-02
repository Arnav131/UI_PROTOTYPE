from django.contrib import admin
from .models import ConversationSession, ChatMessage


class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    readonly_fields = ('sender', 'text', 'tool_calls', 'tool_results', 'proposals', 'created_at')


@admin.register(ConversationSession)
class ConversationSessionAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'created_at', 'updated_at')
    search_fields = ('title', 'user__username', 'user__email')
    list_filter = ('created_at',)
    inlines = [ChatMessageInline]


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'session', 'text_preview', 'created_at')
    list_filter = ('sender', 'created_at')
    search_fields = ('text', 'session__title')

    def text_preview(self, obj):
        return obj.text[:50]
