"""Raw report -> event candidate, end to end against a real database."""
from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models.core import Event, EventStatus, RawReport

from constants import TEST_MARKER

pytest.importorskip("pipeline", reason="processing worker modules not on sys.path")

from pipeline import run_once  # noqa: E402


def _make_report(db, title: str, body: str, url: str, published_at: datetime) -> RawReport:
    report = RawReport(
        collector_name="synthetic_fixture",
        title=f"{TEST_MARKER} {title}",
        body=body,
        url=url,
        published_at=published_at,
        fetched_at=datetime.now(timezone.utc),
        content_hash=hashlib.sha256(f"{uuid.uuid4()}".encode()).hexdigest(),
        raw_metadata={},
        is_synthetic=True,
        processed=False,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


BASE_TIME = datetime(2026, 7, 20, 8, 0, tzinfo=timezone.utc)


def test_relevant_report_becomes_an_unpublished_event(db):
    _make_report(
        db,
        "Airstrike reported near Kharkiv industrial area",
        "Local sources described an airstrike near an industrial district in Kharkiv.",
        "https://example-a.test/1",
        BASE_TIME,
    )

    summary = run_once(db)
    assert summary["reports_processed"] >= 1
    assert summary["events_touched"]

    event = db.get(Event, uuid.UUID(summary["events_touched"][0]))
    assert event is not None
    # Nothing reaches the public interface without a human approving it.
    assert event.is_published is False
    assert event.status == EventStatus.UNCONFIRMED


def test_irrelevant_report_is_marked_processed_without_creating_an_event(db):
    report = _make_report(
        db,
        "Quarterly earnings beat expectations",
        "The company reported revenue growth across all divisions.",
        "https://example-b.test/1",
        BASE_TIME,
    )

    run_once(db)

    db.refresh(report)
    assert report.processed is True
    assert report.event_id is None
    assert report.relevance_label in ("NOT_RELEVANT", "SPAM", "SATIRE")


def test_geolocation_records_an_accuracy_radius(db):
    _make_report(
        db,
        "Shelling reported in Beirut",
        "Artillery fire was reported in Beirut according to local emergency services.",
        "https://example-c.test/1",
        BASE_TIME,
    )

    summary = run_once(db)
    event = db.get(Event, uuid.UUID(summary["events_touched"][0]))

    assert event.latitude is not None
    # A located event must always state how precisely it is located.
    assert event.accuracy_radius_m > 0
    assert event.geolocation_method not in (None, "none")


def test_two_reports_of_the_same_event_cluster_together(db):
    _make_report(
        db,
        "Drone attack reported over Gaza City",
        "Residents reported a drone strike over Gaza City early on Monday.",
        "https://example-d.test/1",
        BASE_TIME,
    )
    run_once(db)

    _make_report(
        db,
        "Second account of drone activity over Gaza City",
        "A separate witness described a drone attack in the Gaza City area shortly afterwards.",
        "https://example-e.test/1",
        BASE_TIME + timedelta(minutes=45),
    )
    summary = run_once(db)

    events = db.scalars(
        select(Event).where(Event.title.like(f"{TEST_MARKER}%"), Event.domain == "drone_activity")
    ).all()
    assert len(events) == 1, "reports of one event should not create two events"
    assert summary["events_touched"]


def test_two_publishers_yield_two_independent_families(db):
    _make_report(
        db,
        "Airstrike reported in Aleppo",
        "An air raid was reported over Aleppo by local civil defence teams.",
        "https://publisher-one.test/story",
        BASE_TIME,
    )
    _make_report(
        db,
        "Aleppo air raid described by residents",
        "Residents of Aleppo described an airstrike hitting a warehouse district.",
        "https://publisher-two.test/story",
        BASE_TIME + timedelta(minutes=20),
    )

    summary = run_once(db)
    event = db.get(Event, uuid.UUID(summary["events_touched"][0]))

    independence = event.confidence_breakdown["source_independence"]
    assert independence["independent_family_count"] == 2
    assert independence["total_reports"] == 2


def test_identical_copies_collapse_into_one_family(db):
    # Must contain a strong relevance term, or the classifier correctly drops it
    # before an event is ever created and there is nothing to compare.
    body = (
        "artillery fire was reported near the port district of Odesa early on tuesday "
        "morning according to local emergency services who gave no further detail"
    )
    _make_report(db, "Explosion reported near Odesa port", body, "https://copy-one.test/x", BASE_TIME)
    _make_report(
        db,
        "Explosion reported near Odesa port",
        body,
        "https://copy-two.test/x",
        BASE_TIME + timedelta(minutes=10),
    )

    summary = run_once(db)
    event = db.get(Event, uuid.UUID(summary["events_touched"][0]))

    independence = event.confidence_breakdown["source_independence"]
    assert independence["total_reports"] == 2
    # The whole point: copies must not count as corroboration.
    assert independence["independent_family_count"] == 1

    penalties = {p["name"] for p in event.confidence_breakdown["penalties"]}
    assert "circular_reporting" in penalties


def test_confidence_breakdown_is_explainable(db):
    _make_report(
        db,
        "Rocket attack reported near Sanaa",
        "A rocket attack was reported near Sanaa by local media.",
        "https://example-f.test/1",
        BASE_TIME,
    )

    summary = run_once(db)
    event = db.get(Event, uuid.UUID(summary["events_touched"][0]))

    breakdown = event.confidence_breakdown
    assert breakdown["explanation"]
    assert "components" in breakdown
    assert 0 <= event.confidence_score <= 100
    assert "never sets CONFIRMED" in breakdown["explanation"][-1]


def test_reprocessing_does_not_duplicate_work(db):
    _make_report(
        db,
        "Artillery fire reported near Mosul",
        "Artillery fire was reported near Mosul by residents.",
        "https://example-g.test/1",
        BASE_TIME,
    )
    run_once(db)
    second = run_once(db)

    # Everything was already marked processed.
    assert second["reports_processed"] == 0
