from __future__ import annotations

import pytest

from weapon_match import match_weapons

CATALOG = [
    {"id": "w1", "name": "Shahed-136 loitering munition", "category": "uas", "aliases": ["Shahed-136", "Geran-2"]},
    {"id": "w2", "name": "HIMARS (M142)", "category": "artillery", "aliases": ["HIMARS", "M142"]},
    {"id": "w3", "name": "Iron Dome", "category": "air_defense", "aliases": ["Iron Dome"]},
]


def test_alias_in_text_produces_candidate():
    candidates = match_weapons("Strike report", "Debris consistent with a Shahed-136 was photographed.", CATALOG)
    assert [c.weapon_id for c in candidates] == ["w1"]


def test_no_mention_produces_no_candidates():
    assert match_weapons("Protest", "Demonstrators gathered peacefully.", CATALOG) == []


def test_multiple_weapons_are_all_returned_as_candidates():
    candidates = match_weapons("Interception", "Iron Dome engaged a Geran-2 drone.", CATALOG)
    assert {c.weapon_id for c in candidates} == {"w1", "w3"}


def test_candidates_are_ranked_by_confidence():
    candidates = match_weapons("HIMARS strike and Iron Dome activity", "", CATALOG)
    scores = [c.confidence for c in candidates]
    assert scores == sorted(scores, reverse=True)


def test_identification_status_is_never_confirmed():
    candidates = match_weapons("Iron Dome intercepted the projectile", "", CATALOG)
    assert candidates
    for candidate in candidates:
        assert candidate.identification_status in {"TYPE_REPORTED", "TYPE_SUSPECTED", "FAMILY_SUSPECTED"}
        assert candidate.identification_status != "TYPE_CONFIRMED"


def test_confidence_never_reaches_certainty():
    candidates = match_weapons("Shahed-136 loitering munition debris", "", CATALOG)
    assert all(c.confidence <= 0.9 for c in candidates)


def test_word_boundary_prevents_substring_false_positive():
    # "M1420" must not trigger the "M142" alias.
    assert match_weapons("Vehicle M1420 seen", "", CATALOG) == []


def test_hint_alone_can_produce_a_candidate():
    candidates = match_weapons("Untitled", "No weapon named in body.", CATALOG, hints=["Shahed-136"])
    assert [c.weapon_id for c in candidates] == ["w1"]


def test_matching_records_the_triggering_phrase():
    candidates = match_weapons("Geran-2 impact reported", "", CATALOG)
    assert candidates[0].mention_text in {"Geran-2", "Shahed-136 loitering munition", "Shahed-136"}


@pytest.mark.parametrize("empty", ["", None])
def test_empty_input_is_safe(empty):
    assert match_weapons(empty, empty, CATALOG) == []
