from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from zoneinfo import available_timezones
from rest_framework import serializers
from .models import UserPreferences, UserFeedback

VALID_TIMEZONES = available_timezones()


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration."""
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'password_confirm', 'first_name', 'last_name')

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password_confirm'):
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        
        # Enforce Django password validators
        user_temp = User(
            username=attrs.get('username', ''),
            email=attrs.get('email', ''),
            first_name=attrs.get('first_name', ''),
            last_name=attrs.get('last_name', ''),
        )
        try:
            validate_password(attrs['password'], user=user_temp)
        except DjangoValidationError as e:
            raise serializers.ValidationError({'password': list(e.messages)})

        return attrs

    def validate_email(self, value):
        cleaned = (value or '').strip().lower()
        if cleaned and User.objects.filter(email__iexact=cleaned).exists():
            raise serializers.ValidationError('An account with this email already exists.')
        return cleaned

    def create(self, validated_data):
        with transaction.atomic():
            user = User.objects.create_user(
                username=validated_data['username'],
                email=validated_data.get('email', ''),
                password=validated_data['password'],
                first_name=validated_data.get('first_name', ''),
                last_name=validated_data.get('last_name', ''),
            )
            # Create default preferences for the new user
            UserPreferences.objects.create(user=user)
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for the current user's profile."""

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'date_joined')
        read_only_fields = fields


class UserPreferencesSerializer(serializers.ModelSerializer):
    """Serializer for user preferences."""
    default_task_duration = serializers.IntegerField(min_value=5, max_value=480, required=False)
    buffer_minutes = serializers.IntegerField(min_value=0, max_value=60, required=False)

    class Meta:
        model = UserPreferences
        fields = (
            'timezone',
            'preferred_work_start',
            'preferred_work_end',
            'sleep_start',
            'sleep_end',
            'default_task_duration',
            'buffer_minutes',
            'auto_reschedule',
            'assistant_tone',
        )

    def validate_timezone(self, value):
        if value not in VALID_TIMEZONES:
            raise serializers.ValidationError(f'Unknown timezone "{value}". Use a valid IANA timezone.')
        return value

    def validate(self, attrs):
        work_start = attrs.get('preferred_work_start', self.instance.preferred_work_start if self.instance else None)
        work_end = attrs.get('preferred_work_end', self.instance.preferred_work_end if self.instance else None)
        if work_start and work_end and work_end <= work_start:
            raise serializers.ValidationError({
                'preferred_work_end': 'Work end time must be after work start time.'
            })
        return attrs


class PasswordChangeSerializer(serializers.Serializer):
    """Serializer for authenticated password change."""
    old_password = serializers.CharField(write_only=True, required=True)
    new_password = serializers.CharField(write_only=True, required=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True, required=True)

    def validate(self, attrs):
        user = self.context['request'].user
        if not user.check_password(attrs['old_password']):
            raise serializers.ValidationError({'old_password': ['Current password is incorrect.']})
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': ['Passwords do not match.']})
        try:
            validate_password(attrs['new_password'], user=user)
        except DjangoValidationError as e:
            raise serializers.ValidationError({'new_password': list(e.messages)})
        return attrs


class PasswordResetRequestSerializer(serializers.Serializer):
    """Serializer for requesting a password reset email."""
    email = serializers.EmailField(required=True)


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Serializer for completing a password reset using uid + signed token."""
    uid = serializers.CharField(required=True)
    token = serializers.CharField(required=True)
    new_password = serializers.CharField(write_only=True, required=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True, required=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': ['Passwords do not match.']})
        return attrs


class AccountDeleteSerializer(serializers.Serializer):
    """Requires current password confirmation before deleting account."""
    password = serializers.CharField(write_only=True, required=True)


class UserFeedbackSerializer(serializers.ModelSerializer):
    """Serializer for in-app beta feedback submission."""
    message = serializers.CharField(min_length=3, max_length=2000)
    page = serializers.CharField(max_length=120, required=False, allow_blank=True, default='')

    class Meta:
        model = UserFeedback
        fields = ('id', 'category', 'message', 'page', 'created_at')
        read_only_fields = ('id', 'created_at')

    def validate_message(self, value):
        cleaned = (value or '').strip()
        if len(cleaned) < 3:
            raise serializers.ValidationError('Please enter at least 3 characters.')
        return cleaned
