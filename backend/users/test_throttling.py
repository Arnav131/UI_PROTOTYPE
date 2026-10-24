"""
Tests for login and registration rate limiting (throttling).

Verifies DRF throttling on /api/auth/login/ and /api/auth/register/.
Tests cover:
- Repeated failed login attempts
- Login throttling response format (HTTP 429)
- Registration throttling response (HTTP 429)
- Legitimate requests within configured limits
- Configurable throttle rates via REST_FRAMEWORK settings
"""

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class AuthThrottlingTests(APITestCase):
    """Verify application-level rate limiting on authentication endpoints."""

    def setUp(self):
        cache.clear()
        self.login_url = reverse('auth-login')
        self.register_url = reverse('auth-register')
        self.username = 'throttle_user'
        self.password = 'ValidPass123!'
        self.user = User.objects.create_user(
            username=self.username,
            password=self.password
        )

    def tearDown(self):
        cache.clear()

    @override_settings(REST_FRAMEWORK={
        'DEFAULT_AUTHENTICATION_CLASSES': (
            'rest_framework_simplejwt.authentication.JWTAuthentication',
        ),
        'DEFAULT_PERMISSION_CLASSES': (
            'rest_framework.permissions.IsAuthenticated',
        ),
        'DEFAULT_THROTTLE_RATES': {
            'login': '3/minute',
            'register': '3/minute',
        },
    })
    def test_repeated_failed_login_throttled(self):
        """Repeated failed login attempts are throttled after exceeding the limit."""
        bad_payload = {'username': self.username, 'password': 'WrongPassword!'}
        
        # First 3 attempts return 401 Unauthorized
        for i in range(3):
            res = self.client.post(self.login_url, bad_payload, format='json')
            self.assertEqual(
                res.status_code, status.HTTP_401_UNAUTHORIZED,
                f"Attempt {i+1} should fail with 401, got {res.status_code}"
            )

        # 4th attempt exceeds 3/minute limit and must be throttled with HTTP 429
        res_throttled = self.client.post(self.login_url, bad_payload, format='json')
        self.assertEqual(res_throttled.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn('detail', res_throttled.data)
        self.assertIn('throttled', res_throttled.data['detail'].lower())

    @override_settings(REST_FRAMEWORK={
        'DEFAULT_AUTHENTICATION_CLASSES': (
            'rest_framework_simplejwt.authentication.JWTAuthentication',
        ),
        'DEFAULT_PERMISSION_CLASSES': (
            'rest_framework.permissions.IsAuthenticated',
        ),
        'DEFAULT_THROTTLE_RATES': {
            'login': '3/minute',
            'register': '3/minute',
        },
    })
    def test_successful_login_within_limit(self):
        """Legitimate login requests within the limit succeed with HTTP 200."""
        good_payload = {'username': self.username, 'password': self.password}
        
        # 2 attempts are within the 3/minute limit
        for i in range(2):
            res = self.client.post(self.login_url, good_payload, format='json')
            self.assertEqual(res.status_code, status.HTTP_200_OK)
            self.assertIn('access', res.data)
            self.assertIn('refresh', res.data)

    @override_settings(REST_FRAMEWORK={
        'DEFAULT_AUTHENTICATION_CLASSES': (
            'rest_framework_simplejwt.authentication.JWTAuthentication',
        ),
        'DEFAULT_PERMISSION_CLASSES': (
            'rest_framework.permissions.IsAuthenticated',
        ),
        'DEFAULT_THROTTLE_RATES': {
            'login': '3/minute',
            'register': '2/minute',
        },
    })
    def test_registration_throttled_response(self):
        """Repeated registration requests are throttled after exceeding the rate limit."""
        for i in range(2):
            payload = {
                'username': f'reg_user_{i}',
                'password': 'SecurePassword123!',
                'password_confirm': 'SecurePassword123!',
            }
            res = self.client.post(self.register_url, payload, format='json')
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        # 3rd request exceeds 2/minute limit -> 429
        excess_payload = {
            'username': 'reg_user_excess',
            'password': 'SecurePassword123!',
            'password_confirm': 'SecurePassword123!',
        }
        res_throttled = self.client.post(self.register_url, excess_payload, format='json')
        self.assertEqual(res_throttled.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn('detail', res_throttled.data)

    @override_settings(REST_FRAMEWORK={
        'DEFAULT_AUTHENTICATION_CLASSES': (
            'rest_framework_simplejwt.authentication.JWTAuthentication',
        ),
        'DEFAULT_PERMISSION_CLASSES': (
            'rest_framework.permissions.IsAuthenticated',
        ),
        'DEFAULT_THROTTLE_RATES': {
            'login': '5/minute',
            'register': '5/minute',
        },
    })
    def test_login_throttling_blocks_subsequent_valid_credentials(self):
        """Once throttled, even valid credentials from the same client IP are rejected with 429."""
        bad_payload = {'username': self.username, 'password': 'WrongPassword!'}
        good_payload = {'username': self.username, 'password': self.password}

        for _ in range(5):
            self.client.post(self.login_url, bad_payload, format='json')

        # 6th attempt with correct credentials must still be throttled
        res = self.client.post(self.login_url, good_payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
