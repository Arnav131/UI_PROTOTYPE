from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import status
from rest_framework.test import APIClient

from goals.models import Goal
from tasks.models import Task
from users.models import UserPreferences

User = get_user_model()


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class Phase3AuthAndPrivacyTests(TestCase):
    def setUp(self):
        cache.clear()
        mail.outbox.clear()
        self.user = User.objects.create_user(
            username="p3_alice",
            email="alice@example.com",
            password="OldStrongPassword1!",
        )
        self.other = User.objects.create_user(
            username="p3_bob",
            email="bob@example.com",
            password="BobStrongPassword1!",
        )
        UserPreferences.objects.create(user=self.user, timezone="UTC")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_password_change_flow(self):
        # Wrong old password -> 400
        bad_old = self.client.post(
            "/api/auth/password/change/",
            {
                "old_password": "WrongPassword1!",
                "new_password": "NewStrongPassword2!",
                "new_password_confirm": "NewStrongPassword2!",
            },
            format="json",
        )
        self.assertEqual(bad_old.status_code, status.HTTP_400_BAD_REQUEST)

        # Weak new password -> 400
        weak = self.client.post(
            "/api/auth/password/change/",
            {
                "old_password": "OldStrongPassword1!",
                "new_password": "password",
                "new_password_confirm": "password",
            },
            format="json",
        )
        self.assertEqual(weak.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid change -> 200 and new password works
        ok = self.client.post(
            "/api/auth/password/change/",
            {
                "old_password": "OldStrongPassword1!",
                "new_password": "NewStrongPassword2!",
                "new_password_confirm": "NewStrongPassword2!",
            },
            format="json",
        )
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPassword2!"))

    def test_password_reset_anti_enumeration_and_confirm(self):
        anon = APIClient()

        # Unknown email still returns 200 and sends zero emails
        unknown = anon.post("/api/auth/password/reset/", {"email": "ghost@example.com"}, format="json")
        self.assertEqual(unknown.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

        # Known email returns 200 and sends reset email
        known = anon.post("/api/auth/password/reset/", {"email": "alice@example.com"}, format="json")
        self.assertEqual(known.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)

        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)

        # Invalid token rejected
        bad_tok = anon.post(
            "/api/auth/password/reset/confirm/",
            {
                "uid": uid,
                "token": "tampered-token",
                "new_password": "ResetStrongPassword3!",
                "new_password_confirm": "ResetStrongPassword3!",
            },
            format="json",
        )
        self.assertEqual(bad_tok.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid token succeeds
        ok = anon.post(
            "/api/auth/password/reset/confirm/",
            {
                "uid": uid,
                "token": token,
                "new_password": "ResetStrongPassword3!",
                "new_password_confirm": "ResetStrongPassword3!",
            },
            format="json",
        )
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("ResetStrongPassword3!"))

    def test_data_export_is_isolated_and_excludes_password(self):
        Task.objects.create(user=self.user, title="Alice Task")
        Task.objects.create(user=self.other, title="Bob Secret Task")
        Goal.objects.create(user=self.user, title="Alice Goal")

        res = self.client.get("/api/auth/export/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("attachment;", res["Content-Disposition"])
        self.assertNotIn("password", res.data["profile"])
        task_titles = [t["title"] for t in res.data["tasks"]]
        self.assertEqual(task_titles, ["Alice Task"])
        self.assertEqual([g["title"] for g in res.data["goals"]], ["Alice Goal"])

    def test_account_delete_requires_password_and_cascades(self):
        Task.objects.create(user=self.user, title="Alice Cascade Task")

        bad = self.client.delete("/api/auth/account/", {"password": "WrongPassword!"}, format="json")
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

        ok = self.client.delete("/api/auth/account/", {"password": "OldStrongPassword1!"}, format="json")
        self.assertEqual(ok.status_code, status.HTTP_200_OK)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertFalse(Task.objects.filter(title="Alice Cascade Task").exists())

    def test_security_response_headers_present_on_api(self):
        res = self.client.get("/api/auth/me/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res["Referrer-Policy"], "strict-origin-when-cross-origin")
        self.assertIn("camera=()", res["Permissions-Policy"])
        self.assertIn("frame-ancestors 'none'", res["Content-Security-Policy"])
