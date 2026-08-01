"""System, health, statistics and observability endpoints.

/collectors reports every collector the platform knows about, including the
ones with no credentials, so an operator can always see what is actually
running versus what is merely named.
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.queries import (
    EventFilters,
    apply_filters,
    event_filter_params,
    public_visibility_clause,
)
from app.database import get_db
from app.models.core import CollectorCheckpoint, Event, RawReport
from app.schemas.schemas import (
    CollectorStatusOut,
    StatisticsOut,
    TimelineBucket,
    TimelineOut,
)

router = APIRouter(prefix="/api/v1/system", tags=["system"])

# name -> (source_type, settings attribute controlling it)
ALL_COLLECTORS = [
    ("rss", "rss", "collector_rss_enabled"),
    ("gdelt", "api", "collector_gdelt_enabled"),
    ("synthetic_fixture", "fixture", "collector_synthetic_enabled"),
    ("telegram", "social", "collector_telegram_enabled"),
    ("bluesky", "social", "collector_bluesky_enabled"),
    ("mastodon", "social", "collector_mastodon_enabled"),
    ("youtube", "video", "collector_youtube_enabled"),
    ("acled", "structured", "collector_acled_enabled"),
    ("nasa_firms", "satellite", "collector_nasa_firms_enabled"),
    ("aviation", "tracking", "collector_aviation_enabled"),
    ("ais", "tracking", "collector_ais_enabled"),
]


@router.get("/health", summary="Liveness probe")
def health():
    return {"status": "ok", "app": get_settings().app_name}


@router.get("/readiness", summary="Readiness probe (checks database, PostGIS and Redis)")
def readiness(db: Session = Depends(get_db)):
    settings = get_settings()

    try:
        db.execute(text("SELECT 1"))
        database_ok = True
    except Exception:  # noqa: BLE001
        database_ok = False

    try:
        db.execute(text("SELECT PostGIS_Version()"))
        postgis_ok = True
    except Exception:  # noqa: BLE001
        postgis_ok = False

    try:
        import redis

        redis.Redis.from_url(settings.redis_url, socket_connect_timeout=1).ping()
        redis_ok = True
    except Exception:  # noqa: BLE001
        # Redis powers live updates and shared rate limiting, not core reads,
        # so it is reported but does not fail readiness.
        redis_ok = False

    ready = database_ok and postgis_ok
    return {
        "status": "ready" if ready else "not_ready",
        "database": database_ok,
        "postgis": postgis_ok,
        "redis": redis_ok,
    }


@router.get("/collectors", response_model=list[CollectorStatusOut])
def collectors(db: Session = Depends(get_db)):
    settings = get_settings()
    existing = {c.collector_name: c for c in db.scalars(select(CollectorCheckpoint)).all()}

    results = []
    for name, source_type, flag in ALL_COLLECTORS:
        checkpoint = existing.get(name)
        enabled = getattr(settings, flag, False)

        if checkpoint:
            status = checkpoint.health_status
            # A collector that is switched off should say so, even if it once ran.
            if not enabled and status != "error":
                status = "disabled"
            results.append(
                CollectorStatusOut(
                    collector_name=checkpoint.collector_name,
                    source_type=checkpoint.source_type,
                    health_status=status,
                    last_success_at=checkpoint.last_success_at,
                    last_attempt_at=checkpoint.last_attempt_at,
                    items_collected_total=checkpoint.items_collected_total or 0,
                    last_error=checkpoint.last_error,
                )
            )
        else:
            results.append(
                CollectorStatusOut(
                    collector_name=name,
                    source_type=source_type,
                    health_status="disabled" if not enabled else "not_configured",
                    last_success_at=None,
                    last_attempt_at=None,
                    items_collected_total=0,
                    last_error=None,
                )
            )
    return results


@router.get("/statistics", response_model=StatisticsOut)
def statistics(db: Session = Depends(get_db)):
    published = public_visibility_clause()

    total = db.scalar(select(func.count()).select_from(Event).where(published)) or 0

    by_status = {
        getattr(status, "value", status): count
        for status, count in db.execute(
            select(Event.status, func.count()).where(published).group_by(Event.status)
        ).all()
    }
    by_domain = {
        domain: count
        for domain, count in db.execute(
            select(Event.domain, func.count()).where(published).group_by(Event.domain)
        ).all()
    }
    synthetic = (
        db.scalar(
            select(func.count()).select_from(Event).where(published, Event.is_synthetic.is_(True))
        )
        or 0
    )

    raw_total = db.scalar(select(func.count()).select_from(RawReport)) or 0
    raw_unprocessed = (
        db.scalar(select(func.count()).select_from(RawReport).where(RawReport.processed.is_(False)))
        or 0
    )
    last_ingestion = db.scalar(select(func.max(RawReport.fetched_at)))

    return StatisticsOut(
        total_published_events=total,
        by_status=by_status,
        by_domain=by_domain,
        synthetic_events=synthetic,
        raw_reports_total=raw_total,
        raw_reports_unprocessed=raw_unprocessed,
        last_ingestion_at=last_ingestion,
        generated_at=datetime.now(timezone.utc),
    )


@router.get("/timeline", response_model=TimelineOut, summary="Event counts bucketed over time")
def timeline(
    db: Session = Depends(get_db),
    filters: EventFilters = Depends(event_filter_params),
    interval: str = Query("day", pattern="^(hour|day|week)$"),
):
    bucket = func.date_trunc(interval, Event.event_time).label("bucket")
    matching_ids = apply_filters(select(Event.id), filters, public=True)

    rows = db.execute(
        select(bucket, func.count())
        .where(Event.id.in_(matching_ids), Event.event_time.is_not(None))
        .group_by(bucket)
        .order_by(bucket)
    ).all()

    return TimelineOut(
        interval=interval,
        buckets=[TimelineBucket(bucket_start=row[0], count=row[1]) for row in rows],
    )


@router.get("/metrics", response_class=PlainTextResponse, summary="Prometheus-compatible metrics")
def metrics(db: Session = Depends(get_db)):
    published = public_visibility_clause()

    events_published = db.scalar(select(func.count()).select_from(Event).where(published)) or 0
    events_total = db.scalar(select(func.count()).select_from(Event)) or 0
    raw_total = db.scalar(select(func.count()).select_from(RawReport)) or 0
    queue_depth = (
        db.scalar(select(func.count()).select_from(RawReport).where(RawReport.processed.is_(False)))
        or 0
    )

    lines = [
        "# HELP gcig_events_total Total events stored, including unpublished.",
        "# TYPE gcig_events_total gauge",
        f"gcig_events_total {events_total}",
        "# HELP gcig_events_published Events currently visible on public endpoints.",
        "# TYPE gcig_events_published gauge",
        f"gcig_events_published {events_published}",
        "# HELP gcig_raw_reports_total Raw reports ingested.",
        "# TYPE gcig_raw_reports_total gauge",
        f"gcig_raw_reports_total {raw_total}",
        "# HELP gcig_processing_queue_depth Raw reports awaiting processing.",
        "# TYPE gcig_processing_queue_depth gauge",
        f"gcig_processing_queue_depth {queue_depth}",
        "# HELP gcig_collector_healthy 1 when the collector last ran successfully.",
        "# TYPE gcig_collector_healthy gauge",
    ]

    for checkpoint in db.scalars(select(CollectorCheckpoint)).all():
        label = f'collector="{checkpoint.collector_name}"'
        healthy = 1 if checkpoint.health_status == "healthy" else 0
        lines.append(f"gcig_collector_healthy{{{label}}} {healthy}")
        lines.append(
            f"gcig_collector_items_total{{{label}}} {checkpoint.items_collected_total or 0}"
        )

    return "\n".join(lines) + "\n"
