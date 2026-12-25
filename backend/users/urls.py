"""Auth-related URLs: register, login (JWT), logout, refresh, password lifecycle, export/delete."""

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    RegisterView,
    LoginView,
    LogoutView,
    ProfileView,
    PasswordChangeView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    AccountDataExportView,
    AccountDeleteView,
    UserFeedbackView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='auth-register'),
    path('login/', LoginView.as_view(), name='auth-login'),
    path('logout/', LogoutView.as_view(), name='auth-logout'),
    path('refresh/', TokenRefreshView.as_view(), name='auth-refresh'),
    path('me/', ProfileView.as_view(), name='auth-profile'),
    path('password/change/', PasswordChangeView.as_view(), name='auth-password-change'),
    path('password/reset/', PasswordResetRequestView.as_view(), name='auth-password-reset'),
    path('password/reset/confirm/', PasswordResetConfirmView.as_view(), name='auth-password-reset-confirm'),
    path('export/', AccountDataExportView.as_view(), name='auth-export'),
    path('account/', AccountDeleteView.as_view(), name='auth-delete-account'),
    path('feedback/', UserFeedbackView.as_view(), name='auth-feedback'),
]
