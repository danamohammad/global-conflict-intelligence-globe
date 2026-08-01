"""Integration test fixtures.

These tests need a real PostgreSQL with PostGIS, because the parts most worth
testing end to end -- the spatial column, the publication gate, the audit trail
-- do not exist in a SQLite substitute.

Skips the whole module rather than failing when no database is reachable, so
`pytest tests/` stays useful on a machine without the stack running.
"""
from __future__ import annotations

import os
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from constants import TEST_MARKER

os.environ.setdefault("JWT_SECRET", "integration_test_secret_not_for_production")

# The suite makes far more requests per minute than a human would, and every
# request arrives from the same TestClient address. Leaving the limiter on would
# make these tests fail on their own traffic rather than on real defects. The
# limiter itself is covered by tests/unit/test_rate_limit.py.
# Must be set before app.config's settings cache is populated.
os.environ["RATE_LIMIT_ENABLED"] = "false"

from app.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.core import (  # noqa: E402
    Event,
    EventCorrection,
    EventSource,
    EventVersion,
    EventWeaponAssociation,
    RawReport,
    User,
)


def _database_available() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT PostGIS_Version()"))
        return True
    except Exception:  # noqa: BLE001
        return False


pytestmark = pytest.mark.skipif(
    not _database_available(),
    reason="PostgreSQL with PostGIS is not reachable; start the stack or set DATABASE_URL",
)


@pytest.fixture(scope="session")
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(autouse=True)
def clean_event_data(db):
    """Remove test-created rows before and after each test.

    Only touches rows this suite creates (titles prefixed with the marker), so
    running against a development database does not destroy real work.
    """
    yield
    _purge(db)




def _purge(db) -> None:
    events = db.query(Event).filter(Event.title.like(f"{TEST_MARKER}%")).all()
    for event in events:
        db.query(EventWeaponAssociation).filter(
            EventWeaponAssociation.event_id == event.id
        ).delete()
        db.query(EventCorrection).filter(EventCorrection.event_id == event.id).delete()
        db.query(EventVersion).filter(EventVersion.event_id == event.id).delete()
        db.query(EventSource).filter(EventSource.event_id == event.id).delete()
        db.query(RawReport).filter(RawReport.event_id == event.id).update({"event_id": None})
        db.delete(event)
    db.query(RawReport).filter(RawReport.title.like(f"{TEST_MARKER}%")).delete(
        synchronize_session=False
    )
    db.commit()


@pytest.fixture
def admin_token(client, db) -> str:
    """Return a bearer token, creating the first admin if the instance is fresh."""
    email = f"integration-{uuid.uuid4().hex[:8]}@example.test"
    password = "integration-test-password-123"

    status = client.get("/api/v1/admin/setup/status").json()
    if status["needs_setup"]:
        response = client.post(
            "/api/v1/admin/setup", json={"email": email, "password": password}
        )
        assert response.status_code == 200, response.text
        return response.json()["access_token"]

    # An admin already exists; create a session for a fresh user directly so the
    # test does not need to know an existing password.
    from app.core.auth import create_access_token, hash_password

    user = User(email=email, password_hash=hash_password(password), role="admin")
    db.add(user)
    db.commit()
    db.refresh(user)
    return create_access_token(subject=str(user.id), role=user.role)


@pytest.fixture
def auth_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}
