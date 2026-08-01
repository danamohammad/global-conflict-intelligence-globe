"""Data export.

Every export carries the fields a consumer needs to avoid over-reading the
data: status, confidence, accuracy radius, geolocation method, the synthetic
flag and a licence/attribution line. Exports never include analyst notes or
unpublished events.
"""
from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse, StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.queries import EventFilters, apply_filters, apply_sort, event_filter_params
from app.database import get_db
from app.models.core import Event

router = APIRouter(prefix="/api/v1/export", tags=["export"])

ATTRIBUTION = (
    "Global Conflict Intelligence Globe. Public-source reported events. "
    "'status' and 'confidence_score' must be preserved when redistributing: a reported "
    "claim is not a confirmed fact. 'accuracy_radius_m' is the location uncertainty."
)

CSV_COLUMNS = [
    "id",
    "title",
    "summary",
    "domain",
    "status",
    "confidence_score",
    "event_time",
    "created_at",
    "latitude",
    "longitude",
    "accuracy_radius_m",
    "geolocation_method",
    "sensitivity_level",
    "is_synthetic",
]


def _rows(db: Session, filters: EventFilters, limit: int) -> list[Event]:
    stmt = apply_filters(select(Event), filters, public=True)
    stmt = apply_sort(stmt, filters).limit(limit)
    return list(db.scalars(stmt).all())


def _enum(value) -> str:
    return getattr(value, "value", value)


def _record(event: Event) -> dict:
    return {
        "id": str(event.id),
        "title": event.title,
        "summary": event.summary,
        "domain": event.domain,
        "status": _enum(event.status),
        "confidence_score": event.confidence_score,
        "event_time": event.event_time.isoformat() if event.event_time else None,
        "created_at": event.created_at.isoformat() if event.created_at else None,
        "latitude": event.latitude,
        "longitude": event.longitude,
        "accuracy_radius_m": event.accuracy_radius_m,
        "geolocation_method": event.geolocation_method,
        "sensitivity_level": _enum(event.sensitivity_level),
        "is_synthetic": event.is_synthetic,
    }


def _limit(requested: int) -> int:
    return min(requested, get_settings().max_export_rows)


@router.get("/json", summary="Export matching events as JSON")
def export_json(
    db: Session = Depends(get_db),
    filters: EventFilters = Depends(event_filter_params),
    limit: int = Query(1000, ge=1),
):
    events = _rows(db, filters, _limit(limit))
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "attribution": ATTRIBUTION,
        "count": len(events),
        "events": [_record(e) for e in events],
    }


@router.get("/geojson", summary="Export matching events as GeoJSON")
def export_geojson(
    db: Session = Depends(get_db),
    filters: EventFilters = Depends(event_filter_params),
    limit: int = Query(1000, ge=1),
):
    events = [e for e in _rows(db, filters, _limit(limit)) if e.latitude is not None]
    return {
        "type": "FeatureCollection",
        "attribution": ATTRIBUTION,
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [e.longitude, e.latitude]},
                "properties": _record(e),
            }
            for e in events
        ],
    }


@router.get("/csv", summary="Export matching events as CSV")
def export_csv(
    db: Session = Depends(get_db),
    filters: EventFilters = Depends(event_filter_params),
    limit: int = Query(1000, ge=1),
):
    events = _rows(db, filters, _limit(limit))

    buffer = io.StringIO()
    buffer.write(f"# {ATTRIBUTION}\n")
    writer = csv.DictWriter(buffer, fieldnames=CSV_COLUMNS, extrasaction="ignore")
    writer.writeheader()
    for event in events:
        writer.writerow(_record(event))
    buffer.seek(0)

    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="events.csv"'},
    )


@router.get("/kml", response_class=PlainTextResponse, summary="Export matching events as KML")
def export_kml(
    db: Session = Depends(get_db),
    filters: EventFilters = Depends(event_filter_params),
    limit: int = Query(1000, ge=1),
):
    from xml.sax.saxutils import escape

    events = [e for e in _rows(db, filters, _limit(limit)) if e.latitude is not None]

    placemarks = []
    for e in events:
        record = _record(e)
        description = (
            f"Status: {record['status']} | Confidence: {record['confidence_score']}/100 | "
            f"Location accuracy radius: {record['accuracy_radius_m']} m "
            f"({record['geolocation_method']})"
        )
        placemarks.append(
            "<Placemark>"
            f"<name>{escape(e.title)}</name>"
            f"<description>{escape(description)}</description>"
            f"<Point><coordinates>{e.longitude},{e.latitude},0</coordinates></Point>"
            "</Placemark>"
        )

    document = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
        f"<name>Global Conflict Intelligence Globe export</name>"
        f"<description>{escape(ATTRIBUTION)}</description>"
        + "".join(placemarks)
        + "</Document></kml>"
    )
    return PlainTextResponse(
        content=document,
        media_type="application/vnd.google-earth.kml+xml",
        headers={"Content-Disposition": 'attachment; filename="events.kml"'},
    )


@router.get("/event/{event_id}/report", response_class=PlainTextResponse, summary="Printable event report")
def export_event_report(event_id: str, db: Session = Depends(get_db)):
    """A single-event, human-readable dossier including its confidence explanation."""
    from uuid import UUID

    from app.routers.events import _get_public_event

    event = _get_public_event(db, UUID(event_id))
    breakdown = event.confidence_breakdown or {}

    lines = [
        "GLOBAL CONFLICT INTELLIGENCE GLOBE - EVENT REPORT",
        "=" * 60,
        f"Title:            {event.title}",
        f"Status:           {_enum(event.status)}",
        f"Confidence:       {event.confidence_score}/100",
        f"Domain:           {event.domain}",
        f"Event time (UTC): {event.event_time.isoformat() if event.event_time else 'unknown'}",
        f"Location:         {event.latitude}, {event.longitude}"
        if event.latitude is not None
        else "Location:         not established",
        f"Accuracy radius:  {event.accuracy_radius_m} m ({event.geolocation_method})",
        f"Sensitivity:      {_enum(event.sensitivity_level)}",
        f"Synthetic:        {'YES - TEST FIXTURE, NOT REAL' if event.is_synthetic else 'no'}",
        "",
        "SUMMARY",
        "-" * 60,
        event.summary,
        "",
        "CONFIDENCE EXPLANATION",
        "-" * 60,
        *breakdown.get("explanation", ["No explanation recorded."]),
        "",
        "SOURCE INDEPENDENCE",
        "-" * 60,
        json.dumps(breakdown.get("source_independence", {}), indent=2),
        "",
        ATTRIBUTION,
    ]
    return "\n".join(lines)
