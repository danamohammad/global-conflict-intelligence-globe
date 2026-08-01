from __future__ import annotations

from datetime import datetime, timedelta, timezone

from cluster import ClusterCandidate, find_cluster_match, haversine_m
from app.core.source_independence import ReportRef, analyze_independence, registrable_host

BASE = datetime(2026, 7, 31, 8, 0, tzinfo=timezone.utc)


def _candidate(**overrides) -> ClusterCandidate:
    defaults = dict(
        event_id="e1",
        domain="shelling",
        event_time=BASE,
        latitude=49.9935,
        longitude=36.2304,
        accuracy_radius_m=10_000,
        text="explosion reported near the industrial district in kharkiv",
    )
    defaults.update(overrides)
    return ClusterCandidate(**defaults)


def _find(**overrides):
    args = dict(
        domain="shelling",
        event_time=BASE + timedelta(minutes=40),
        latitude=49.9935,
        longitude=36.2304,
        accuracy_radius_m=10_000,
        text="witnesses describe a blast near a factory zone in kharkiv",
        candidates=[_candidate()],
    )
    args.update(overrides)
    return find_cluster_match(**args)


def test_haversine_matches_known_distance():
    # Kharkiv to Kyiv is roughly 410 km.
    distance_km = haversine_m(49.9935, 36.2304, 50.4501, 30.5234) / 1000
    assert 400 < distance_km < 425


def test_nearby_same_domain_reports_cluster_together():
    match = _find()
    assert match is not None
    assert match.event_id == "e1"


def test_distant_report_does_not_cluster():
    assert _find(latitude=31.5017, longitude=34.4668) is None


def test_report_outside_time_window_does_not_cluster():
    assert _find(event_time=BASE + timedelta(hours=48)) is None


def test_different_domain_does_not_cluster():
    assert _find(domain="naval_incident") is None


def test_unclassified_domain_may_still_cluster():
    match = _find(domain="unclassified")
    assert match is not None


def test_coarse_locations_widen_the_match_threshold():
    # 60 km apart: too far at default radius, acceptable when both are coarse.
    far = dict(latitude=50.5, longitude=36.2304)
    assert _find(**far) is None
    match = _find(
        accuracy_radius_m=50_000,
        candidates=[_candidate(accuracy_radius_m=50_000)],
        **far,
    )
    assert match is not None


def test_match_reasons_are_reported_for_transparency():
    match = _find()
    assert match.reasons
    assert any("km apart" in reason for reason in match.reasons)


def test_registrable_host_strips_www_and_subdomains():
    assert registrable_host("https://www.example.com/a") == "example.com"
    assert registrable_host("https://news.bbc.co.uk/story") == "bbc.co.uk"
    assert registrable_host(None) is None


def test_two_distinct_publishers_count_as_two_families():
    result = analyze_independence(
        [
            ReportRef("r1", "https://a.com/1", "Blast in Kharkiv", "An explosion was heard downtown."),
            ReportRef("r2", "https://b.com/1", "Kharkiv residents report blast", "Locals described a loud bang."),
        ]
    )
    assert result.independent_family_count == 2


def test_same_publisher_collapses_to_one_family():
    result = analyze_independence(
        [
            ReportRef("r1", "https://a.com/1", "Blast in Kharkiv", "An explosion was heard downtown."),
            ReportRef("r2", "https://a.com/2", "Follow-up on Kharkiv", "More detail on the earlier blast."),
        ]
    )
    assert result.independent_family_count == 1


def test_syndicated_copy_collapses_to_one_family():
    body = (
        "an explosion was reported near the industrial district of the city early on tuesday "
        "morning according to local emergency services who gave no further detail"
    )
    result = analyze_independence(
        [
            ReportRef("r1", "https://a.com/1", "Explosion reported", body),
            ReportRef("r2", "https://b.com/1", "Explosion reported", body),
        ]
    )
    assert result.independent_family_count == 1
    assert any(rel.relationship == "SYNDICATED_COPY" for rel in result.relationships)


def test_empty_input_is_handled():
    result = analyze_independence([])
    assert result.independent_family_count == 0
