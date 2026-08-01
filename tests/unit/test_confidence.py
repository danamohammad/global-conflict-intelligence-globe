from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.core.confidence import (
    COMPONENT_WEIGHTS,
    PENALTIES,
    ConfidenceInputs,
    compute_confidence,
)

BASE = datetime(2026, 7, 31, 8, 0, tzinfo=timezone.utc)


def test_component_weights_sum_to_one():
    assert abs(sum(COMPONENT_WEIGHTS.values()) - 1.0) < 1e-9


def test_no_evidence_scores_zero():
    result = compute_confidence(ConfidenceInputs())
    # Only the neutral temporal component contributes with no data at all.
    assert result.score <= 8


def test_score_is_bounded_to_0_100():
    strong = compute_confidence(
        ConfidenceInputs(
            distinct_source_count=50,
            independent_family_count=50,
            geolocation_method="explicit_coordinates",
            report_timestamps=[BASE, BASE + timedelta(minutes=5)],
            media_evidence_count=10,
            sensor_observation_count=10,
            has_official_acknowledgement=True,
            analyst_reviewed=True,
        )
    )
    assert strong.score == 100

    weak = compute_confidence(ConfidenceInputs(penalties=list(PENALTIES)))
    assert weak.score == 0


def test_independent_families_outweigh_raw_article_count():
    copies = compute_confidence(
        ConfidenceInputs(distinct_source_count=5, independent_family_count=1, geolocation_method="named_place")
    )
    independent = compute_confidence(
        ConfidenceInputs(distinct_source_count=5, independent_family_count=4, geolocation_method="named_place")
    )
    assert independent.score > copies.score


def test_country_centroid_scores_below_precise_geolocation():
    coarse = compute_confidence(ConfidenceInputs(geolocation_method="country_centroid"))
    precise = compute_confidence(ConfidenceInputs(geolocation_method="explicit_coordinates"))
    assert precise.score > coarse.score


def test_unknown_geolocation_method_scores_zero_not_a_guess():
    result = compute_confidence(ConfidenceInputs(geolocation_method="something_invented"))
    assert result.breakdown["components"]["geographic_evidence"]["score"] == 0


def test_tight_timestamps_beat_scattered_ones():
    tight = compute_confidence(ConfidenceInputs(report_timestamps=[BASE, BASE + timedelta(hours=1)]))
    scattered = compute_confidence(ConfidenceInputs(report_timestamps=[BASE, BASE + timedelta(days=5)]))
    assert tight.score > scattered.score


def test_penalties_reduce_the_score():
    baseline = compute_confidence(
        ConfidenceInputs(distinct_source_count=4, independent_family_count=4, geolocation_method="named_place")
    )
    penalised = compute_confidence(
        ConfidenceInputs(
            distinct_source_count=4,
            independent_family_count=4,
            geolocation_method="named_place",
            penalties=["circular_reporting"],
        )
    )
    assert penalised.score == baseline.score - PENALTIES["circular_reporting"][0]


def test_satire_penalty_is_the_heaviest():
    assert PENALTIES["satire_source"][0] == max(points for points, _ in PENALTIES.values())


def test_unknown_penalty_names_are_ignored():
    result = compute_confidence(ConfidenceInputs(penalties=["not_a_real_penalty"]))
    assert result.breakdown["penalties"] == []


def test_breakdown_explains_every_component_and_penalty():
    result = compute_confidence(
        ConfidenceInputs(geolocation_method="named_place", penalties=["denial_present"])
    )
    explanation = " ".join(result.explanation)
    for component in COMPONENT_WEIGHTS:
        assert component.replace("_", " ").capitalize() in explanation
    assert PENALTIES["denial_present"][1] in explanation


def test_explanation_states_that_score_does_not_confirm():
    result = compute_confidence(ConfidenceInputs())
    assert "never sets CONFIRMED" in result.explanation[-1]
