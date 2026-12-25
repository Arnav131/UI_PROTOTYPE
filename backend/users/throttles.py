"""
Authentication throttling classes.

Provides application-level rate limiting for login and registration endpoints.
Configured via REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] in settings.
NOTE: These throttles use the configured Django cache backend (LocMemCache by default).
In distributed production deployments, a shared cache backend (e.g. Redis) is required
for throttling to be shared across worker processes/instances.
DRF built-in throttles are application-level safeguards against brute force,
not a complete DDoS defence.
"""

from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework.settings import api_settings


class LoginRateThrottle(AnonRateThrottle):
    """
    Rate limit for login attempts (/api/auth/login/).
    Throttles by client IP.
    """
    scope = 'login'

    def get_rate(self):
        return api_settings.DEFAULT_THROTTLE_RATES.get(self.scope)


class RegisterRateThrottle(AnonRateThrottle):
    """
    Rate limit for registration attempts (/api/auth/register/).
    Throttles by client IP.
    """
    scope = 'register'

    def get_rate(self):
        return api_settings.DEFAULT_THROTTLE_RATES.get(self.scope)


class PasswordResetRateThrottle(AnonRateThrottle):
    """
    Rate limit for password reset requests & confirmations.
    Throttles by client IP to prevent email spam or token brute-forcing.
    """
    scope = 'password_reset'

    def get_rate(self):
        return api_settings.DEFAULT_THROTTLE_RATES.get(self.scope)


class AIChatRateThrottle(UserRateThrottle):
    """
    Rate limit for AI Assistant chat requests (/api/assistant/chat/).
    Protects external LLM quotas from abuse.
    """
    scope = 'ai_chat'

    def get_rate(self):
        return api_settings.DEFAULT_THROTTLE_RATES.get(self.scope)
