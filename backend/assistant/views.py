import logging
import uuid
from django.shortcuts import get_object_or_404
from rest_framework import views, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from users.throttles import AIChatRateThrottle
from .models import ConversationSession, ChatMessage
from .serializers import (
    ChatMessageSerializer,
    ConversationSessionSerializer,
    ConversationDetailSerializer,
    ChatRequestSerializer,
)
from ai_service.client import ai_service_instance

logger = logging.getLogger(__name__)


class ChatEndpointView(views.APIView):
    """
    POST /api/assistant/chat/
    Send a message to the AI Productivity Assistant.
    Executes tool calling for task creation, scheduling queries, and conflict resolution.
    """
    permission_classes = [IsAuthenticated]
    throttle_classes = [AIChatRateThrottle]

    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user_text = serializer.validated_data['message'].strip()
        session_id = serializer.validated_data.get('session_id')

        # Retrieve or create session
        if session_id:
            try:
                session = ConversationSession.objects.get(id=session_id, user=request.user)
            except ConversationSession.DoesNotExist:
                return Response({'error': 'Conversation session not found.'}, status=status.HTTP_404_NOT_FOUND)
        else:
            session = ConversationSession.objects.create(user=request.user)

        # Retrieve the NEWEST 20 messages for context, ordered chronologically
        prior_messages = list(session.messages.order_by('-created_at')[:20])
        prior_messages.reverse()
        history = []
        for m in prior_messages:
            role = "user" if m.sender == ChatMessage.Sender.USER else "assistant"
            history.append({"role": role, "content": m.text})

        # Save user message
        user_msg = ChatMessage.objects.create(
            session=session,
            sender=ChatMessage.Sender.USER,
            text=user_text,
        )

        # If session title is default, summarize using the first message
        if session.title == 'New Conversation':
            clean_title = user_text[:35].replace('\n', ' ').strip()
            session.title = clean_title + ('...' if len(user_text) > 35 else '')
            session.save(update_fields=['title', 'updated_at'])

        # Generate response via AI Service (invoking tools as needed)
        ai_result = ai_service_instance.generate_chat_response(
            user=request.user,
            conversation_history=history,
            user_message=user_text
        )

        # Save assistant message
        assistant_msg = ChatMessage.objects.create(
            session=session,
            sender=ChatMessage.Sender.ASSISTANT,
            text=ai_result.get('reply', ''),
            tool_calls=ai_result.get('tool_calls'),
            tool_results=ai_result.get('tool_results'),
            proposals=ai_result.get('proposals'),
        )

        return Response({
            'session_id': str(session.id),
            'session_title': session.title,
            'user_message': ChatMessageSerializer(user_msg).data,
            'assistant_message': ChatMessageSerializer(assistant_msg).data,
        }, status=status.HTTP_200_OK)


class SessionListCreateView(views.APIView):
    """
    GET  /api/assistant/sessions/ - List all chat sessions for user
    POST /api/assistant/sessions/ - Create a new conversation session
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sessions = ConversationSession.objects.filter(user=request.user).order_by('-updated_at')
        serializer = ConversationSessionSerializer(sessions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        raw_title = request.data.get('title')
        if raw_title is None:
            title = 'New Conversation'
        elif not isinstance(raw_title, str):
            return Response({'title': ['Title must be a string.']}, status=status.HTTP_400_BAD_REQUEST)
        else:
            title = raw_title.strip()[:255] or 'New Conversation'
        session = ConversationSession.objects.create(user=request.user, title=title)
        return Response(ConversationSessionSerializer(session).data, status=status.HTTP_201_CREATED)


class SessionDetailView(views.APIView):
    """
    GET    /api/assistant/sessions/<uuid:session_id>/ - Get full conversation messages
    DELETE /api/assistant/sessions/<uuid:session_id>/ - Delete conversation session
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, session_id):
        session = get_object_or_404(ConversationSession, id=session_id, user=request.user)
        serializer = ConversationDetailSerializer(session)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, session_id):
        session = get_object_or_404(ConversationSession, id=session_id, user=request.user)
        session.delete()
        return Response({'message': 'Conversation deleted successfully.'}, status=status.HTTP_200_OK)


class ClearChatView(views.APIView):
    """
    POST /api/assistant/clear/ - Clear all messages in an active session or purge all sessions
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        session_id = request.data.get('session_id')
        if session_id:
            try:
                uuid.UUID(str(session_id))
            except (ValueError, TypeError):
                return Response({'session_id': ['Invalid session UUID.']}, status=status.HTTP_400_BAD_REQUEST)
            session = get_object_or_404(ConversationSession, id=session_id, user=request.user)
            session.messages.all().delete()
            return Response({'message': 'Conversation history cleared.'}, status=status.HTTP_200_OK)
        else:
            ConversationSession.objects.filter(user=request.user).delete()
            return Response({'message': 'All conversation sessions purged.'}, status=status.HTTP_200_OK)
