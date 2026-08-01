"""Tests for the safety controls: coarsening, SSRF blocking and status transitions."""
from __future__ import annotations

import pytest

from app.core.coarsening import coarsen_coordinates
from app.core.ssrf_guard import UnsafeUrlError, assert_safe_url, is_safe_url
from app.core.status_machine import (
    InvalidTransitionError,
    EventStatus,
    is_valid_transition,
    transition,
)
from app.models.core import SensitivityLevel

# Gaza City, used only as an arbitrary fixed point for the maths.
LAT, LON = 31.5017, 34.4668


def _public_resolver(_host):
    return ["93.184.216.34"]


def test_standard_sensitivity_keeps_exact_coordinates():
    point = coarsen_coordinates(LAT, LON, SensitivityLevel.STANDARD)
    assert (point.latitude, point.longitude) == (LAT, LON)
    assert point.accuracy_radius_m == 0


def test_sensitive_coordinates_are_moved_and_get_a_radius():
    point = coarsen_coordinates(LAT, LON, SensitivityLevel.SENSITIVE, sensitive_radius_m=5000)
    assert (point.latitude, point.longitude) != (LAT, LON)
    assert point.accuracy_radius_m == 5000


def test_restricted_is_coarser_than_sensitive():
    sensitive = coarsen_coordinates(LAT, LON, SensitivityLevel.SENSITIVE, 5000, 25000)
    restricted = coarsen_coordinates(LAT, LON, SensitivityLevel.RESTRICTED, 5000, 25000)
    assert restricted.accuracy_radius_m > sensitive.accuracy_radius_m


def test_coarsening_is_deterministic():
    first = coarsen_coordinates(LAT, LON, SensitivityLevel.RESTRICTED)
    second = coarsen_coordinates(LAT, LON, SensitivityLevel.RESTRICTED)
    assert first == second


def test_coarsened_output_stays_in_valid_range():
    for lat, lon in [(89.9, 179.9), (-89.9, -179.9), (0.0, 0.0)]:
        point = coarsen_coordinates(lat, lon, SensitivityLevel.RESTRICTED)
        assert -90 <= point.latitude <= 90
        assert -180 <= point.longitude <= 180


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/feed",
        "http://localhost/feed",
        "http://10.0.0.5/feed",
        "http://192.168.1.10/feed",
        "http://172.16.0.1/feed",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/feed",
    ],
)
def test_private_and_metadata_addresses_are_blocked(url):
    assert is_safe_url(url, resolver=lambda h: [h]) is False


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://example.com/x", "gopher://example.com"])
def test_non_http_schemes_are_blocked(url):
    assert is_safe_url(url, resolver=_public_resolver) is False


def test_public_https_url_is_allowed():
    assert is_safe_url("https://example.com/feed.xml", resolver=_public_resolver) is True


def test_hostname_resolving_to_private_ip_is_blocked():
    assert is_safe_url("https://evil.example/feed", resolver=lambda h: ["127.0.0.1"]) is False


def test_unresolvable_hostname_is_blocked():
    def failing(_host):
        raise OSError("dns failure")

    assert is_safe_url("https://nowhere.invalid/feed", resolver=failing) is False


def test_malformed_url_is_blocked():
    assert is_safe_url("not a url", resolver=_public_resolver) is False


def test_assert_safe_url_raises_for_blocked_target():
    with pytest.raises(UnsafeUrlError):
        assert_safe_url("http://127.0.0.1/", resolver=lambda h: [h])


def test_assert_safe_url_passes_for_public_target():
    assert_safe_url("https://example.com/", resolver=_public_resolver)


def test_review_promotes_unconfirmed_to_confirmed():
    assert transition(EventStatus.UNCONFIRMED, EventStatus.CONFIRMED) == EventStatus.CONFIRMED


def test_confirmed_can_be_retracted():
    assert transition(EventStatus.CONFIRMED, EventStatus.RETRACTED) == EventStatus.RETRACTED


def test_retracted_events_cannot_be_resurrected_as_confirmed():
    assert is_valid_transition(EventStatus.RETRACTED, EventStatus.CONFIRMED) is False
    with pytest.raises(InvalidTransitionError):
        transition(EventStatus.RETRACTED, EventStatus.CONFIRMED)


def test_archived_is_terminal():
    for status in EventStatus:
        if status is EventStatus.ARCHIVED:
            continue
        assert is_valid_transition(EventStatus.ARCHIVED, status) is False


def test_same_status_is_always_allowed():
    for status in EventStatus:
        assert is_valid_transition(status, status) is True


def test_draft_cannot_jump_straight_to_confirmed():
    assert is_valid_transition(EventStatus.DRAFT, EventStatus.CONFIRMED) is False
