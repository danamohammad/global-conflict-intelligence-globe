"""API behaviour against a real database: the publication gate, review workflow,
corrections, retractions and exports."""
from __future__ import annotations

import pytest

from constants import TEST_MARKER

MANUAL_EVENT = {
    "title": f"{TEST_MARKER} Reported explosion near a test location",
    "summary": "Synthetic integration-test event used to exercise the review workflow.",
    "domain": "shelling",
    "latitude": 49.9935,
    "longitude": 36.2304,
    "accuracy_radius_m": 10000,
    "source_urls": ["https://example-integration.test/report"],
    "is_synthetic": True,
}


@pytest.fixture
def created_event(client, auth_headers):
    response = client.post("/api/v1/admin/events", json=MANUAL_EVENT, headers=auth_headers)
    assert response.status_code == 201, response.text
    return response.json()


# --- health -----------------------------------------------------------------


def test_health_endpoint(client):
    assert client.get("/api/v1/system/health").json()["status"] == "ok"


def test_readiness_reports_database_and_postgis(client):
    body = client.get("/api/v1/system/readiness").json()
    assert body["database"] is True
    assert body["postgis"] is True
    assert body["status"] == "ready"


def test_openapi_schema_is_served(client):
    schema = client.get("/openapi.json").json()
    assert "/api/v1/events" in schema["paths"]


def test_metrics_are_prometheus_formatted(client):
    body = client.get("/api/v1/system/metrics").text
    assert "gcig_events_published" in body
    assert "# TYPE" in body


# --- publication gate -------------------------------------------------------


def test_unpublished_event_is_not_publicly_visible(client, created_event):
    assert created_event["is_published"] is False
    # 404, not 403: whether an unpublished event exists is not public information.
    assert client.get(f"/api/v1/events/{created_event['id']}").status_code == 404


def test_unpublished_event_is_absent_from_geojson(client, created_event):
    features = client.get("/api/v1/geo/geojson").json()["features"]
    assert created_event["id"] not in [f["properties"]["id"] for f in features]


def test_unpublished_event_is_absent_from_exports(client, created_event):
    ids = [e["id"] for e in client.get("/api/v1/export/json").json()["events"]]
    assert created_event["id"] not in ids


def test_admin_can_see_unpublished_event(client, created_event, auth_headers):
    response = client.get(f"/api/v1/admin/events/{created_event['id']}", headers=auth_headers)
    assert response.status_code == 200


def test_admin_endpoints_reject_anonymous_requests(client):
    assert client.get("/api/v1/admin/review-queue").status_code == 401
    assert client.get("/api/v1/admin/audit-log").status_code == 401


def test_admin_endpoints_reject_a_bogus_token(client):
    headers = {"Authorization": "Bearer not-a-real-token"}
    assert client.get("/api/v1/admin/review-queue", headers=headers).status_code == 401


# --- review workflow --------------------------------------------------------


def test_event_appears_in_the_review_queue(client, created_event, auth_headers):
    queue = client.get("/api/v1/admin/review-queue", headers=auth_headers).json()
    assert created_event["id"] in [event["id"] for event in queue]


def test_approval_publishes_the_event(client, created_event, auth_headers):
    response = client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "integration test approval"},
        headers=auth_headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["is_published"] is True
    assert response.json()["status"] == "CONFIRMED"

    public = client.get(f"/api/v1/events/{created_event['id']}")
    assert public.status_code == 200


def test_published_event_appears_on_the_map(client, created_event, auth_headers):
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "integration test approval"},
        headers=auth_headers,
    )

    features = client.get("/api/v1/geo/geojson").json()["features"]
    match = next(f for f in features if f["properties"]["id"] == created_event["id"])

    # The accuracy radius must travel with the point, everywhere.
    assert match["properties"]["accuracy_radius_m"] == 10000
    assert match["properties"]["status"] == "CONFIRMED"
    assert match["properties"]["is_synthetic"] is True


def test_approval_is_recorded_in_the_audit_trail(client, created_event, auth_headers):
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "audit trail check"},
        headers=auth_headers,
    )

    audit = client.get("/api/v1/admin/audit-log", headers=auth_headers).json()
    entry = next(row for row in audit if row["event_id"] == created_event["id"])
    assert entry["change_reason"] == "audit trail check"
    assert entry["changed_by"]


def test_invalid_status_transition_is_rejected(client, created_event, auth_headers):
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/retract",
        json={"reason": "retracting for the transition test"},
        headers=auth_headers,
    )
    response = client.post(
        f"/api/v1/admin/events/{created_event['id']}/status",
        json={"new_status": "CONFIRMED", "reason": "should not be allowed"},
        headers=auth_headers,
    )
    # A retracted event can never be promoted back to confirmed.
    assert response.status_code == 400


# --- corrections and retractions --------------------------------------------


def test_correction_is_applied_and_published(client, created_event, auth_headers):
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "publish before correcting"},
        headers=auth_headers,
    )

    corrected_title = f"{TEST_MARKER} Corrected title after review"
    response = client.post(
        f"/api/v1/admin/events/{created_event['id']}/correct",
        json={
            "field_name": "title",
            "new_value": corrected_title,
            "reason": "original wording overstated the claim",
        },
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["title"] == corrected_title

    corrections = client.get(f"/api/v1/events/{created_event['id']}/corrections").json()
    assert len(corrections) == 1
    assert corrections[0]["new_value"] == corrected_title
    assert corrections[0]["reason"] == "original wording overstated the claim"


def test_uncorrectable_field_is_refused(client, created_event, auth_headers):
    response = client.post(
        f"/api/v1/admin/events/{created_event['id']}/correct",
        json={"field_name": "is_published", "new_value": "true", "reason": "nice try"},
        headers=auth_headers,
    )
    assert response.status_code == 400


def test_retracted_event_stays_publicly_visible(client, created_event, auth_headers):
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "publish before retracting"},
        headers=auth_headers,
    )
    response = client.post(
        f"/api/v1/admin/events/{created_event['id']}/retract",
        json={"reason": "source withdrew the report"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "RETRACTED"

    # Deliberately still visible: hiding it would erase the record of the error.
    public = client.get(f"/api/v1/events/{created_event['id']}")
    assert public.status_code == 200
    assert public.json()["status"] == "RETRACTED"

    corrections = client.get(f"/api/v1/events/{created_event['id']}/corrections").json()
    assert any(c["new_value"] == "RETRACTED" for c in corrections)


def test_history_records_every_change(client, created_event, auth_headers):
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "first action"},
        headers=auth_headers,
    )
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/correct",
        json={"field_name": "summary", "new_value": "Revised summary.", "reason": "clarity"},
        headers=auth_headers,
    )

    history = client.get(f"/api/v1/events/{created_event['id']}/history").json()
    actions = [version["snapshot"].get("action") for version in history]
    assert "create" in actions
    assert "approve" in actions
    assert "correct" in actions


# --- location and weapons ---------------------------------------------------


def test_analyst_can_set_location_and_uncertainty(client, created_event, auth_headers):
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "publish first"},
        headers=auth_headers,
    )
    response = client.post(
        f"/api/v1/admin/events/{created_event['id']}/location",
        json={
            "latitude": 33.8938,
            "longitude": 35.5018,
            "accuracy_radius_m": 2500,
            "reason": "geolocated from a landmark visible in the footage",
        },
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["accuracy_radius_m"] == 2500
    assert body["geolocation_method"] == "analyst_placed"


def test_out_of_range_coordinates_are_rejected(client, created_event, auth_headers):
    response = client.post(
        f"/api/v1/admin/events/{created_event['id']}/location",
        json={
            "latitude": 999,
            "longitude": 0,
            "accuracy_radius_m": 100,
            "reason": "invalid coordinates",
        },
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_weapon_association_is_capped_below_certainty(client, created_event, auth_headers):
    weapons = client.get("/api/v1/weapons").json()
    if not weapons:
        pytest.skip("no weapon catalog seeded")

    response = client.post(
        f"/api/v1/admin/events/{created_event['id']}/weapons",
        json={"weapon_id": weapons[0]["id"], "confidence": 1.0},
        headers=auth_headers,
    )
    # Confidence above 0.9 is refused: an association is always a candidate.
    assert response.status_code == 422

    ok = client.post(
        f"/api/v1/admin/events/{created_event['id']}/weapons",
        json={"weapon_id": weapons[0]["id"], "confidence": 0.7},
        headers=auth_headers,
    )
    assert ok.status_code == 200

    client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "publish to read weapons"},
        headers=auth_headers,
    )
    listed = client.get(f"/api/v1/events/{created_event['id']}/weapons").json()
    assert listed[0]["identification_status"] != "TYPE_CONFIRMED"


# --- filtering and exports --------------------------------------------------


def test_bounding_box_filter_excludes_events_outside_it(client, created_event, auth_headers):
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "publish for filter test"},
        headers=auth_headers,
    )

    inside = client.get(
        "/api/v1/events",
        params={"min_lat": 45, "max_lat": 55, "min_lon": 30, "max_lon": 40},
    ).json()
    assert created_event["id"] in [event["id"] for event in inside["items"]]

    outside = client.get(
        "/api/v1/events",
        params={"min_lat": -10, "max_lat": 0, "min_lon": -10, "max_lon": 0},
    ).json()
    assert created_event["id"] not in [event["id"] for event in outside["items"]]


def test_invalid_status_filter_is_rejected(client):
    assert client.get("/api/v1/events", params={"status": "NOT_A_STATUS"}).status_code == 400


def test_invalid_coordinate_filter_is_rejected(client):
    assert client.get("/api/v1/events", params={"min_lat": 500}).status_code == 422


def test_geojson_export_carries_attribution_and_caveats(client, created_event, auth_headers):
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "publish for export test"},
        headers=auth_headers,
    )

    body = client.get("/api/v1/export/geojson").json()
    assert body["type"] == "FeatureCollection"
    assert "reported claim" in body["attribution"]

    feature = next(
        f for f in body["features"] if f["properties"]["id"] == created_event["id"]
    )
    for field in ("status", "confidence_score", "accuracy_radius_m", "is_synthetic"):
        assert field in feature["properties"]


def test_csv_export_includes_the_caveat_fields(client, created_event, auth_headers):
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "publish for csv test"},
        headers=auth_headers,
    )

    body = client.get("/api/v1/export/csv").text
    assert "accuracy_radius_m" in body
    assert "confidence_score" in body
    assert body.startswith("#")  # attribution comment line


def test_clusters_endpoint_returns_bounded_results(client, created_event, auth_headers):
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "publish for cluster test"},
        headers=auth_headers,
    )

    clusters = client.get("/api/v1/geo/clusters", params={"zoom": 2}).json()
    assert isinstance(clusters, list)
    assert all("count" in cluster and "max_confidence" in cluster for cluster in clusters)


def test_czml_document_has_a_header_packet(client, created_event, auth_headers):
    client.post(
        f"/api/v1/admin/events/{created_event['id']}/approve",
        json={"reason": "publish for czml test"},
        headers=auth_headers,
    )

    document = client.get("/api/v1/geo/czml").json()
    assert document[0]["id"] == "document"
    assert document[0]["version"] == "1.0"


def test_setup_cannot_be_run_twice(client):
    response = client.post(
        "/api/v1/admin/setup",
        json={"email": "second-admin@example.test", "password": "another-long-password"},
    )
    assert response.status_code == 400
