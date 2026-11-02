import zoneinfo
from django.utils import timezone


class UserTimezoneMiddleware:
    """
    Middleware that activates the authenticated user's preferred timezone
    for the duration of the request.
    Falls back to settings.TIME_ZONE if not authenticated or invalid.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, 'user', None)
        if user and user.is_authenticated:
            try:
                prefs = getattr(user, 'preferences', None)
                if prefs and prefs.timezone:
                    timezone.activate(zoneinfo.ZoneInfo(prefs.timezone))
            except Exception:
                timezone.deactivate()
        else:
            timezone.deactivate()

        try:
            response = self.get_response(request)
        finally:
            timezone.deactivate()

        return response
