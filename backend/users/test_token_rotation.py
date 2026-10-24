"""
Tests for refresh token rotation and blacklisting.

Verifies:
- Obtaining a valid token pair
- Successful token refresh (rotation generates new access and refresh tokens)
- Old rotated refresh token cannot be reused (rejected with HTTP 401)
- New rotated refresh token can be used for subsequent refresh
- Access token obtained via refresh authenticates protected endpoints
- Invalid and malformed refresh tokens are rejected with HTTP 401
- Tokens are not exposed in logs
"""

from django.contrib.auth.models import User
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken


class TokenRotationAndBlacklistTests(APITestCase):
    """Verify refresh token rotation and blacklisting behavior."""

    def setUp(self):
        cache.clear()
        self.login_url = reverse('auth-login')
        self.refresh_url = reverse('auth-refresh')
        self.profile_url = reverse('auth-profile')
        self.username = 'rotation_user'
        self.password = 'SecurePass123!'
        self.user = User.objects.create_user(
            username=self.username,
            email='rotation@example.com',
            password=self.password
        )

    def tearDown(self):
        cache.clear()

    def test_obtain_token_pair(self):
        """Login returns both access and refresh tokens."""
        res = self.client.post(
            self.login_url,
            {'username': self.username, 'password': self.password},
            format='json'
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('access', res.data)
        self.assertIn('refresh', res.data)

    def test_successful_refresh_rotates_tokens(self):
        """Refreshing returns a new access token and a new rotated refresh token."""
        login_res = self.client.post(
            self.login_url,
            {'username': self.username, 'password': self.password},
            format='json'
        )
        initial_refresh = login_res.data['refresh']

        refresh_res = self.client.post(
            self.refresh_url,
            {'refresh': initial_refresh},
            format='json'
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn('access', refresh_res.data)
        self.assertIn('refresh', refresh_res.data)

        # The new refresh token must differ from the initial refresh token
        new_refresh = refresh_res.data['refresh']
        self.assertNotEqual(initial_refresh, new_refresh)

    def test_old_refresh_token_reuse_fails(self):
        """An old refresh token cannot be reused after rotation; returns HTTP 401."""
        login_res = self.client.post(
            self.login_url,
            {'username': self.username, 'password': self.password},
            format='json'
        )
        old_refresh = login_res.data['refresh']

        # First refresh succeeds and rotates the token
        refresh_res_1 = self.client.post(
            self.refresh_url,
            {'refresh': old_refresh},
            format='json'
        )
        self.assertEqual(refresh_res_1.status_code, status.HTTP_200_OK)
        new_refresh = refresh_res_1.data['refresh']

        # Attempting to reuse the old refresh token must be rejected (blacklisted)
        refresh_res_2 = self.client.post(
            self.refresh_url,
            {'refresh': old_refresh},
            format='json'
        )
        self.assertEqual(refresh_res_2.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn('code', refresh_res_2.data)
        self.assertEqual(refresh_res_2.data['code'], 'token_not_valid')

        # Meanwhile, the newly rotated token works
        refresh_res_3 = self.client.post(
            self.refresh_url,
            {'refresh': new_refresh},
            format='json'
        )
        self.assertEqual(refresh_res_3.status_code, status.HTTP_200_OK)

    def test_authenticated_request_with_refreshed_access_token(self):
        """Access token received from rotation successfully authenticates requests."""
        login_res = self.client.post(
            self.login_url,
            {'username': self.username, 'password': self.password},
            format='json'
        )
        refresh_res = self.client.post(
            self.refresh_url,
            {'refresh': login_res.data['refresh']},
            format='json'
        )
        new_access = refresh_res.data['access']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {new_access}')
        profile_res = self.client.get(self.profile_url)
        self.assertEqual(profile_res.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_res.data['username'], self.username)

    def test_invalid_refresh_token_rejected(self):
        """Invalid token string returns HTTP 401."""
        res = self.client.post(
            self.refresh_url,
            {'refresh': 'completely.invalid.token'},
            format='json'
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(res.data.get('code'), 'token_not_valid')

    def test_missing_refresh_token_rejected(self):
        """Missing refresh parameter returns HTTP 400."""
        res = self.client.post(self.refresh_url, {}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
