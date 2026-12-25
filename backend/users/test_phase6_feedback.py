from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from users.models import UserFeedback

User = get_user_model()


class Phase6FeedbackTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="beta_user",
            email="beta@example.com",
            password="StrongPassword123!",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_unauthenticated_feedback_rejected(self):
        anon = APIClient()
        res = anon.post("/api/auth/feedback/", {"category": "idea", "message": "Hello!"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_submit_valid_feedback(self):
        res = self.client.post(
            "/api/auth/feedback/",
            {"category": "bug", "message": "Timeline scrolled slowly on mobile.", "page": "/schedule"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(UserFeedback.objects.count(), 1)
        entry = UserFeedback.objects.first()
        self.assertEqual(entry.user, self.user)
        self.assertEqual(entry.category, "bug")
        self.assertEqual(entry.page, "/schedule")

    def test_blank_or_invalid_category_rejected(self):
        self.assertEqual(
            self.client.post("/api/auth/feedback/", {"category": "idea", "message": "   "}, format="json").status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.post("/api/auth/feedback/", {"category": "unknown", "message": "Nice app"}, format="json").status_code,
            status.HTTP_400_BAD_REQUEST,
        )
