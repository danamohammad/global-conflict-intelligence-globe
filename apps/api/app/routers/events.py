"""Public event endpoints.

Every read here goes through app.core.queries so the public-visibility gate
(approved + delay elapsed + not draft + above the confidence floor) is applied
identically across list, detail and sub-resource routes.
"""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.extract import extract_claims
from app.core.queries import EventFilters, apply_filters, apply_sort, event_filter_params
from app.core.source_independence import ReportRef, analyze_independence, registrable_host
from app.database import get_db
from app.models.core import (
    Event,
    EventCorrection,
    EventSource,
    EventVersion,
    EventWeaponAssociation,
    RawReport,
    WeaponSystem,
)
from app.schemas.schemas import (
    CorrectionOut,
    EventClaimOut,
    EventListResponse,
    EventOut,
    EventVersionOut,
    EventWeaponOut,
    SourceGraphEdge,
    SourceGraphNode,
    SourceGraphOut,
    SourceOut,
)

router = APIRouter(prefix="/api/v1/events", tags=["events"])


def _get_public_event(db: Session, event_id: UUID) -> Event:
    """Load an event only if it passes the public-visibility gate."""
    stmt = apply_filters(select(Event).where(Event.id == event_id), EventFilters(), public=True)
    event = db.scalar(stmt)
    if not event:
        # Deliberately indistinguishable from a genuinely missing event: whether
        # an unpublished event exists is not public information.
        raise HTTPException(status_code=404, detail="Event not found")
    return event


def _identification_status(confidence: float) -> str:
    if confidence >= 0.8:
        return "TYPE_REPORTED"
    if confidence >= 0.55:
        return "TYPE_SUSPECTED"
    return "FAMILY_SUSPECTED"


@router.get("", response_model=EventListResponse, summary="List published events")
def list_events(
    db: Session = Depends(get_db),
    filters: EventFilters = Depends(event_filter_params),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1),
):
    settings = get_settings()
    page_size = min(page_size, settings.max_page_size)

    stmt = apply_filters(select(Event), filters, public=True)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

    stmt = apply_sort(stmt, filters).offset((page - 1) * page_size).limit(page_size)
    items = db.scalars(stmt).all()

    return EventListResponse(
        items=[EventOut.model_validate(e) for e in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{event_id}", response_model=EventOut)
def get_event(event_id: UUID, db: Session = Depends(get_db)):
    return EventOut.model_validate(_get_public_event(db, event_id))


@router.get("/{event_id}/sources", response_model=list[SourceOut])
def get_event_sources(event_id: UUID, db: Session = Depends(get_db)):
    _get_public_event(db, event_id)
    sources = db.scalars(select(EventSource).where(EventSource.event_id == event_id)).all()
    return [SourceOut.model_validate(s) for s in sources]


@router.get(
    "/{event_id}/source-graph",
    response_model=SourceGraphOut,
    summary="Independent source families behind this event",
)
def get_event_source_graph(event_id: UUID, db: Session = Depends(get_db)):
    """Shows which reports are original and which are copies of one another.

    The confidence score counts the families here, not the raw report count.
    """
    _get_public_event(db, event_id)
    reports = db.scalars(select(RawReport).where(RawReport.event_id == event_id)).all()
    result = analyze_independence(
        [ReportRef(id=str(r.id), url=r.url, title=r.title, body=r.body) for r in reports]
    )
    return SourceGraphOut(
        total_reports=result.total_reports,
        independent_family_count=result.independent_family_count,
        nodes=[
            SourceGraphNode(
                report_id=str(r.id),
                url=r.url,
                publisher_host=registrable_host(r.url),
                title=r.title,
            )
            for r in reports
        ],
        edges=[
            SourceGraphEdge(
                from_report_id=rel.from_report_id,
                to_report_id=rel.to_report_id,
                relationship=rel.relationship,
                similarity=rel.similarity,
            )
            for rel in result.relationships
        ],
    )


@router.get(
    "/{event_id}/weapons",
    response_model=list[EventWeaponOut],
    summary="Candidate weapon identifications (never confirmations)",
)
def get_event_weapons(event_id: UUID, db: Session = Depends(get_db)):
    _get_public_event(db, event_id)
    rows = db.execute(
        select(EventWeaponAssociation, WeaponSystem)
        .join(WeaponSystem, WeaponSystem.id == EventWeaponAssociation.weapon_id)
        .where(EventWeaponAssociation.event_id == event_id)
        .order_by(EventWeaponAssociation.confidence.desc())
    ).all()
    return [
        EventWeaponOut(
            association_id=assoc.id,
            weapon_id=weapon.id,
            name=weapon.name,
            category=weapon.category,
            mention_text=assoc.mention_text,
            confidence=assoc.confidence,
            identification_status=_identification_status(assoc.confidence),
            source_citation=weapon.source_citation,
        )
        for assoc, weapon in rows
    ]


@router.get(
    "/{event_id}/claims",
    response_model=list[EventClaimOut],
    summary="Claims as stated by each report, with attribution preserved",
)
def get_event_claims(event_id: UUID, db: Session = Depends(get_db)):
    _get_public_event(db, event_id)
    reports = db.scalars(select(RawReport).where(RawReport.event_id == event_id)).all()

    claims: list[EventClaimOut] = []
    for report in reports:
        extraction = extract_claims(report.title, report.body)
        attributed_to = extraction.attributions[0] if extraction.attributions else None

        def claim(claim_type: str, text: str) -> EventClaimOut:
            return EventClaimOut(
                report_id=report.id,
                claim_type=claim_type,
                attributed_to=attributed_to,
                text=text,
                url=report.url,
                published_at=report.published_at,
            )

        claims.extend(claim("CASUALTY_CLAIM", c.phrase) for c in extraction.casualty_claims)
        claims.extend(claim("DAMAGE_CLAIM", t) for t in extraction.damage_terms)
        claims.extend(claim("DENIAL", t) for t in extraction.denial_terms)
        claims.extend(claim("RETRACTION_LANGUAGE", t) for t in extraction.retraction_terms)

    return claims


@router.get(
    "/{event_id}/evidence",
    summary="Evidence summary: what supports and what contradicts this event",
)
def get_event_evidence(event_id: UUID, db: Session = Depends(get_db)):
    event = _get_public_event(db, event_id)
    reports = db.scalars(select(RawReport).where(RawReport.event_id == event_id)).all()

    supporting, contradicting = [], []
    for report in reports:
        extraction = extract_claims(report.title, report.body)
        entry = {"report_id": str(report.id), "url": report.url, "title": report.title}
        if extraction.denial_terms or extraction.retraction_terms:
            contradicting.append(
                {**entry, "signals": extraction.denial_terms + extraction.retraction_terms}
            )
        else:
            supporting.append({**entry, "hedging": extraction.hedging_terms})

    breakdown = event.confidence_breakdown or {}
    return {
        "event_id": str(event.id),
        "supporting": supporting,
        "contradicting": contradicting,
        "confidence_score": event.confidence_score,
        "confidence_explanation": breakdown.get("explanation", []),
        "penalties_applied": breakdown.get("penalties", []),
        "location_accuracy_radius_m": event.accuracy_radius_m,
        "geolocation_method": event.geolocation_method,
        # The MVP stores media metadata only, never media files. See docs/source-policy.md.
        "media_evidence": [],
    }


@router.get("/{event_id}/corrections", response_model=list[CorrectionOut])
def get_event_corrections(event_id: UUID, db: Session = Depends(get_db)):
    # Corrections stay public even after retraction: the audit trail is the point.
    _get_public_event(db, event_id)
    corrections = db.scalars(
        select(EventCorrection)
        .where(EventCorrection.event_id == event_id)
        .order_by(EventCorrection.created_at)
    ).all()
    return [CorrectionOut.model_validate(c) for c in corrections]


@router.get("/{event_id}/history", response_model=list[EventVersionOut])
def get_event_history(event_id: UUID, db: Session = Depends(get_db)):
    _get_public_event(db, event_id)
    versions = db.scalars(
        select(EventVersion)
        .where(EventVersion.event_id == event_id)
        .order_by(EventVersion.version_number)
    ).all()
    return [EventVersionOut.model_validate(v) for v in versions]
