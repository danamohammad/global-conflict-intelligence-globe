"""Security headers, request IDs and rate limiting.

The rate limiter is a fixed-window counter kept in Redis when available so all
API replicas share it, falling back to an in-process window when Redis is not
reachable. The fallback still limits a single replica; it is documented in
docs/deployment.md as a single-node control, not a distributed guarantee.
"""
from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings

logger = logging.getLogger("gcig.api")

# Cesium needs WebGL workers and blob/data URLs; the frontends are served from
# their own origins, so the API's own CSP can stay maximally restrictive.
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=(), interest-cohort=()",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
    "Cross-Origin-Resource-Policy": "cross-origin",
}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        for header, value in SECURITY_HEADERS.items():
            response.headers.setdefault(header, value)
        if get_settings().is_production:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Attach a request ID to every response and to the structured access log."""

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.state.request_id = request_id
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - started) * 1000
        response.headers["X-Request-ID"] = request_id
        logger.info(
            '{"request_id":"%s","method":"%s","path":"%s","status":%d,"duration_ms":%.1f}',
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response


class _FixedWindow:
    """Shared-when-possible fixed-window counter."""

    def __init__(self) -> None:
        self._local: dict[str, list[float]] = defaultdict(list)
        self._redis = None
        self._redis_checked = False

    def _client(self):
        if self._redis_checked:
            return self._redis
        self._redis_checked = True
        try:
            import redis

            client = redis.Redis.from_url(get_settings().redis_url, socket_connect_timeout=1)
            client.ping()
            self._redis = client
        except Exception:  # noqa: BLE001 - fall back to the in-process window
            logger.warning("Rate limiter falling back to in-process counters (Redis unavailable)")
            self._redis = None
        return self._redis

    def hit(self, key: str, limit: int, window_seconds: int) -> bool:
        """Record a hit. Returns True when the caller is still within the limit."""
        client = self._client()
        if client is not None:
            try:
                bucket = f"ratelimit:{key}:{int(time.time() // window_seconds)}"
                count = client.incr(bucket)
                if count == 1:
                    client.expire(bucket, window_seconds)
                return int(count) <= limit
            except Exception:  # noqa: BLE001 - degrade to local counting
                self._redis = None

        now = time.time()
        hits = [t for t in self._local[key] if now - t < window_seconds]
        hits.append(now)
        self._local[key] = hits
        return len(hits) <= limit


_window = _FixedWindow()

# Paths that get the stricter authentication limit.
_LOGIN_PATHS = ("/api/v1/admin/login", "/api/v1/admin/setup")


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        settings = get_settings()
        path = request.url.path

        if not settings.rate_limit_enabled or not path.startswith("/api/"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"

        if path in _LOGIN_PATHS:
            limit = settings.login_rate_limit_requests
            window = settings.login_rate_limit_window_seconds
            key = f"auth:{client_ip}"
        else:
            limit = settings.rate_limit_requests
            window = settings.rate_limit_window_seconds
            key = f"public:{client_ip}"

        if not _window.hit(key, limit, window):
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please slow down."},
                headers={"Retry-After": str(window)},
            )

        return await call_next(request)
