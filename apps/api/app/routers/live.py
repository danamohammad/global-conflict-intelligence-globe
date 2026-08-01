"""Live update channels: WebSocket and Server-Sent Events.

The processing worker publishes to Redis; this module relays those messages to
connected browsers so the globe updates without a page reload. Clients that
cannot use WebSocket fall back to SSE.

"Live" here means "as fast as our sources allow". Every payload carries
last_ingestion_at and the publication-delay policy so the UI can state plainly
when data is delayed rather than implying real-time observation.
"""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.core import RawReport
from app.ws_manager import manager

router = APIRouter(tags=["live"])

# Keepalive cadence for SSE, in seconds. Proxies drop idle connections.
SSE_HEARTBEAT_SECONDS = 20


def _status_payload(db: Session) -> dict:
    settings = get_settings()
    last_ingestion = db.scalar(select(func.max(RawReport.fetched_at)))
    return {
        "type": "status",
        "server_time": datetime.now(timezone.utc).isoformat(),
        "last_ingestion_at": last_ingestion.isoformat() if last_ingestion else None,
        "publication_delay_minutes": settings.publication_delay_minutes,
        "notice": (
            "Updates are as timely as the underlying public sources allow. Sensitive locations "
            "are delayed and coarsened by policy; this is not a real-time observation feed."
        ),
    }


@router.websocket("/api/v1/live")
async def live_websocket(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # The client sends pings; we only need to keep the socket drained.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:  # noqa: BLE001 - never let one bad socket take down the endpoint
        manager.disconnect(websocket)


@router.get("/api/v1/live/sse", summary="Server-Sent Events fallback for live updates")
async def live_sse(db: Session = Depends(get_db)):
    settings = get_settings()
    initial = _status_payload(db)

    async def event_stream():
        yield f"data: {json.dumps(initial)}\n\n"

        queue: asyncio.Queue[str] = asyncio.Queue(maxsize=100)
        manager.subscribe_queue(queue)
        try:
            while True:
                try:
                    message = await asyncio.wait_for(queue.get(), timeout=SSE_HEARTBEAT_SECONDS)
                    yield f"data: {message}\n\n"
                except asyncio.TimeoutError:
                    # Comment frame: keeps proxies from closing an idle stream.
                    yield ": keepalive\n\n"
        finally:
            manager.unsubscribe_queue(queue)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "X-Publication-Delay-Minutes": str(settings.publication_delay_minutes),
        },
    )


@router.get("/api/v1/live/status", summary="Data freshness and delay policy")
def live_status(db: Session = Depends(get_db)):
    return _status_payload(db)
