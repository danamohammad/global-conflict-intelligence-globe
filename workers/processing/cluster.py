"""Stage 7: cluster reports that describe the same real-world event.

Matching combines time proximity, geographic proximity (widened by each side's
accuracy radius, so two coarse locations are not forced apart), domain
agreement and text similarity. Clustering only groups reports -- it never
raises confidence by itself, because grouping copies of one story together is
exactly what source_independence.py exists to detect.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.core.text_utils import jaccard, shingle_set

EARTH_RADIUS_M = 6_371_000.0

# Tunables, surfaced in docs/verification-policy.md.
TIME_WINDOW_HOURS = 24
BASE_MATCH_RADIUS_M = 25_000
TEXT_SIMILARITY_FLOOR = 0.12
MIN_MATCH_SCORE = 0.5


@dataclass
class ClusterCandidate:
    """An existing event a new report might belong to."""

    event_id: str
    domain: str
    event_time: datetime | None
    latitude: float | None
    longitude: float | None
    accuracy_radius_m: int
    text: str = ""


@dataclass
class ClusterMatch:
    event_id: str
    score: float
    reasons: list[str]


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def _time_score(a: datetime | None, b: datetime | None) -> tuple[float, str]:
    if a is None or b is None:
        return 0.4, "no timestamp on one side (neutral)"
    delta = abs(a - b)
    if delta > timedelta(hours=TIME_WINDOW_HOURS):
        return 0.0, f"outside {TIME_WINDOW_HOURS}h window"
    hours = delta.total_seconds() / 3600
    if hours <= 2:
        return 1.0, "within 2h"
    if hours <= 6:
        return 0.8, "within 6h"
    return 0.5, f"within {TIME_WINDOW_HOURS}h"


def _distance_score(
    lat: float | None,
    lon: float | None,
    radius_m: int,
    candidate: ClusterCandidate,
) -> tuple[float, str]:
    if lat is None or lon is None or candidate.latitude is None or candidate.longitude is None:
        return 0.3, "one side unlocated (neutral)"
    distance = haversine_m(lat, lon, candidate.latitude, candidate.longitude)
    # Two coarse locations legitimately overlap; widen the threshold by both radii.
    threshold = BASE_MATCH_RADIUS_M + max(radius_m, 0) + max(candidate.accuracy_radius_m, 0)
    if distance > threshold:
        return 0.0, f"{distance / 1000:.0f} km apart, beyond {threshold / 1000:.0f} km threshold"
    ratio = distance / threshold if threshold else 0.0
    return round(1.0 - ratio, 3), f"{distance / 1000:.1f} km apart"


def find_cluster_match(
    *,
    domain: str,
    event_time: datetime | None,
    latitude: float | None,
    longitude: float | None,
    accuracy_radius_m: int,
    text: str,
    candidates: list[ClusterCandidate],
) -> ClusterMatch | None:
    """Return the best existing event this report belongs to, or None to create a new one."""
    best: ClusterMatch | None = None
    report_shingles = shingle_set(text)

    for candidate in candidates:
        reasons: list[str] = []

        if candidate.domain != domain and "unclassified" not in (candidate.domain, domain):
            continue
        if candidate.domain == domain:
            reasons.append(f"same domain ({domain})")

        time_score, time_reason = _time_score(event_time, candidate.event_time)
        if time_score == 0.0:
            continue
        reasons.append(time_reason)

        distance_score, distance_reason = _distance_score(
            latitude, longitude, accuracy_radius_m, candidate
        )
        if distance_score == 0.0:
            continue
        reasons.append(distance_reason)

        text_score = jaccard(report_shingles, shingle_set(candidate.text))
        if text_score >= TEXT_SIMILARITY_FLOOR:
            reasons.append(f"text overlap {text_score:.2f}")

        score = round(0.4 * time_score + 0.4 * distance_score + 0.2 * min(text_score * 2, 1.0), 3)
        if score < MIN_MATCH_SCORE:
            continue
        if best is None or score > best.score:
            best = ClusterMatch(event_id=candidate.event_id, score=score, reasons=reasons)

    return best
