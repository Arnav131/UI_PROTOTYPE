from rest_framework import serializers
from .models import ConversationSession, ChatMessage


class ChatMessageSerializer(serializers.ModelSerializer):
    """Serializer for individual chat messages in a thread."""
    session_id = serializers.UUIDField(source='session.id', read_only=True)

    class Meta:
        model = ChatMessage
        fields = [
            'id',
            'session_id',
            'sender',
            'text',
            'tool_calls',
            'tool_results',
            'proposals',
            'created_at',
        ]
        read_only_fields = ['id', 'session_id', 'created_at']


class ConversationSessionSerializer(serializers.ModelSerializer):
    """Serializer for a conversation thread with summary statistics."""
    message_count = serializers.IntegerField(source='messages.count', read_only=True)
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = ConversationSession
        fields = [
            'id',
            'title',
            'created_at',
            'updated_at',
            'message_count',
            'last_message',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'message_count', 'last_message']

    def get_last_message(self, obj) -> dict | None:
        latest = obj.messages.last()
        if not latest:
            return None
        return {
            'sender': latest.sender,
            'text': latest.text[:80] if latest.text else '',
            'created_at': latest.created_at.isoformat(),
        }


class ConversationDetailSerializer(serializers.ModelSerializer):
    """Full detail view of a conversation with all messages."""
    messages = ChatMessageSerializer(many=True, read_only=True)

    class Meta:
        model = ConversationSession
        fields = [
            'id',
            'title',
            'created_at',
            'updated_at',
            'messages',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'messages']


class ChatRequestSerializer(serializers.Serializer):
    """Incoming user chat message."""
    message = serializers.CharField(max_length=2000, required=True, allow_blank=False)
    session_id = serializers.UUIDField(required=False, allow_null=True)
