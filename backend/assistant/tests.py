import json
from unittest.mock import patch, MagicMock
from datetime import timedelta

from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from tasks.models import Task
from assistant.models import ConversationSession, ChatMessage

User = get_user_model()


class AssistantChatEndpointTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username="chatuser", email="chat@example.com", password="Password123!")
        self.other_user = User.objects.create_user(username="otheruser", email="other@example.com", password="Password123!")
        self.client.force_authenticate(user=self.user)

    def test_unauthenticated_request_fails(self):
        """Unauthenticated requests must be rejected with 401."""
        anon_client = APIClient()
        res = anon_client.post('/api/assistant/chat/', {'message': 'Hello'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_blank_message_fails_validation(self):
        """Empty or blank messages must return 400 Bad Request."""
        res = self.client.post('/api/assistant/chat/', {'message': '   '}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    @patch('assistant.views.ai_service_instance.generate_chat_response')
    def test_chat_creates_session_and_messages(self, mock_generate):
        """Sending a message without session_id automatically starts a new session."""
        mock_generate.return_value = {
            "reply": "Hello! I am your AI productivity assistant.",
            "tool_calls": [],
            "tool_results": [],
            "proposals": []
        }

        res = self.client.post('/api/assistant/chat/', {'message': 'Hi there!'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('session_id', res.data)
        self.assertEqual(res.data['assistant_message']['text'], "Hello! I am your AI productivity assistant.")

        # Verify DB session exists
        session = ConversationSession.objects.get(id=res.data['session_id'])
        self.assertEqual(session.user, self.user)
        self.assertEqual(session.messages.count(), 2)
        self.assertTrue(session.messages.filter(sender=ChatMessage.Sender.USER).exists())
        self.assertTrue(session.messages.filter(sender=ChatMessage.Sender.ASSISTANT).exists())

    @patch('assistant.views.ai_service_instance.generate_chat_response')
    def test_chat_appends_to_existing_session(self, mock_generate):
        """Subsequent messages in the same session must be appended properly."""
        session = ConversationSession.objects.create(user=self.user, title="Ongoing Thread")
        mock_generate.return_value = {
            "reply": "I see your follow up.",
            "tool_calls": [],
            "tool_results": [],
            "proposals": []
        }

        res = self.client.post('/api/assistant/chat/', {
            'message': 'Follow up question',
            'session_id': str(session.id)
        }, format='json')

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['session_id'], str(session.id))
        self.assertEqual(session.messages.count(), 2)

    @patch('assistant.views.ai_service_instance.generate_chat_response')
    def test_chat_with_tool_call_and_proposal(self, mock_generate):
        """Verify chat response can include executed tool calls and proposal cards."""
        task = Task.objects.create(user=self.user, title="Existing Project Task")
        proposal_mock = {
            "task_id": str(task.id),
            "task_title": task.title,
            "proposed_start": "2026-11-03T10:00:00Z",
            "proposed_end": "2026-11-03T11:00:00Z",
            "confidence_score": 0.95,
            "requires_confirmation": True
        }
        mock_generate.return_value = {
            "reply": f"I found an optimal slot for '{task.title}'.",
            "tool_calls": [{"id": "call_1", "name": "propose_schedule", "arguments": {"task_id": str(task.id)}}],
            "tool_results": [{"tool_call_id": "call_1", "name": "propose_schedule", "result": {"success": True}}],
            "proposals": [proposal_mock]
        }

        res = self.client.post('/api/assistant/chat/', {'message': 'When can I work on my project?'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        assistant_msg = res.data['assistant_message']
        self.assertIsNotNone(assistant_msg['proposals'])
        self.assertEqual(len(assistant_msg['proposals']), 1)
        self.assertEqual(assistant_msg['proposals'][0]['task_id'], str(task.id))

    def test_session_cross_user_isolation(self):
        """User A cannot access or append to User B's conversation session."""
        other_session = ConversationSession.objects.create(user=self.other_user, title="Other's Thread")
        
        # Try sending message to other user's session
        res = self.client.post('/api/assistant/chat/', {
            'message': 'Attempted intrusion',
            'session_id': str(other_session.id)
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

        # Try fetching other user's session
        res_get = self.client.get(f'/api/assistant/sessions/{other_session.id}/')
        self.assertEqual(res_get.status_code, status.HTTP_404_NOT_FOUND)

    def test_session_list_and_delete(self):
        """Test listing and deleting sessions."""
        s1 = ConversationSession.objects.create(user=self.user, title="Thread 1")
        s2 = ConversationSession.objects.create(user=self.user, title="Thread 2")
        ConversationSession.objects.create(user=self.other_user, title="Other Thread")

        res = self.client.get('/api/assistant/sessions/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 2)

        # Delete s1
        res_del = self.client.delete(f'/api/assistant/sessions/{s1.id}/')
        self.assertEqual(res_del.status_code, status.HTTP_200_OK)
        self.assertFalse(ConversationSession.objects.filter(id=s1.id).exists())

    def test_clear_session_messages(self):
        """Test clearing messages from an active session."""
        session = ConversationSession.objects.create(user=self.user, title="To Clear")
        ChatMessage.objects.create(session=session, sender=ChatMessage.Sender.USER, text="Hello")
        ChatMessage.objects.create(session=session, sender=ChatMessage.Sender.ASSISTANT, text="Hi")

        res = self.client.post('/api/assistant/clear/', {'session_id': str(session.id)}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(session.messages.count(), 0)
