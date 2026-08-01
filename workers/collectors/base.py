"""Common collector interface.

Every collector (real or stub) implements CollectorBase so
GET /api/v1/system/collectors can enumerate all of them with real status,
per spec section 39. Stubs simply report health_status="not_configured" and
never make network calls.
"""
from __future__ import annotations

import abc
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.core import CollectorCheckpoint


class CollectorBase(abc.ABC):
    name: str = "base"
    source_type: str = "unknown"
    enabled: bool = False

    def __init__(self, db: Session):
        self.db = db

    def _get_or_create_checkpoint(self) -> CollectorCheckpoint:
        cp = self.db.query(CollectorCheckpoint).filter_by(collector_name=self.name).one_or_none()
        if not cp:
            cp = CollectorCheckpoint(collector_name=self.name, source_type=self.source_type, health_status="not_configured")
            self.db.add(cp)
            self.db.commit()
            self.db.refresh(cp)
        return cp

    def mark_disabled(self) -> None:
        cp = self._get_or_create_checkpoint()
        cp.health_status = "not_configured"
        self.db.commit()

    def mark_attempt(self) -> None:
        cp = self._get_or_create_checkpoint()
        cp.last_attempt_at = datetime.now(timezone.utc)
        self.db.commit()

    def mark_success(self, items_collected: int) -> None:
        cp = self._get_or_create_checkpoint()
        cp.last_success_at = datetime.now(timezone.utc)
        cp.health_status = "healthy"
        cp.items_collected_total = (cp.items_collected_total or 0) + items_collected
        self.db.commit()

    def mark_error(self, error: str) -> None:
        cp = self._get_or_create_checkpoint()
        cp.health_status = "error"
        cp.last_error = error[:2000]
        self.db.commit()

    @abc.abstractmethod
    def fetch(self) -> list[dict]:
        """Fetch raw items from the source. Returns list of dicts."""

    @abc.abstractmethod
    def normalize(self, raw_item: dict) -> dict:
        """Normalize a raw item into the raw_reports schema fields."""

    def run(self) -> int:
        if not self.enabled:
            self.mark_disabled()
            return 0
        self.mark_attempt()
        try:
            items = self.fetch()
            count = 0
            for item in items:
                normalized = self.normalize(item)
                if self._store(normalized):
                    count += 1
            self.mark_success(count)
            return count
        except Exception as exc:  # noqa: BLE001
            self.mark_error(str(exc))
            return 0

    def _store(self, normalized: dict) -> bool:
        from app.models.core import RawReport

        existing = self.db.query(RawReport).filter_by(content_hash=normalized["content_hash"]).one_or_none()
        if existing:
            return False
        report = RawReport(**normalized)
        self.db.add(report)
        self.db.commit()
        return True
