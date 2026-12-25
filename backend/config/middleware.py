"""
Security response headers and structured request-ID logging middleware.

- Adds Referrer-Policy, Permissions-Policy, and strict API CSP headers.
- Generates or validates X-Request-ID and emits one structured request log
  line per call (never logging headers, tokens, passwords, or request bodies).
"""

import json
import logging
import re
import time
import uuid

request_logger = logging.getLogger("http.request")
_VALID_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if request.path.startswith("/api/"):
            response.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        return response


class RequestLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming_id = request.META.get("HTTP_X_REQUEST_ID", "").strip()
        request_id = incoming_id if _VALID_REQUEST_ID_RE.match(incoming_id) else uuid.uuid4().hex
        request.request_id = request_id

        start = time.monotonic()
        response = self.get_response(request)
        duration_ms = round((time.monotonic() - start) * 1000, 1)

        response["X-Request-ID"] = request_id

        # Avoid noisy logs for static files and health probes returning 200
        if not request.path.startswith("/static/") and not (
            request.path in ("/healthz/", "/api/health/") and response.status_code == 200
        ):
            user = getattr(request, "user", None)
            user_id = getattr(user, "id", None) if (user is not None and getattr(user, "is_authenticated", False)) else None
            payload = {
                "request_id": request_id,
                "method": request.method,
                "path": request.path,
                "status": response.status_code,
                "duration_ms": duration_ms,
                "user_id": user_id,
            }
            request_logger.info(json.dumps(payload))

        return response
