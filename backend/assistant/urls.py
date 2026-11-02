from django.urls import path
from .views import (
    ChatEndpointView,
    SessionListCreateView,
    SessionDetailView,
    ClearChatView,
)

urlpatterns = [
    path('chat/', ChatEndpointView.as_view(), name='assistant-chat'),
    path('sessions/', SessionListCreateView.as_view(), name='assistant-sessions'),
    path('sessions/<uuid:session_id>/', SessionDetailView.as_view(), name='assistant-session-detail'),
    path('clear/', ClearChatView.as_view(), name='assistant-clear'),
]
