"""
Root URL configuration.
All API endpoints are namespaced under /api/.
"""

import logging
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from django.db import connection

logger = logging.getLogger(__name__)


def health_check(request):
    """Production health check verifying application and database readiness."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        logger.exception("Health check database probe failed")
        return JsonResponse({
            "status": "degraded",
            "database": "unavailable",
        }, status=503)

    return JsonResponse({
        "status": "ok",
        "database": "connected",
        "service": "productivity-assistant-api",
    })


urlpatterns = [
    path('healthz/', health_check, name='healthz'),
    path('api/health/', health_check, name='api-health'),
    path('admin/', admin.site.urls),
    path('api/auth/', include('users.urls')),
    path('api/tasks/', include('tasks.urls')),
    path('api/goals/', include('goals.urls')),
    path('api/schedule/', include('scheduler.urls')),
    path('api/assistant/', include('assistant.urls')),
    path('api/preferences/', include('users.preferences_urls')),
]
