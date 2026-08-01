from __future__ import annotations

from geolocate import PRECISION_RADIUS_M, geolocate, valid_coordinates


def test_explicit_coordinates_are_preferred():
    result = geolocate("Report", "Impact recorded at 31.5017, 34.4668 per local sources.")
    assert result.method == "explicit_coordinates"
    assert result.precision_class == "EXACT"
    assert round(result.latitude, 4) == 31.5017


def test_explicit_coordinates_respect_hemisphere_letters():
    result = geolocate("Report", "Position 12.7855S 45.0187W was given.")
    assert result.latitude < 0
    assert result.longitude < 0


def test_out_of_range_coordinates_are_rejected():
    result = geolocate("Report", "Value 95.0000, 200.0000 appears in the text.")
    assert result.method != "explicit_coordinates"


def test_place_hint_resolves_via_gazetteer():
    result = geolocate("Explosion reported", "No place named in body.", place_hint="Kharkiv")
    assert result.method == "gazetteer_city"
    assert result.matched_place == "Kharkiv"
    assert result.accuracy_radius_m == PRECISION_RADIUS_M["CITY"]


def test_named_place_in_text_is_matched():
    result = geolocate("Blast in Beirut", "Residents reported a blast.")
    assert result.method == "named_place"
    assert result.matched_place == "Beirut"


def test_longer_place_name_wins_over_shorter_one():
    result = geolocate("Drone over Gaza City", "")
    assert result.matched_place == "Gaza City"


def test_country_mention_falls_back_to_centroid_with_wide_radius():
    result = geolocate("Security incident in Turkey", "No city was named.")
    assert result.method == "country_centroid"
    assert result.accuracy_radius_m == PRECISION_RADIUS_M["COUNTRY"]
    # A country centroid must never be presented as a precise location.
    assert result.confidence < 0.5


def test_unlocatable_report_produces_no_coordinates():
    result = geolocate("Statement issued", "An official commented on the situation.")
    assert result.located is False
    assert result.latitude is None
    assert result.method == "none"


def test_city_beats_country_when_both_present():
    result = geolocate("Strike near Mosul, Iraq", "")
    assert result.precision_class == "CITY"


def test_valid_coordinates_bounds():
    assert valid_coordinates(0, 0)
    assert valid_coordinates(-90, 180)
    assert not valid_coordinates(91, 0)
    assert not valid_coordinates(0, 181)
    assert not valid_coordinates(None, 5)
