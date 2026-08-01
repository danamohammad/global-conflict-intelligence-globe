"""Geographic endpoints for the globe.

Clustering and heatmap aggregation run in PostgreSQL, not the browser: the
globe must stay responsive with 100k+ stored events, so the client never
downloads the full history. All routes share the public-visibility gate from
app.core.queries.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.queries import (
    EventFilters,
    apply_filters,
    apply_sort,
    event_filter_params,
    located_only,
)
from app.database import get_db
from app.models.core import Event
from app.schemas.schemas import ClusterOut

router = APIRouter(prefix="/api/v1/geo", tags=["geo"])

# Grid cell size in degrees per zoom bucket. Coarser cells at low zoom keep the
# number of returned clusters bounded regardless of how many events match.
ZOOM_GRID_DEGREES = {
    0: 20.0,
    1: 10.0,
    2: 5.0,
    3: 2.5,
    4: 1.0,
    5: 0.5,
    6: 0.25,
    7: 0.1,
    8: 0.05,
}


def _grid_for_zoom(zoom: int) -> float:
    return ZOOM_GRID_DEGREES.get(max(0, min(zoom, 8)), 0.05)


def _status_value(event: Event) -> str:
    return getattr(event.status, "value", event.status)


def _limited_events(db: Session, filters: EventFilters, limit: int) -> list[Event]:
    stmt = located_only(apply_filters(select(Event), filters, public=True))
    stmt = apply_sort(stmt, filters).limit(limit)
    return list(db.scalars(stmt).all())


def _status_rgba(status: str) -> list[int]:
    """Colour is a secondary cue only; the UI always shows the status label too."""
    return {
        "CONFIRMED": [80, 200, 120, 220],
        "PROBABLE": [120, 180, 230, 220],
        "DEVELOPING": [240, 190, 90, 220],
        "UNCONFIRMED": [180, 180, 190, 200],
        "DISPUTED": [235, 130, 60, 220],
        "RETRACTED": [200, 70, 70, 200],
    }.get(status, [180, 180, 190, 200])


@router.get("/geojson", summary="Published, located events as GeoJSON")
def geojson(
    db: Session = Depends(get_db),
    filters: EventFilters = Depends(event_filter_params),
    limit: int = Query(5000, ge=1, le=20000),
):
    events = _limited_events(db, filters, limit)
    features = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [e.longitude, e.latitude]},
            "properties": {
                "id": str(e.id),
                "title": e.title,
                "domain": e.domain,
                "status": _status_value(e),
                "confidence_score": e.confidence_score,
                # Always published alongside the point so no consumer can mistake
                # a coarse location for a precise one.
                "accuracy_radius_m": e.accuracy_radius_m,
                "geolocation_method": e.geolocation_method,
                "event_time": e.event_time.isoformat() if e.event_time else None,
                "is_synthetic": e.is_synthetic,
            },
        }
        for e in events
    ]
    return {
        "type": "FeatureCollection",
        "features": features,
        "properties": {
            "returned": len(features),
            "limit": limit,
            "notice": (
                "Reported public-source events. Status and confidence must be shown with each point."
            ),
        },
    }


@router.get("/events", summary="Compact viewport payload for the globe")
def viewport_events(
    db: Session = Depends(get_db),
    filters: EventFilters = Depends(event_filter_params),
    limit: int = Query(2000, ge=1, le=10000),
):
    """Minimal per-event fields, for fast viewport refreshes while panning."""
    events = _limited_events(db, filters, limit)
    return {
        "items": [
            {
                "id": str(e.id),
                "lat": e.latitude,
                "lon": e.longitude,
                "domain": e.domain,
                "status": _status_value(e),
                "confidence": e.confidence_score,
                "accuracy_radius_m": e.accuracy_radius_m,
                "event_time": e.event_time.isoformat() if e.event_time else None,
                "is_synthetic": e.is_synthetic,
            }
            for e in events
        ],
        "returned": len(events),
        "limit": limit,
    }


@router.get("/clusters", response_model=list[ClusterOut], summary="Server-side event clusters")
def clusters(
    db: Session = Depends(get_db),
    filters: EventFilters = Depends(event_filter_params),
    zoom: int = Query(3, ge=0, le=8),
    limit: int = Query(500, ge=1, le=2000),
):
    grid = _grid_for_zoom(zoom)
    matching_ids = located_only(apply_filters(select(Event.id), filters, public=True))

    events = Event.__table__
    stmt = (
        select(
            func.count().label("count"),
            # Average within the cell so the marker sits on the events it
            # represents, not on an arbitrary grid corner.
            func.avg(events.c.latitude).label("avg_lat"),
            func.avg(events.c.longitude).label("avg_lon"),
            func.max(events.c.confidence_score).label("max_confidence"),
            func.array_agg(func.distinct(events.c.domain)).label("domains"),
        )
        .select_from(events)
        .where(events.c.id.in_(matching_ids))
        .group_by(
            func.floor(events.c.latitude / grid),
            func.floor(events.c.longitude / grid),
        )
        .order_by(func.count().desc())
        .limit(limit)
    )

    rows = db.execute(stmt).all()
    return [
        ClusterOut(
            latitude=float(row.avg_lat),
            longitude=float(row.avg_lon),
            count=int(row.count),
            max_confidence=int(row.max_confidence or 0),
            domains=sorted(d for d in (row.domains or []) if d),
        )
        for row in rows
    ]


@router.get("/heatmap", summary="Binned event density")
def heatmap(
    db: Session = Depends(get_db),
    filters: EventFilters = Depends(event_filter_params),
    cell_degrees: float = Query(1.0, gt=0.05, le=20.0),
    metric: str = Query("count", pattern="^(count|confidence)$"),
):
    matching_ids = located_only(apply_filters(select(Event.id), filters, public=True))
    events = Event.__table__

    value = (
        func.count().label("value")
        if metric == "count"
        else func.avg(events.c.confidence_score).label("value")
    )

    stmt = (
        select(
            (func.floor(events.c.latitude / cell_degrees) * cell_degrees).label("lat"),
            (func.floor(events.c.longitude / cell_degrees) * cell_degrees).label("lon"),
            value,
        )
        .select_from(events)
        .where(events.c.id.in_(matching_ids))
        .group_by("lat", "lon")
        .limit(20000)
    )
    rows = db.execute(stmt).all()
    return {
        "metric": metric,
        "cell_degrees": cell_degrees,
        "cells": [
            {"lat": float(r.lat), "lon": float(r.lon), "value": float(r.value or 0)} for r in rows
        ],
    }


@router.get("/czml", summary="Cesium CZML document for time-dynamic playback")
def czml(
    db: Session = Depends(get_db),
    filters: EventFilters = Depends(event_filter_params),
    limit: int = Query(2000, ge=1, le=10000),
):
    settings = get_settings()
    events = _limited_events(db, filters, limit)

    document: list[dict] = [
        {
            "id": "document",
            "name": settings.app_name,
            "version": "1.0",
            "description": (
                "Public-source reported events. Point size does not indicate severity; "
                "the shaded circle is the reported location uncertainty."
            ),
        }
    ]

    for e in events:
        packet: dict = {
            "id": str(e.id),
            "name": e.title,
            "description": e.summary[:2000],
            "position": {"cartographicDegrees": [e.longitude, e.latitude, 0]},
            "point": {
                "pixelSize": 10,
                "color": {"rgba": _status_rgba(_status_value(e))},
                "outlineWidth": 1,
                "outlineColor": {"rgba": [255, 255, 255, 180]},
            },
            "properties": {
                "status": _status_value(e),
                "confidence_score": e.confidence_score,
                "accuracy_radius_m": e.accuracy_radius_m,
                "domain": e.domain,
                "is_synthetic": e.is_synthetic,
            },
        }
        if e.event_time:
            # Availability is what makes the timeline scrubber meaningful.
            packet["availability"] = f"{e.event_time.isoformat()}/9999-12-31T23:59:59Z"
        if e.accuracy_radius_m:
            packet["ellipse"] = {
                "semiMajorAxis": e.accuracy_radius_m,
                "semiMinorAxis": e.accuracy_radius_m,
                "material": {"solidColor": {"color": {"rgba": [255, 255, 255, 25]}}},
                "outline": True,
                "outlineColor": {"rgba": [255, 255, 255, 90]},
                "height": 0,
            }
        document.append(packet)

    return document
