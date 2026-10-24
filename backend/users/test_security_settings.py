"""
Tests for security settings fail-safe behaviors and environment configuration.

These tests use isolated subprocesses to evaluate config.settings under different
environment variable scenarios without mutating the running process's settings.
"""

import os
import sys
import subprocess
from django.test import SimpleTestCase


class SecuritySettingsTests(SimpleTestCase):
    """Verify safe handling of DEBUG, SECRET_KEY, and security headers."""

    def _run_settings_check(self, env_overrides):
        """Run an isolated Python snippet that imports config.settings with specified env."""
        env = os.environ.copy()
        # Always skip local .env file in isolated tests
        env['SKIP_DOTENV'] = '1'
        
        # Apply test overrides
        for k, v in env_overrides.items():
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v

        code = (
            "import os, sys\n"
            "sys.path.insert(0, os.getcwd())\n"
            "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')\n"
            "from django.conf import settings\n"
            "print(f'DEBUG={settings.DEBUG}')\n"
            "print(f'SECRET_KEY_LEN={len(settings.SECRET_KEY)}')\n"
            "print(f'SESSION_COOKIE_SECURE={settings.SESSION_COOKIE_SECURE}')\n"
            "print(f'CSRF_COOKIE_SECURE={settings.CSRF_COOKIE_SECURE}')\n"
        )

        result = subprocess.run(
            [sys.executable, '-c', code],
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            env=env,
            capture_output=True,
            text=True
        )
        return result

    def test_missing_secret_in_production_mode(self):
        """Production mode (DEBUG=False) must reject missing SECRET_KEY."""
        res = self._run_settings_check({
            'DEBUG': 'False',
            'SECRET_KEY': '',
        })
        self.assertNotEqual(res.returncode, 0)
        self.assertIn('ImproperlyConfigured', res.stderr)
        self.assertIn('SECRET_KEY environment variable is required', res.stderr)

    def test_known_insecure_secret_in_production_mode(self):
        """Production mode must reject known insecure or django-insecure development keys."""
        res = self._run_settings_check({
            'DEBUG': 'False',
            'SECRET_KEY': 'django-insecure-dev-key-change-in-production',
        })
        self.assertNotEqual(res.returncode, 0)
        self.assertIn('ImproperlyConfigured', res.stderr)
        self.assertIn('non-development SECRET_KEY must be provided', res.stderr)

    def test_short_secret_in_production_mode(self):
        """Production mode must reject SECRET_KEY with fewer than 50 characters."""
        res = self._run_settings_check({
            'DEBUG': 'False',
            'SECRET_KEY': 'short-random-secret-key-less-than-fifty-chars',
        })
        self.assertNotEqual(res.returncode, 0)
        self.assertIn('ImproperlyConfigured', res.stderr)
        self.assertIn('at least 50 characters', res.stderr)

    def test_valid_configured_production_secret(self):
        """Valid >=50 char secret with DEBUG=False loads securely with secure cookie defaults."""
        valid_secret = 'c' * 60
        res = self._run_settings_check({
            'DEBUG': 'False',
            'SECRET_KEY': valid_secret,
        })
        self.assertEqual(res.returncode, 0, msg=f"Stderr: {res.stderr}")
        self.assertIn('DEBUG=False', res.stdout)
        self.assertIn('SECRET_KEY_LEN=60', res.stdout)
        self.assertIn('SESSION_COOKIE_SECURE=True', res.stdout)
        self.assertIn('CSRF_COOKIE_SECURE=True', res.stdout)

    def test_default_debug_behavior(self):
        """When DEBUG is absent from env, it must default to False."""
        valid_secret = 'd' * 60
        res = self._run_settings_check({
            'DEBUG': None,
            'SECRET_KEY': valid_secret,
        })
        self.assertEqual(res.returncode, 0, msg=f"Stderr: {res.stderr}")
        self.assertIn('DEBUG=False', res.stdout)

    def test_explicit_development_configuration(self):
        """Explicit DEBUG=True permits development fallback and non-secure cookies for local HTTP."""
        res = self._run_settings_check({
            'DEBUG': 'True',
            'SECRET_KEY': '',
        })
        self.assertEqual(res.returncode, 0, msg=f"Stderr: {res.stderr}")
        self.assertIn('DEBUG=True', res.stdout)
        self.assertIn('SESSION_COOKIE_SECURE=False', res.stdout)
        self.assertIn('CSRF_COOKIE_SECURE=False', res.stdout)
