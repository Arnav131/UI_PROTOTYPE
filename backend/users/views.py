import logging
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from .serializers import (
    UserRegistrationSerializer,
    UserProfileSerializer,
    UserPreferencesSerializer,
    PasswordChangeSerializer,
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer,
    AccountDeleteSerializer,
    UserFeedbackSerializer,
)
from .models import UserPreferences
from .throttles import LoginRateThrottle, RegisterRateThrottle, PasswordResetRateThrottle, AIChatRateThrottle

logger = logging.getLogger(__name__)
User = get_user_model()


class LoginView(TokenObtainPairView):
    """
    Obtain JWT token pair (login) with brute-force rate limiting.
    Contract identical to TokenObtainPairView.
    """
    throttle_classes = [LoginRateThrottle]


class RegisterView(generics.CreateAPIView):
    """Register a new user. No authentication required."""
    serializer_class = UserRegistrationSerializer
    permission_classes = (permissions.AllowAny,)
    throttle_classes = [RegisterRateThrottle]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                'message': 'Registration successful.',
                'user': UserProfileSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LogoutView(APIView):
    """Blacklist the supplied refresh token so it cannot be reused."""
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token or not isinstance(refresh_token, str):
            return Response(
                {'detail': 'Refresh token is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except TokenError:
            return Response(
                {'detail': 'Invalid or expired refresh token.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)


class ProfileView(APIView):
    """Get the current authenticated user's profile."""

    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data)


class PreferencesView(APIView):
    """Get or update the current user's preferences."""

    def get(self, request):
        prefs, _ = UserPreferences.objects.get_or_create(user=request.user)
        serializer = UserPreferencesSerializer(prefs)
        return Response(serializer.data)

    def put(self, request):
        prefs, _ = UserPreferences.objects.get_or_create(user=request.user)
        serializer = UserPreferencesSerializer(prefs, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class PasswordChangeView(APIView):
    """POST /api/auth/password/change/ - Authenticated password change."""
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])

        # Optionally blacklist current refresh token so stale sessions are invalidated
        refresh_token = request.data.get('refresh')
        if refresh_token and isinstance(refresh_token, str):
            try:
                RefreshToken(refresh_token).blacklist()
            except TokenError:
                pass

        return Response({'message': 'Password updated successfully.'}, status=status.HTTP_200_OK)


class PasswordResetRequestView(APIView):
    """
    POST /api/auth/password/reset/ - Request a signed password reset link.
    Always returns HTTP 200 to prevent email/account enumeration.
    """
    permission_classes = (permissions.AllowAny,)
    throttle_classes = [PasswordResetRateThrottle]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email'].strip().lower()

        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
            reset_url = f"{frontend_url}/reset-password?uid={uid}&token={token}"
            try:
                send_mail(
                    subject='Reset your Productivy password',
                    message=(
                        f"Hi {user.first_name or user.username},\n\n"
                        f"Use this link to reset your password:\n{reset_url}\n\n"
                        "If you did not request this, you can safely ignore this email."
                    ),
                    from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@productivy.app'),
                    recipient_list=[user.email],
                    fail_silently=False,
                )
            except Exception:
                logger.exception("Failed to send password reset email")

        return Response(
            {'message': 'If an account exists for that email, a reset link has been sent.'},
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    """POST /api/auth/password/reset/confirm/ - Verify token and set new password."""
    permission_classes = (permissions.AllowAny,)
    throttle_classes = [PasswordResetRateThrottle]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        uid = serializer.validated_data['uid']
        token = serializer.validated_data['token']
        new_password = serializer.validated_data['new_password']

        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_id, is_active=True)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return Response({'detail': 'Invalid or expired reset link.'}, status=status.HTTP_400_BAD_REQUEST)

        if not default_token_generator.check_token(user, token):
            return Response({'detail': 'Invalid or expired reset link.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as e:
            return Response({'new_password': list(e.messages)}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save(update_fields=['password'])
        return Response({'message': 'Password reset successfully. You can now sign in.'}, status=status.HTTP_200_OK)


class AccountDataExportView(APIView):
    """GET /api/auth/export/ - Download all data owned by the authenticated user (no secrets)."""
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        from tasks.models import Task
        from goals.models import Goal
        from assistant.models import ConversationSession

        user = request.user
        prefs, _ = UserPreferences.objects.get_or_create(user=user)

        tasks_data = list(
            Task.objects.filter(user=user).values(
                'id', 'title', 'description', 'notes', 'status', 'priority',
                'deadline', 'scheduled_start', 'scheduled_end',
                'is_locked', 'is_flexible', 'goal_id',
                'created_at', 'updated_at', 'completed_at',
            )
        )
        goals_data = list(
            Goal.objects.filter(user=user).values(
                'id', 'title', 'description', 'status', 'target_date',
                'created_at', 'updated_at',
            )
        )
        conversations_data = []
        for s in ConversationSession.objects.filter(user=user).prefetch_related('messages'):
            conversations_data.append({
                'id': str(s.id),
                'title': s.title,
                'created_at': s.created_at.isoformat(),
                'messages': [
                    {
                        'sender': m.sender,
                        'text': m.text,
                        'created_at': m.created_at.isoformat(),
                    }
                    for m in s.messages.all()
                ],
            })

        payload = {
            'exported_at': timezone.now().isoformat(),
            'profile': UserProfileSerializer(user).data,
            'preferences': UserPreferencesSerializer(prefs).data,
            'tasks': tasks_data,
            'goals': goals_data,
            'conversations': conversations_data,
        }
        response = Response(payload, status=status.HTTP_200_OK)
        response['Content-Disposition'] = 'attachment; filename="productivy-data-export.json"'
        return response


class AccountDeleteView(APIView):
    """DELETE /api/auth/account/ - Permanently delete account and all owned data."""
    permission_classes = (permissions.IsAuthenticated,)

    def delete(self, request):
        serializer = AccountDeleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data['password']):
            return Response(
                {'password': ['Password is incorrect.']},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            user.delete()
        return Response({'message': 'Account and all associated data deleted.'}, status=status.HTTP_200_OK)


class UserFeedbackView(APIView):
    """POST /api/auth/feedback/ - Submit in-app beta feedback (stored for admin review)."""
    permission_classes = (permissions.IsAuthenticated,)
    throttle_classes = [AIChatRateThrottle]

    def post(self, request):
        serializer = UserFeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        entry = serializer.save(user=request.user)
        return Response(
            {
                'message': 'Thanks for your feedback!',
                'feedback': UserFeedbackSerializer(entry).data,
            },
            status=status.HTTP_201_CREATED,
        )
