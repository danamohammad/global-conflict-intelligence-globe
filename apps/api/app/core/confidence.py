"""Transparent 0-100 confidence scoring for event candidates.

Design rules that follow from the safety policy:

* The score counts *independent source families*, not raw article count, so a
  wire story republished by twenty outlets cannot inflate it.
* Every component and every penalty is emitted with a human-readable
  explanation, published on the event page and in docs/verification-policy.md.
* A high score never sets status by itself. Promotion to CONFIRMED is a human
  review action; scoring only ranks what a reviewer should look at first.

Components are each scored 0-100 and combined by weight; penalties are then
subtracted from the weighted total.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

# Component weights. Must sum to 1.0; asserted at import time.
COMPONENT_WEIGHTS: dict[str, float] = {
    "source_diversity": 0.30,
    "geographic_evidence": 0.20,
    "temporal_consistency": 0.15,
    "media_evidence": 0.10,
    "sensor_corroboration": 0.10,
    "official_acknowledgement": 0.10,
    "analyst_review": 0.05,
}
assert abs(sum(COMPONENT_WEIGHTS.values()) - 1.0) < 1e-9

# How much precision the geolocation method actually earns.
GEOLOCATION_METHOD_SCORES: dict[str, int] = {
    "explicit_coordinates": 100,
    "analyst_placed": 90,
    "gazetteer_city": 85,
    "named_place": 80,
    "country_centroid": 30,
    "none": 0,
}

# Penalty catalogue: name -> (points deducted, explanation).
PENALTIES: dict[str, tuple[int, str]] = {
    "single_anonymous_source": (15, "Rests on a single anonymous or unnamed source"),
    "circular_reporting": (12, "Multiple reports trace back to one original source"),
    "single_source_family": (10, "Only one independent source family reported this"),
    "heavy_hedging": (6, "Reporting is heavily hedged (reportedly / unconfirmed)"),
    "denial_present": (8, "A party has publicly denied this claim"),
    "retracted_source": (25, "A contributing source has been retracted or corrected"),
    "satire_source": (40, "A contributing source is a known satire publisher"),
    "unsupported_weapon_claim": (8, "Exact weapon identification is asserted without corroboration"),
    "unsupported_casualty_figures": (6, "Casualty figures are given without an attributable source"),
    "location_inconsistency": (10, "Reports place the event in inconsistent locations"),
    "timestamp_inconsistency": (8, "Report timestamps are inconsistent with the claimed event time"),
    "reused_media": (12, "Attached media has been seen in an earlier, unrelated event"),
    "ai_generated_media_suspected": (15, "Attached media is suspected to be synthetic"),
    "contradictory_sensor_evidence": (12, "Sensor data contradicts the reported event"),
}


@dataclass
class ConfidenceInputs:
    """Everything the score depends on. Absent evidence scores zero, not a guess."""

    distinct_source_count: int = 0
    independent_family_count: int = 0
    geolocation_method: str = "none"
    report_timestamps: list[datetime] = field(default_factory=list)
    media_evidence_count: int = 0
    sensor_observation_count: int = 0
    has_official_acknowledgement: bool = False
    analyst_reviewed: bool = False
    penalties: list[str] = field(default_factory=list)


@dataclass
class ConfidenceResult:
    score: int
    breakdown: dict

    @property
    def explanation(self) -> list[str]:
        return self.breakdown.get("explanation", [])


def _source_diversity_score(distinct_sources: int, independent_families: int) -> float:
    """Independent families dominate; raw count contributes a smaller share."""
    by_count = min(distinct_sources, 5) / 5 * 30
    by_families = min(independent_families, 4) / 4 * 70
    return by_count + by_families


def _geographic_evidence_score(method: str) -> float:
    return float(GEOLOCATION_METHOD_SCORES.get(method, 0))


def _temporal_consistency_score(timestamps: list[datetime]) -> float:
    if len(timestamps) <= 1:
        return 50.0  # neutral: not enough data to judge consistency
    ordered = sorted(timestamps)
    spread_hours = (ordered[-1] - ordered[0]).total_seconds() / 3600
    if spread_hours <= 2:
        return 100.0
    if spread_hours <= 12:
        return 75.0
    if spread_hours <= 48:
        return 50.0
    return 20.0


def _count_score(count: int, saturate_at: int) -> float:
    return min(count, saturate_at) / saturate_at * 100 if saturate_at else 0.0


def compute_confidence(inputs: ConfidenceInputs) -> ConfidenceResult:
    components = {
        "source_diversity": _source_diversity_score(
            inputs.distinct_source_count, inputs.independent_family_count
        ),
        "geographic_evidence": _geographic_evidence_score(inputs.geolocation_method),
        "temporal_consistency": _temporal_consistency_score(inputs.report_timestamps),
        "media_evidence": _count_score(inputs.media_evidence_count, 3),
        "sensor_corroboration": _count_score(inputs.sensor_observation_count, 2),
        "official_acknowledgement": 100.0 if inputs.has_official_acknowledgement else 0.0,
        "analyst_review": 100.0 if inputs.analyst_reviewed else 0.0,
    }

    weighted_total = sum(score * COMPONENT_WEIGHTS[name] for name, score in components.items())

    applied_penalties = []
    penalty_total = 0
    for name in inputs.penalties:
        if name not in PENALTIES:
            continue
        points, description = PENALTIES[name]
        penalty_total += points
        applied_penalties.append({"name": name, "points": points, "description": description})

    total = max(0, min(100, round(weighted_total - penalty_total)))

    explanation = [
        f"{name.replace('_', ' ').capitalize()}: {score:.0f}/100 "
        f"(weight {COMPONENT_WEIGHTS[name]:.0%}, contributes {score * COMPONENT_WEIGHTS[name]:.1f})"
        for name, score in components.items()
    ]
    explanation.extend(f"Penalty -{p['points']}: {p['description']}" for p in applied_penalties)
    explanation.append(
        f"Final score {total}/100. Score ranks reports for review; it never sets CONFIRMED status."
    )

    breakdown = {
        "components": {
            name: {
                "score": round(score, 1),
                "weight": COMPONENT_WEIGHTS[name],
                "contribution": round(score * COMPONENT_WEIGHTS[name], 2),
            }
            for name, score in components.items()
        },
        "penalties": applied_penalties,
        "penalty_total": penalty_total,
        "weighted_subtotal": round(weighted_total, 2),
        "total": total,
        "explanation": explanation,
    }
    return ConfidenceResult(score=total, breakdown=breakdown)
