"""Shared event filtering, used by every read endpoint.

Centralising the public-visibility rule matters for safety: /events, /geo/*,
exports and the live feed must apply exactly the same gate, so an event that is
withheld in one place can never leak through another.

Public visibility requires all of:
  * is_published        -- an analyst approved it (or AUTO_PUBLISH_ENABLED)
  * publish_after passed -- the safety publication delay has elapsed
  * status is not DRAFT
  * confidence >= PUBLIC_EVENT_MIN_CONFIDENCE
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from fastapi import HTTPException, Query
from geoalchemy2 import Geography
from sqlalchemy import Select, and_, func, or_, select

from app.config import get_settings
from app.models.core import Event, EventStatus, EventWeaponAssociation, WeaponSystem


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def public_visibility_clause():
    settings = get_settings()
    return and_(
        Event.is_published.is_(True),
        or_(Event.publish_after.is_(None), Event.publish_after <= utcnow()),
        Event.status != EventStatus.DRAFT,
        Event.confidence_score >= settings.public_event_min_confidence,
    )


@dataclass
class EventFilters:
    """Filter set shared by the list, geo and export endpoints."""

    status: str | None = None
    domain: str | None = None
    country: str | None = None
    min_confidence: int | None = None
    max_confidence: int | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    min_lat: float | None = None
    max_lat: float | None = None
    min_lon: float | None = None
    max_lon: float | None = None
    center_lat: float | None = None
    center_lon: float | None = None
    radius_km: float | None = None
    weapon_id: str | None = None
    weapon_category: str | None = None
    search: str | None = None
    include_synthetic: bool = True
    sort: str = "event_time_desc"


def event_filter_params(
    status: str | None = Query(None, description="Event status, e.g. CONFIRMED"),
    domain: str | None = Query(None, description="Event domain, e.g. airstrike"),
    country: str | None = Query(None, description="ISO 3166-1 alpha-2 country code"),
    min_confidence: int | None = Query(None, ge=0, le=100),
    max_confidence: int | None = Query(None, ge=0, le=100),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    min_lat: float | None = Query(None, ge=-90, le=90),
    max_lat: float | None = Query(None, ge=-90, le=90),
    min_lon: float | None = Query(None, ge=-180, le=180),
    max_lon: float | None = Query(None, ge=-180, le=180),
    center_lat: float | None = Query(None, ge=-90, le=90),
    center_lon: float | None = Query(None, ge=-180, le=180),
    radius_km: float | None = Query(None, gt=0, le=20_000),
    weapon_id: str | None = None,
    weapon_category: str | None = None,
    search: str | None = Query(None, max_length=200),
    include_synthetic: bool = True,
    sort: str = Query("event_time_desc", pattern="^(event_time|created_at|confidence)_(asc|desc)$"),
) -> EventFilters:
    return EventFilters(
        status=status,
        domain=domain,
        country=country,
        min_confidence=min_confidence,
        max_confidence=max_confidence,
        start_date=start_date,
        end_date=end_date,
        min_lat=min_lat,
        max_lat=max_lat,
        min_lon=min_lon,
        max_lon=max_lon,
        center_lat=center_lat,
        center_lon=center_lon,
        radius_km=radius_km,
        weapon_id=weapon_id,
        weapon_category=weapon_category,
        search=search,
        include_synthetic=include_synthetic,
        sort=sort,
    )


_SORT_COLUMNS = {
    "event_time": Event.event_time,
    "created_at": Event.created_at,
    "confidence": Event.confidence_score,
}


def apply_filters(stmt: Select, filters: EventFilters, *, public: bool = True) -> Select:
    from app.models.core import Country  # local import avoids a cycle at module load

    if public:
        stmt = stmt.where(public_visibility_clause())

    if filters.status:
        try:
            stmt = stmt.where(Event.status == EventStatus(filters.status))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid status value")
    if filters.domain:
        stmt = stmt.where(Event.domain == filters.domain)
    if filters.country:
        stmt = stmt.where(
            Event.country_id.in_(select(Country.id).where(Country.iso2 == filters.country.upper()))
        )
    if filters.min_confidence is not None:
        stmt = stmt.where(Event.confidence_score >= filters.min_confidence)
    if filters.max_confidence is not None:
        stmt = stmt.where(Event.confidence_score <= filters.max_confidence)
    if filters.start_date:
        stmt = stmt.where(Event.event_time >= filters.start_date)
    if filters.end_date:
        stmt = stmt.where(Event.event_time <= filters.end_date)

    if filters.min_lat is not None:
        stmt = stmt.where(Event.latitude >= filters.min_lat)
    if filters.max_lat is not None:
        stmt = stmt.where(Event.latitude <= filters.max_lat)
    if filters.min_lon is not None:
        stmt = stmt.where(Event.longitude >= filters.min_lon)
    if filters.max_lon is not None:
        stmt = stmt.where(Event.longitude <= filters.max_lon)

    if filters.radius_km is not None:
        if filters.center_lat is None or filters.center_lon is None:
            raise HTTPException(
                status_code=400, detail="radius_km requires both center_lat and center_lon"
            )
        # PostGIS geography distance in metres, using the GiST index on geom.
        stmt = stmt.where(
            func.ST_DWithin(
                func.cast(Event.geom, Geography),
                func.cast(
                    func.ST_SetSRID(func.ST_MakePoint(filters.center_lon, filters.center_lat), 4326),
                    Geography,
                ),
                filters.radius_km * 1000,
            )
        )

    if filters.weapon_id:
        stmt = stmt.where(
            Event.id.in_(
                select(EventWeaponAssociation.event_id).where(
                    EventWeaponAssociation.weapon_id == filters.weapon_id
                )
            )
        )
    if filters.weapon_category:
        stmt = stmt.where(
            Event.id.in_(
                select(EventWeaponAssociation.event_id)
                .join(WeaponSystem, WeaponSystem.id == EventWeaponAssociation.weapon_id)
                .where(WeaponSystem.category == filters.weapon_category)
            )
        )

    if filters.search:
        # Parameterised LIKE; the ORM escapes the value, never string-formatted SQL.
        pattern = f"%{filters.search}%"
        stmt = stmt.where(or_(Event.title.ilike(pattern), Event.summary.ilike(pattern)))

    if not filters.include_synthetic:
        stmt = stmt.where(Event.is_synthetic.is_(False))

    return stmt


def apply_sort(stmt: Select, filters: EventFilters) -> Select:
    field, direction = filters.sort.rsplit("_", 1)
    column = _SORT_COLUMNS[field]
    ordering = column.desc().nullslast() if direction == "desc" else column.asc().nullsfirst()
    # Tie-break on id so pagination is stable across pages.
    return stmt.order_by(ordering, Event.id)


def located_only(stmt: Select) -> Select:
    return stmt.where(Event.latitude.is_not(None), Event.longitude.is_not(None))
