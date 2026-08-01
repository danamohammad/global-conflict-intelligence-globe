"""Pipeline orchestrator: raw_reports -> event candidates.

Runs stages 1-8 in order for every unprocessed report:

  1. preprocess   (text_utils)
  2. relevance    (classify)
  3. extraction   (extract)
  4. domain       (classify)
  5. geolocation  (geolocate)
  6. weapons      (weapon_match)
  7. clustering   (cluster)
  8. confidence   (app.core.confidence)

Events are always created as UNCONFIRMED. Nothing in this module promotes an
event to CONFIRMED -- that is a human review action in the admin dashboard.
Sensitive locations are coarsened and delayed before they can ever be served
by a public endpoint.
"""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.coarsening import coarsen_coordinates
from app.core.confidence import ConfidenceInputs, compute_confidence
from app.models.core import (
    Event,
    EventSource,
    EventStatus,
    EventWeaponAssociation,
    RawReport,
    SensitivityLevel,
    WeaponSystem,
    Country,
)

from classify import POSSIBLY_RELEVANT, RELEVANT, classify_domain, classify_relevance
from cluster import ClusterCandidate, find_cluster_match
from app.core.extract import extract_claims
from geolocate import geolocate
from app.core.source_independence import ReportRef, analyze_independence
from app.core.text_utils import normalize_text, sanitize_html
from weapon_match import match_weapons

logger = logging.getLogger("gcig.processing")

# Collector source types that may carry live platform positions. Anything from
# these is treated as sensitive: coarsened and delayed before publication.
SENSITIVE_COLLECTORS = {"aviation", "ais"}

BATCH_SIZE = int(os.environ.get("PROCESSING_BATCH_SIZE", "200"))
# How far back to look for an existing event to cluster into.
CANDIDATE_LOOKBACK_HOURS = 48


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _publication_delay_minutes() -> int:
    return int(os.environ.get("PUBLICATION_DELAY_MINUTES", "60"))


def _load_weapon_catalog(db: Session) -> list[dict]:
    catalog = []
    for weapon in db.scalars(select(WeaponSystem)).all():
        catalog.append(
            {
                "id": str(weapon.id),
                "name": weapon.name,
                "category": weapon.category,
                "aliases": [a.alias for a in weapon.aliases],
            }
        )
    return catalog


def _country_id_for_iso2(db: Session, iso2: str | None):
    if not iso2:
        return None
    country = db.scalar(select(Country).filter(Country.iso2 == iso2))
    return country.id if country else None


def _derive_penalties(extraction, independence, relevance_label: str) -> list[str]:
    """Translate extracted signals into named penalties from the published catalogue."""
    penalties: list[str] = []
    if independence.independent_family_count <= 1:
        penalties.append("single_source_family")
    if independence.total_reports > independence.independent_family_count:
        penalties.append("circular_reporting")
    if extraction.has_anonymous_source and independence.independent_family_count <= 1:
        penalties.append("single_anonymous_source")
    if len(extraction.hedging_terms) >= 2:
        penalties.append("heavy_hedging")
    if extraction.denial_terms:
        penalties.append("denial_present")
    if extraction.retraction_terms:
        penalties.append("retracted_source")
    if extraction.casualty_claims and not extraction.attributions:
        penalties.append("unsupported_casualty_figures")
    if relevance_label == POSSIBLY_RELEVANT:
        penalties.append("heavy_hedging")
    return sorted(set(penalties))


def _candidate_events(db: Session, domain: str, since: datetime) -> list[ClusterCandidate]:
    rows = db.scalars(
        select(Event)
        .filter(Event.created_at >= since)
        .filter(Event.status.notin_([EventStatus.RETRACTED, EventStatus.ARCHIVED]))
    ).all()
    return [
        ClusterCandidate(
            event_id=str(e.id),
            domain=e.domain,
            event_time=_as_utc(e.event_time),
            latitude=e.latitude,
            longitude=e.longitude,
            accuracy_radius_m=e.accuracy_radius_m or 0,
            text=f"{e.title} {e.summary}",
        )
        for e in rows
    ]


def _apply_location(event: Event, geo, sensitivity: SensitivityLevel) -> None:
    """Write coordinates, coarsening first when the event is sensitive."""
    if not geo.located:
        event.latitude = None
        event.longitude = None
        event.accuracy_radius_m = 0
        event.geolocation_method = "none"
        return

    latitude, longitude, radius = geo.latitude, geo.longitude, geo.accuracy_radius_m
    if sensitivity != SensitivityLevel.STANDARD:
        coarse = coarsen_coordinates(
            latitude,
            longitude,
            sensitivity,
            sensitive_radius_m=int(os.environ.get("SENSITIVE_COARSEN_RADIUS_M", "5000")),
            restricted_radius_m=int(os.environ.get("RESTRICTED_COARSEN_RADIUS_M", "25000")),
        )
        latitude, longitude = coarse.latitude, coarse.longitude
        # Never claim better precision than the coarsening actually leaves.
        radius = max(radius, coarse.accuracy_radius_m)

    event.latitude = latitude
    event.longitude = longitude
    event.accuracy_radius_m = int(radius)
    event.geolocation_method = geo.method
    if latitude is not None and longitude is not None:
        event.geom = f"SRID=4326;POINT({longitude} {latitude})"


def _recompute_confidence(db: Session, event: Event, extraction, relevance_label: str) -> None:
    reports = db.scalars(select(RawReport).filter(RawReport.event_id == event.id)).all()
    refs = [
        ReportRef(id=str(r.id), url=r.url, title=r.title, body=r.body)
        for r in reports
    ]
    independence = analyze_independence(refs)

    result = compute_confidence(
        ConfidenceInputs(
            distinct_source_count=len(refs),
            independent_family_count=independence.independent_family_count,
            geolocation_method=event.geolocation_method or "none",
            report_timestamps=[t for t in (_as_utc(r.published_at) for r in reports) if t],
            penalties=_derive_penalties(extraction, independence, relevance_label),
        )
    )
    event.confidence_score = result.score
    breakdown = dict(result.breakdown)
    breakdown["source_independence"] = {
        "total_reports": independence.total_reports,
        "independent_family_count": independence.independent_family_count,
        "publisher_hosts": independence.hosts,
        "relationships": [
            {
                "from": rel.from_report_id,
                "to": rel.to_report_id,
                "relationship": rel.relationship,
                "similarity": rel.similarity,
            }
            for rel in independence.relationships
        ],
    }
    event.confidence_breakdown = breakdown


def process_report(db: Session, report: RawReport, catalog: list[dict]) -> Event | None:
    """Run one raw report through the pipeline. Returns the event it landed on."""
    title = sanitize_html(report.title)
    body = sanitize_html(report.body)
    metadata = report.raw_metadata or {}

    relevance = classify_relevance(title, body, report.url)
    report.relevance_label = relevance.label
    if relevance.label not in (RELEVANT, POSSIBLY_RELEVANT):
        report.processed = True
        db.commit()
        return None

    extraction = extract_claims(title, body)
    domain_result = classify_domain(title, body, hint=metadata.get("domain_hint"))
    geo = geolocate(title, body, place_hint=metadata.get("place_hint"))

    sensitivity = (
        SensitivityLevel.RESTRICTED
        if report.collector_name in SENSITIVE_COLLECTORS
        else SensitivityLevel.STANDARD
    )

    event_time = _as_utc(report.published_at) or _as_utc(report.fetched_at) or _now()
    text = f"{title} {body}"

    match = find_cluster_match(
        domain=domain_result.domain,
        event_time=event_time,
        latitude=geo.latitude,
        longitude=geo.longitude,
        accuracy_radius_m=geo.accuracy_radius_m,
        text=text,
        candidates=_candidate_events(
            db, domain_result.domain, _now() - timedelta(hours=CANDIDATE_LOOKBACK_HOURS)
        ),
    )

    created = False
    if match:
        event = db.get(Event, match.event_id)
    else:
        event = None

    if event is None:
        created = True
        event = Event(
            title=(normalize_text(title) or "Untitled report")[:500],
            summary=(normalize_text(body) or normalize_text(title))[:4000],
            domain=domain_result.domain,
            status=EventStatus.UNCONFIRMED,
            event_time=event_time,
            sensitivity_level=sensitivity,
            is_synthetic=bool(report.is_synthetic),
            country_id=_country_id_for_iso2(db, geo.country_iso2),
        )
        _apply_location(event, geo, sensitivity)
        if sensitivity != SensitivityLevel.STANDARD:
            event.publish_after = _now() + timedelta(minutes=_publication_delay_minutes())
        db.add(event)
        db.flush()
    else:
        # Corroborating report: only improve the location, never degrade it.
        if geo.located and (
            event.latitude is None or geo.accuracy_radius_m < (event.accuracy_radius_m or 10**9)
        ):
            _apply_location(event, geo, event.sensitivity_level)
        if event.is_synthetic and not report.is_synthetic:
            event.is_synthetic = False

    report.event_id = event.id
    report.processed = True

    existing_source = db.scalar(
        select(EventSource).filter(
            EventSource.event_id == event.id, EventSource.raw_report_id == report.id
        )
    )
    if not existing_source:
        db.add(
            EventSource(
                event_id=event.id,
                raw_report_id=report.id,
                source_id=report.source_id,
                url=report.url,
            )
        )

    for candidate in match_weapons(title, body, catalog, hints=metadata.get("weapon_hints")):
        already = db.scalar(
            select(EventWeaponAssociation).filter(
                EventWeaponAssociation.event_id == event.id,
                EventWeaponAssociation.weapon_id == candidate.weapon_id,
            )
        )
        if already:
            continue
        db.add(
            EventWeaponAssociation(
                event_id=event.id,
                weapon_id=candidate.weapon_id,
                mention_text=candidate.mention_text,
                confidence=candidate.confidence,
            )
        )

    db.flush()
    _recompute_confidence(db, event, extraction, relevance.label)
    db.commit()

    logger.info(
        json.dumps(
            {
                "stage": "process_report",
                "report_id": str(report.id),
                "event_id": str(event.id),
                "created_event": created,
                "relevance": relevance.label,
                "domain": domain_result.domain,
                "geolocation_method": event.geolocation_method,
                "confidence": event.confidence_score,
            }
        )
    )
    return event


def run_once(db: Session) -> dict:
    """Process one batch of unprocessed reports. Returns a summary for the caller."""
    catalog = _load_weapon_catalog(db)
    reports = db.scalars(
        select(RawReport)
        .filter(RawReport.processed.is_(False))
        .order_by(RawReport.fetched_at)
        .limit(BATCH_SIZE)
    ).all()

    touched_events: set[str] = set()
    skipped = 0
    for report in reports:
        try:
            event = process_report(db, report, catalog)
        except Exception:  # noqa: BLE001 - one bad report must not stop the batch
            db.rollback()
            logger.exception("Failed to process report %s", report.id)
            continue
        if event is None:
            skipped += 1
        else:
            touched_events.add(str(event.id))

    return {
        "reports_processed": len(reports),
        "events_touched": sorted(touched_events),
        "reports_skipped_not_relevant": skipped,
    }
