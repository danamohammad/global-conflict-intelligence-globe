"""Fan-out for live updates: WebSocket sockets and SSE queues.

The processing worker runs in its own container, so it cannot reach this
in-process manager directly. It publishes to Redis instead; `redis_bridge`
subscribes and forwards into this manager. With Redis absent the API still
serves everything except live push, which is a documented degradation rather
than a failure.
"""
from __future__ import annotations

import asyncio
import json
import logging

from fastapi import WebSocket

logger = logging.getLogger("gcig.live")

LIVE_CHANNEL = "gcig.live"


class ConnectionManager:
    def __init__(self) -> None:
        self.active: list[WebSocket] = []
        self.queues: list[asyncio.Queue[str]] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket) -> None:
        if ws in self.active:
            self.active.remove(ws)

    def subscribe_queue(self, queue: asyncio.Queue[str]) -> None:
        self.queues.append(queue)

    def unsubscribe_queue(self, queue: asyncio.Queue[str]) -> None:
        if queue in self.queues:
            self.queues.remove(queue)

    @property
    def connection_count(self) -> int:
        return len(self.active) + len(self.queues)

    async def broadcast(self, message: dict) -> None:
        payload = json.dumps(message, default=str)

        dead: list[WebSocket] = []
        for ws in self.active:
            try:
                await ws.send_text(payload)
            except Exception:  # noqa: BLE001
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

        for queue in list(self.queues):
            try:
                queue.put_nowait(payload)
            except asyncio.QueueFull:
                # A slow SSE client must not stall the broadcast for everyone else.
                logger.warning("Dropping live update for a slow SSE consumer")


manager = ConnectionManager()


async def redis_bridge(redis_url: str, stop_event: asyncio.Event) -> None:
    """Subscribe to Redis and forward pipeline messages to connected clients."""
    try:
        import redis.asyncio as aioredis
    except ImportError:
        logger.warning("redis package unavailable; live push disabled")
        return

    while not stop_event.is_set():
        try:
            client = aioredis.Redis.from_url(redis_url, socket_connect_timeout=2)
            pubsub = client.pubsub()
            await pubsub.subscribe(LIVE_CHANNEL)
            logger.info("Live bridge subscribed to %s", LIVE_CHANNEL)

            while not stop_event.is_set():
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if not message:
                    continue
                try:
                    payload = json.loads(message["data"])
                except (ValueError, TypeError):
                    continue
                await manager.broadcast(payload)

            await pubsub.unsubscribe(LIVE_CHANNEL)
            await client.aclose()
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            # Reconnect with a fixed backoff; Redis may start after the API does.
            logger.warning("Live bridge disconnected (%s); retrying in 5s", exc)
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=5)
            except asyncio.TimeoutError:
                continue
