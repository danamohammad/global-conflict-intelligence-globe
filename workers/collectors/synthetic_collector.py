"""Synthetic/manual fixture loader.

Ingests data/seeds/synthetic_events.json (clearly labeled SYNTHETIC) as
raw_reports so the processing pipeline can be exercised end-to-end without
any live network access. Every record produced is flagged is_synthetic=True
and titles are prefixed "[SYNTHETIC]" so they can never be mistaken for real
intelligence.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from base import CollectorBase

FIXTURES_PATH = os.environ.get("SYNTHETIC_SEED_PATH", "/app/data/seeds/synthetic_events.json")


class SyntheticCollector(CollectorBase):
    name = "synthetic_fixture"
    source_type = "fixture"

    def __init__(self, db: Session, enabled: bool = True):
        super().__init__(db)
        self.enabled = enabled

    def fetch(self) -> list[dict]:
        if not os.path.exists(FIXTURES_PATH):
            return []
        with open(FIXTURES_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data

    def normalize(self, raw_item: dict) -> dict:
        title = f"[SYNTHETIC] {raw_item['title']}"
        body = raw_item.get("body", "")
        content_hash = hashlib.sha256(f"synthetic|{raw_item['id']}".encode("utf-8")).hexdigest()
        published = None
        if raw_item.get("published_at"):
            published = datetime.fromisoformat(raw_item["published_at"]).astimezone(timezone.utc)
        return {
            "collector_name": self.name,
            "title": title,
            "body": body,
            "url": raw_item.get("url", f"synthetic://{raw_item['id']}"),
            "published_at": published,
            "content_hash": content_hash,
            "raw_metadata": {
                "place_hint": raw_item.get("place_hint"),
                "domain_hint": raw_item.get("domain_hint"),
                "weapon_hints": raw_item.get("weapon_hints", []),
            },
            "is_synthetic": True,
        }
