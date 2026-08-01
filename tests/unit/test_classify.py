from __future__ import annotations

from classify import (
    NOT_RELEVANT,
    POSSIBLY_RELEVANT,
    RELEVANT,
    SATIRE,
    classify_domain,
    classify_relevance,
)


def test_strong_term_makes_report_relevant():
    result = classify_relevance("Airstrike reported on warehouse", "Local media described an air strike.")
    assert result.label == RELEVANT
    assert result.matched_strong


def test_two_weak_terms_only_make_it_possibly_relevant():
    result = classify_relevance("Military parade", "Soldiers of the army marched through the capital.")
    assert result.label == POSSIBLY_RELEVANT


def test_single_weak_term_is_not_relevant():
    result = classify_relevance("Army budget debate", "")
    assert result.label == NOT_RELEVANT


def test_exclusion_terms_reject_irrelevant_content():
    result = classify_relevance("Football match report", "The football match ended in a draw; sports desk.")
    assert result.label == NOT_RELEVANT


def test_strong_term_overrides_exclusion_term():
    result = classify_relevance("Airstrike halts football match", "An airstrike struck near the sports ground.")
    assert result.label == RELEVANT


def test_known_satire_publisher_is_flagged():
    result = classify_relevance("Airstrike reported", "body", url="https://www.theonion.com/story")
    assert result.label == SATIRE


def test_empty_report_is_not_relevant():
    assert classify_relevance("", "").label == NOT_RELEVANT


def test_arabic_strong_term_is_matched():
    result = classify_relevance("غارة جوية على الميناء", "")
    assert result.label == RELEVANT


def test_russian_strong_term_is_matched():
    result = classify_relevance("обстрел жилого района", "")
    assert result.label == RELEVANT


def test_domain_classification_picks_drone_activity():
    result = classify_domain("Drone sighting", "Residents reported a loitering munition overhead.")
    assert result.domain == "drone_activity"
    assert result.confidence > 0


def test_domain_classification_picks_air_defense():
    result = classify_domain("Interception", "Air defense units intercepted the incoming projectile.")
    assert result.domain == "air_defense"


def test_domain_hint_is_honoured_when_known():
    result = classify_domain("ambiguous", "text", hint="naval_incident")
    assert result.domain == "naval_incident"


def test_unknown_domain_hint_is_ignored():
    result = classify_domain("Airstrike on depot", "air raid", hint="not_a_real_domain")
    assert result.domain == "airstrike"


def test_no_keyword_match_yields_unclassified():
    result = classify_domain("Quarterly earnings", "The company reported revenue growth.")
    assert result.domain == "unclassified"
    assert result.confidence == 0.0
