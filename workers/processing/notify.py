"""Publish live-update messages to Redis for the API to relay over WebSocket.

The worker and the API are separate processes, so the API's in-process
WebSocket manager cannot see pipeline activity directly. The worker publishes
here; the API subscribes and fans out to connected clients. If Redis is
unavailable the pipeline continues -- live updates are a convenience, never a
correctness requirement.
"""
from __future__ import annotations

import json
import logging
import os

logger = logging.getLogger("gcig.notify")

LIVE_CHANNEL = "gcig.live"


def _client():
    try:
        import redis  # imported lazily so the pipeline runs without Redis installed
    except ImportError:
        return None
    url = os.environ.get("REDIS_URL")
    if not url:
        return None
    try:
        return redis.Redis.from_url(url, socket_connect_timeout=2)
    except Exception:  # noqa: BLE001
        return None


def publish(message: dict) -> bool:
    """Best-effort publish. Returns True when the message reached Redis."""
    client = _client()
    if client is None:
        return False
    try:
        client.publish(LIVE_CHANNEL, json.dumps(message, default=str))
        return True
    except Exception:  # noqa: BLE001
        logger.warning("Live update publish failed; continuing without live notification")
        return False
