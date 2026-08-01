"""Administration and verification API.

Design rules enforced here:

* No default admin account and no default password. The first admin is created
  once through /setup, which refuses to run a second time.
* Every state change writes an EventVersion snapshot naming the actor and the
  reason, so the audit trail survives corrections and retractions.
* Publication is an explicit human action. Approving sets is_published; the
  safety publication delay is applied on top and is never bypassed.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.auth import create_access_token, decode_access_token, hash_password, verify_password
from app.core.coarsening import coarsen_coordinates
from app.core.queries import EventFilters, apply_filters, apply_sort, event_filter_params
from app.core.status_machine import is_valid_transition
from app.database import get_db
from app.models.core import (
    CollectorCheckpoint,
    Event,
    EventCorrection,
    EventSource,
    EventStatus,
    EventVersion,
    EventWeaponAssociation,
    RawReport,
    SensitivityLevel,
    Source,
    User,
    WeaponSystem,
)
from app.schemas.schemas import (
    AdminLoginRequest,
    AdminSetupRequest,
    CorrectionRequest,
    EventListResponse,
    EventOut,
    LocationUpdateRequest,
    ManualEventRequest,
    PublicationDelayRequest,
    ReviewActionRequest,
    TokenResponse,
    WeaponAssociationRequest,
)
from app.ws_manager import manager

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

# Fields an analyst may correct through the API. Anything touching publication
# state or the audit trail itself is deliberately excluded.
CORRECTABLE_FIELDS = {"title", "summary", "domain"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def get_current_user(
    authorization: str | None = Header(default=None), db: Session = Depends(get_db)
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1]
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    try:
        user = db.get(User, UUID(payload["sub"]))
    except (ValueError, KeyError):
        raise HTTPException(status_code=401, detail="Invalid token subject")
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    return user


def _record_version(db: Session, event: Event, user: User, reason: str | None, action: str) -> None:
    """Append an immutable audit snapshot of the event as it was before the change."""
    version_count = (
        db.scalar(
            select(func.count()).select_from(EventVersion).where(EventVersion.event_id == event.id)
        )
        or 0
    )
    db.add(
        EventVersion(
            event_id=event.id,
            version_number=version_count + 1,
            snapshot={
                "action": action,
                "status": getattr(event.status, "value", event.status),
                "confidence_score": event.confidence_score,
                "is_published": event.is_published,
                "latitude": event.latitude,
                "longitude": event.longitude,
                "accuracy_radius_m": event.accuracy_radius_m,
                "title": event.title,
            },
            changed_by=user.email,
            change_reason=reason,
        )
    )


def _notify(event: Event, event_type: str) -> None:
    """Best-effort live push. Never blocks or fails an admin action."""
    payload = {
        "type": event_type,
        "event_id": str(event.id),
        "status": getattr(event.status, "value", event.status),
        "is_published": event.is_published,
    }
    try:
        asyncio.get_running_loop().create_task(manager.broadcast(payload))
    except RuntimeError:
        # No running loop (sync test client); the update is simply not pushed.
        pass


def _get_event(db: Session, event_id: UUID) -> Event:
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


def _transition(
    db: Session, event: Event, target: EventStatus, user: User, reason: str | None, action: str
) -> Event:
    if not is_valid_transition(event.status, target):
        current = getattr(event.status, "value", event.status)
        raise HTTPException(status_code=400, detail=f"Invalid transition {current} -> {target.value}")
    _record_version(db, event, user, reason, action)
    event.status = target
    return event


# --------------------------------------------------------------------------
# Setup and authentication
# --------------------------------------------------------------------------


@router.get("/setup/status")
def setup_status(db: Session = Depends(get_db)):
    count = db.scalar(select(func.count()).select_from(User)) or 0
    return {"needs_setup": count == 0}


@router.post("/setup", response_model=TokenResponse)
def setup(payload: AdminSetupRequest, db: Session = Depends(get_db)):
    count = db.scalar(select(func.count()).select_from(User)) or 0
    if count > 0:
        raise HTTPException(status_code=400, detail="Setup already completed")
    user = User(email=payload.email, password_hash=hash_password(payload.password), role="admin")
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=create_access_token(subject=str(user.id), role=user.role))


@router.post("/login", response_model=TokenResponse)
def login(payload: AdminLoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email))
    # One identical error for every failure mode, so this cannot be used to
    # enumerate which email addresses exist.
    if not user or not verify_password(payload.password, user.password_hash) or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return TokenResponse(access_token=create_access_token(subject=str(user.id), role=user.role))


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": str(user.id), "email": user.email, "role": user.role}


# --------------------------------------------------------------------------
# Review queue and event editing
# --------------------------------------------------------------------------


@router.get("/events", response_model=EventListResponse, summary="All events, including unpublished")
def admin_list_events(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    filters: EventFilters = Depends(event_filter_params),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    stmt = apply_filters(select(Event), filters, public=False)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(
        apply_sort(stmt, filters).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return EventListResponse(
        items=[EventOut.model_validate(e) for e in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/review-queue", response_model=list[EventOut])
def review_queue(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    limit: int = Query(100, ge=1, le=500),
):
    """Unpublished candidates awaiting a human decision, highest confidence first."""
    events = db.scalars(
        select(Event)
        .where(Event.is_published.is_(False))
        .where(Event.status.notin_([EventStatus.ARCHIVED, EventStatus.RETRACTED]))
        .order_by(Event.confidence_score.desc(), Event.created_at.desc())
        .limit(limit)
    ).all()
    return [EventOut.model_validate(e) for e in events]


@router.get("/events/{event_id}", response_model=EventOut)
def admin_get_event(
    event_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return EventOut.model_validate(_get_event(db, event_id))


@router.get("/events/{event_id}/raw-reports")
def admin_raw_reports(
    event_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    """Raw ingested material behind an event. Admin-only: excerpts are not republished."""
    reports = db.scalars(select(RawReport).where(RawReport.event_id == event_id)).all()
    return [
        {
            "id": str(r.id),
            "collector_name": r.collector_name,
            "title": r.title,
            "url": r.url,
            "published_at": r.published_at,
            "fetched_at": r.fetched_at,
            "relevance_label": r.relevance_label,
            "is_synthetic": r.is_synthetic,
        }
        for r in reports
    ]


@router.post("/events/{event_id}/approve", response_model=EventOut)
def approve_event(
    event_id: UUID,
    payload: ReviewActionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Approve and publish. The safety publication delay still applies on top."""
    event = _get_event(db, event_id)
    if payload.new_status:
        try:
            target = EventStatus(payload.new_status)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid status value")
    else:
        target = EventStatus.CONFIRMED

    _transition(db, event, target, user, payload.reason or "approved", "approve")
    event.is_published = True

    settings = get_settings()
    if event.sensitivity_level != SensitivityLevel.STANDARD and event.publish_after is None:
        event.publish_after = _now() + timedelta(minutes=settings.publication_delay_minutes)

    db.commit()
    db.refresh(event)
    _notify(event, "event.published")
    return EventOut.model_validate(event)


@router.post("/events/{event_id}/reject", response_model=EventOut)
def reject_event(
    event_id: UUID,
    payload: ReviewActionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    event = _get_event(db, event_id)
    _transition(db, event, EventStatus.ARCHIVED, user, payload.reason or "rejected", "reject")
    event.is_published = False
    db.commit()
    db.refresh(event)
    _notify(event, "event.rejected")
    return EventOut.model_validate(event)


@router.post("/events/{event_id}/retract", response_model=EventOut)
def retract_event(
    event_id: UUID,
    payload: ReviewActionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Retract an event. It stays publicly visible, clearly marked RETRACTED.

    Hiding a retracted event would erase the public record of the mistake,
    which is the opposite of what a correction policy is for.
    """
    event = _get_event(db, event_id)
    _transition(db, event, EventStatus.RETRACTED, user, payload.reason or "retracted", "retract")
    db.add(
        EventCorrection(
            event_id=event.id,
            field_name="status",
            old_value=getattr(event.status, "value", "published"),
            new_value="RETRACTED",
            reason=payload.reason or "Retracted by reviewer",
            corrected_by=user.email,
        )
    )
    db.commit()
    db.refresh(event)
    _notify(event, "event.retracted")
    return EventOut.model_validate(event)


@router.post("/events/{event_id}/status", response_model=EventOut)
def change_status(
    event_id: UUID,
    payload: ReviewActionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not payload.new_status:
        raise HTTPException(status_code=400, detail="new_status is required")
    try:
        target = EventStatus(payload.new_status)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid status value")
    event = _get_event(db, event_id)
    _transition(db, event, target, user, payload.reason, "status_change")
    db.commit()
    db.refresh(event)
    _notify(event, "event.updated")
    return EventOut.model_validate(event)


@router.post("/events/{event_id}/unpublish", response_model=EventOut)
def unpublish_event(
    event_id: UUID,
    payload: ReviewActionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    event = _get_event(db, event_id)
    _record_version(db, event, user, payload.reason, "unpublish")
    event.is_published = False
    db.commit()
    db.refresh(event)
    _notify(event, "event.unpublished")
    return EventOut.model_validate(event)


@router.post("/events/{event_id}/correct", response_model=EventOut)
def correct_event(
    event_id: UUID,
    payload: CorrectionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Apply a correction and record it in the permanent public correction log."""
    if payload.field_name not in CORRECTABLE_FIELDS:
        raise HTTPException(
            status_code=400, detail=f"Field not correctable. Allowed: {sorted(CORRECTABLE_FIELDS)}"
        )
    event = _get_event(db, event_id)
    old_value = str(getattr(event, payload.field_name))

    _record_version(db, event, user, payload.reason, "correct")
    setattr(event, payload.field_name, payload.new_value)
    db.add(
        EventCorrection(
            event_id=event.id,
            field_name=payload.field_name,
            old_value=old_value,
            new_value=payload.new_value,
            reason=payload.reason,
            corrected_by=user.email,
        )
    )
    db.commit()
    db.refresh(event)
    _notify(event, "event.corrected")
    return EventOut.model_validate(event)


@router.post("/events/{event_id}/location", response_model=EventOut)
def update_location(
    event_id: UUID,
    payload: LocationUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Set an analyst-verified location and its honest uncertainty radius."""
    event = _get_event(db, event_id)
    old = f"{event.latitude},{event.longitude} r={event.accuracy_radius_m}"

    latitude, longitude = payload.latitude, payload.longitude
    radius = payload.accuracy_radius_m

    settings = get_settings()
    if event.sensitivity_level != SensitivityLevel.STANDARD:
        # An analyst cannot hand-place a sensitive event more precisely than policy allows.
        coarse = coarsen_coordinates(
            latitude,
            longitude,
            event.sensitivity_level,
            sensitive_radius_m=settings.sensitive_coarsen_radius_m,
            restricted_radius_m=settings.restricted_coarsen_radius_m,
        )
        latitude, longitude = coarse.latitude, coarse.longitude
        radius = max(radius, coarse.accuracy_radius_m)

    _record_version(db, event, user, payload.reason, "location_change")
    event.latitude = latitude
    event.longitude = longitude
    event.accuracy_radius_m = radius
    event.geolocation_method = "analyst_placed"
    event.geom = f"SRID=4326;POINT({longitude} {latitude})"

    db.add(
        EventCorrection(
            event_id=event.id,
            field_name="location",
            old_value=old,
            new_value=f"{latitude},{longitude} r={radius}",
            reason=payload.reason,
            corrected_by=user.email,
        )
    )
    db.commit()
    db.refresh(event)
    _notify(event, "event.updated")
    return EventOut.model_validate(event)


@router.post("/events/{event_id}/publication-delay", response_model=EventOut)
def set_publication_delay(
    event_id: UUID,
    payload: PublicationDelayRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    event = _get_event(db, event_id)
    _record_version(db, event, user, payload.reason, "publication_delay")
    event.publish_after = _now() + timedelta(minutes=payload.delay_minutes)
    db.commit()
    db.refresh(event)
    return EventOut.model_validate(event)


@router.post("/events/{event_id}/weapons")
def associate_weapon(
    event_id: UUID,
    payload: WeaponAssociationRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    event = _get_event(db, event_id)
    weapon = db.get(WeaponSystem, payload.weapon_id)
    if not weapon:
        raise HTTPException(status_code=404, detail="Weapon system not found")

    existing = db.scalar(
        select(EventWeaponAssociation).where(
            EventWeaponAssociation.event_id == event.id,
            EventWeaponAssociation.weapon_id == payload.weapon_id,
        )
    )
    if existing:
        raise HTTPException(status_code=409, detail="Weapon already associated with this event")

    db.add(
        EventWeaponAssociation(
            event_id=event.id,
            weapon_id=payload.weapon_id,
            mention_text=payload.mention_text or weapon.name,
            # The schema caps this below 1.0: an association is always a candidate.
            confidence=payload.confidence,
        )
    )
    _record_version(db, event, user, f"associated weapon {weapon.name}", "weapon_association")
    db.commit()
    return {"status": "associated", "weapon": weapon.name, "confidence": payload.confidence}


@router.delete("/events/{event_id}/weapons/{association_id}")
def remove_weapon_association(
    event_id: UUID,
    association_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    association = db.get(EventWeaponAssociation, association_id)
    if not association or association.event_id != event_id:
        raise HTTPException(status_code=404, detail="Association not found")
    event = _get_event(db, event_id)
    _record_version(db, event, user, "removed weapon association", "weapon_disassociation")
    db.delete(association)
    db.commit()
    return {"status": "removed"}


@router.post("/events", response_model=EventOut, status_code=201)
def create_manual_event(
    payload: ManualEventRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Analyst-entered event. Created unpublished; it still requires approval."""
    event = Event(
        title=payload.title,
        summary=payload.summary,
        domain=payload.domain,
        status=EventStatus.UNCONFIRMED,
        event_time=payload.event_time or _now(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        accuracy_radius_m=payload.accuracy_radius_m,
        geolocation_method="analyst_placed" if payload.latitude is not None else "none",
        is_synthetic=payload.is_synthetic,
        is_published=False,
        confidence_breakdown={"explanation": ["Manually created by an analyst; not yet scored."]},
    )
    if payload.latitude is not None and payload.longitude is not None:
        event.geom = f"SRID=4326;POINT({payload.longitude} {payload.latitude})"
    db.add(event)
    db.flush()

    for url in payload.source_urls:
        db.add(EventSource(event_id=event.id, url=url))

    _record_version(db, event, user, "manual creation", "create")
    db.commit()
    db.refresh(event)
    return EventOut.model_validate(event)


# --------------------------------------------------------------------------
# Collectors, sources and audit
# --------------------------------------------------------------------------


@router.get("/collectors")
def admin_collectors(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    checkpoints = db.scalars(select(CollectorCheckpoint)).all()
    return [
        {
            "collector_name": c.collector_name,
            "source_type": c.source_type,
            "health_status": c.health_status,
            "last_success_at": c.last_success_at,
            "last_attempt_at": c.last_attempt_at,
            "last_error": c.last_error,
            "items_collected_total": c.items_collected_total,
            "checkpoint_data": c.checkpoint_data,
        }
        for c in checkpoints
    ]


@router.post("/collectors/{collector_name}/reset-checkpoint")
def reset_collector_checkpoint(
    collector_name: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    """Clear a stuck checkpoint so the collector re-reads from its source."""
    checkpoint = db.scalar(
        select(CollectorCheckpoint).where(CollectorCheckpoint.collector_name == collector_name)
    )
    if not checkpoint:
        raise HTTPException(status_code=404, detail="Collector has never run")
    checkpoint.checkpoint_data = {}
    checkpoint.last_error = None
    db.commit()
    return {"status": "checkpoint_reset", "collector": collector_name}


@router.get("/sources")
def admin_sources(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    sources = db.scalars(select(Source).order_by(Source.name)).all()
    return [
        {
            "id": str(s.id),
            "name": s.name,
            "source_type": s.source_type,
            "url": s.url,
            "reliability_tier": s.reliability_tier,
            "is_active": s.is_active,
        }
        for s in sources
    ]


@router.post("/sources/{source_id}/toggle")
def toggle_source(
    source_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    source.is_active = not source.is_active
    db.commit()
    return {"id": str(source.id), "name": source.name, "is_active": source.is_active}


@router.get("/audit-log")
def audit_log(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    limit: int = Query(200, ge=1, le=1000),
):
    """Chronological record of every reviewer action across all events."""
    versions = db.scalars(
        select(EventVersion).order_by(EventVersion.created_at.desc()).limit(limit)
    ).all()
    return [
        {
            "event_id": str(v.event_id),
            "version_number": v.version_number,
            "action": (v.snapshot or {}).get("action"),
            "changed_by": v.changed_by,
            "change_reason": v.change_reason,
            "created_at": v.created_at,
            "snapshot": v.snapshot,
        }
        for v in versions
    ]
