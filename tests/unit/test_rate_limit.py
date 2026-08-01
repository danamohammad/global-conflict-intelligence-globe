"""Fixed-window rate limiter.

Exercises the in-process fallback path directly, which is what runs whenever
Redis is unreachable. The integration suite disables rate limiting so it does
not throttle its own traffic, so this is where the limiter's behaviour is
actually verified.
"""
from __future__ import annotations

import time

import pytest

from app.core.middleware import _FixedWindow


@pytest.fixture
def window(monkeypatch):
    limiter = _FixedWindow()
    # Force the local fallback: these tests must not depend on a live Redis.
    monkeypatch.setattr(limiter, "_client", lambda: None)
    return limiter


def test_requests_within_the_limit_are_allowed(window):
    assert all(window.hit("client-a", limit=5, window_seconds=60) for _ in range(5))


def test_the_request_that_exceeds_the_limit_is_refused(window):
    for _ in range(5):
        window.hit("client-a", limit=5, window_seconds=60)
    assert window.hit("client-a", limit=5, window_seconds=60) is False


def test_further_requests_stay_refused(window):
    for _ in range(10):
        window.hit("client-a", limit=3, window_seconds=60)
    assert window.hit("client-a", limit=3, window_seconds=60) is False


def test_clients_are_counted_independently(window):
    for _ in range(5):
        window.hit("client-a", limit=5, window_seconds=60)

    # One noisy client must not lock everyone else out.
    assert window.hit("client-b", limit=5, window_seconds=60) is True


def test_the_window_expires(window):
    assert window.hit("client-a", limit=1, window_seconds=1) is True
    assert window.hit("client-a", limit=1, window_seconds=1) is False

    time.sleep(1.1)
    assert window.hit("client-a", limit=1, window_seconds=1) is True


def test_auth_and_public_buckets_do_not_share_a_budget(window):
    for _ in range(5):
        window.hit("auth:1.2.3.4", limit=5, window_seconds=60)

    # Exhausting the login budget must not block ordinary reads.
    assert window.hit("public:1.2.3.4", limit=5, window_seconds=60) is True


def test_a_redis_failure_degrades_to_local_counting(monkeypatch):
    limiter = _FixedWindow()

    class BrokenRedis:
        def incr(self, _key):
            raise ConnectionError("redis is down")

    monkeypatch.setattr(limiter, "_client", lambda: BrokenRedis())

    # Still limits, rather than failing open or raising.
    assert limiter.hit("client-a", limit=2, window_seconds=60) is True
    assert limiter.hit("client-a", limit=2, window_seconds=60) is True
    assert limiter.hit("client-a", limit=2, window_seconds=60) is False
