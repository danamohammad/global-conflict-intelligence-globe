from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.core.middleware import (
    RateLimitMiddleware,
    RequestIdMiddleware,
    SecurityHeadersMiddleware,
)
from app.routers import admin, events, export, geo, live, reference, system
from app.ws_manager import redis_bridge

settings = get_settings()

logging.basicConfig(
    level=settings.log_level,
    format='{"ts":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","message":"%(message)s"}',
)
logger = logging.getLogger("gcig.api")

DESCRIPTION = """
Public-source conflict event API.

**Read this before using the data.**

* Events are *reported claims* until a reviewer marks them otherwise. Always
  display `status` and `confidence_score` alongside any event.
* `accuracy_radius_m` is the real location uncertainty. A point is not a
  precise location unless the radius says so.
* Events marked `is_synthetic` are test fixtures, not real reports.
* Sensitive locations are coarsened and delayed by policy. This API is not a
  real-time observation, tracking or targeting feed, and deliberately exposes
  no capability to become one.

See the methodology page on the web app for how confidence is calculated.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Relay pipeline messages from Redis to connected WebSocket/SSE clients.
    stop_event = asyncio.Event()
    bridge_task = asyncio.create_task(redis_bridge(settings.redis_url, stop_event))
    logger.info("API started; live bridge running")
    try:
        yield
    finally:
        stop_event.set()
        bridge_task.cancel()
        try:
            await bridge_task
        except asyncio.CancelledError:
            pass
        except Exception:  # noqa: BLE001 - shutdown must not raise
            logger.warning("Live bridge did not shut down cleanly")
        logger.info("API shutdown complete")


app = FastAPI(
    title="Global Conflict Intelligence Globe API",
    description=DESCRIPTION,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    openapi_url="/openapi.json",
)

# Middleware order matters: the last added runs first on the way in.
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestIdMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Never echo submitted values back: they can carry injected content.
    return JSONResponse(status_code=422, content={"detail": "Invalid request parameters"})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Never leak stack traces or internal details to clients.
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


app.include_router(events.router)
app.include_router(geo.router)
app.include_router(export.router)
app.include_router(reference.router)
app.include_router(system.router)
app.include_router(admin.router)
app.include_router(live.router)


@app.get("/", tags=["system"])
def root():
    return {
        "name": settings.app_name,
        "version": app.version,
        "docs": "/docs",
        "health": "/api/v1/system/health",
        "notice": "Public-source reported events. Reported is not confirmed.",
    }
