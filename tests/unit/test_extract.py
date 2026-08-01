from __future__ import annotations

from app.core.extract import extract_claims


def test_attribution_phrase_is_captured():
    result = extract_claims("Strike reported", "According to Local Emergency Services, a building was damaged.")
    assert any("Local Emergency Services" in a for a in result.attributions)


def test_said_pattern_is_captured():
    result = extract_claims("Statement", "The Defence Ministry said the report was inaccurate.")
    assert result.attributions


def test_anonymous_sourcing_is_flagged():
    result = extract_claims("Report", "A source close to the matter, who asked not to be named, described the event.")
    assert result.has_anonymous_source is True


def test_hedging_language_is_collected():
    result = extract_claims("Report", "The site was reportedly struck; the claim could not be independently verified.")
    assert len(result.hedging_terms) >= 2


def test_denial_is_detected():
    result = extract_claims("Report", "The ministry denied the strike took place.")
    assert result.denial_terms


def test_retraction_language_is_detected():
    result = extract_claims("Correction: earlier report withdrawn", "An earlier version of this story was retracted.")
    assert result.retraction_terms


def test_casualty_claims_are_extracted_with_counts():
    result = extract_claims("Report", "At least 12 people killed and 30 injured, officials said.")
    counts = {(c.count, c.category) for c in result.casualty_claims}
    assert (12, "killed") in counts
    assert (30, "injured") in counts


def test_damage_and_infrastructure_terms_are_extracted():
    result = extract_claims("Report", "A substation was destroyed and a hospital damaged.")
    assert "destroyed" in result.damage_terms
    assert "substation" in result.infrastructure_terms
    assert "hospital" in result.infrastructure_terms


def test_civilian_impact_flag():
    assert extract_claims("Report", "Several civilians were affected.").civilian_impact_reported is True
    assert extract_claims("Report", "A supply depot was hit.").civilian_impact_reported is False


def test_empty_report_yields_empty_result():
    result = extract_claims("", "")
    assert result.attributions == []
    assert result.casualty_claims == []


def test_as_dict_is_json_serialisable_shape():
    payload = extract_claims("Report", "At least 3 people killed, according to Reuters.").as_dict()
    assert payload["casualty_claims"][0]["count"] == 3
    assert isinstance(payload["attributions"], list)
