"""GDELT 2.0 Doc API collector.

Queries the public GDELT doc API for a configurable keyword set and stores
raw_reports. No API key required for the doc API.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone

import httpx
from sqlalchemy.orm import Session

from base import CollectorBase
from app.core.ssrf_guard import assert_safe_url

GDELT_DOC_API = "https://api.gdeltproject.org/api/v2/doc/doc"
KEYWORDS_PATH = os.environ.get("GDELT_KEYWORDS_PATH", "/app/data/seeds/gdelt_keywords.json")


class GDELTCollector(CollectorBase):
    name = "gdelt"
    source_type = "api"

    def __init__(self, db: Session, enabled: bool = True):
        super().__init__(db)
        self.enabled = enabled

    def _keywords(self) -> list[str]:
        if os.path.exists(KEYWORDS_PATH):
            with open(KEYWORDS_PATH, "r", encoding="utf-8") as fh:
                return json.load(fh)
        return ["armed conflict", "airstrike", "ceasefire"]

    def fetch(self) -> list[dict]:
        items = []
        assert_safe_url(GDELT_DOC_API)
        for keyword in self._keywords():
            params = {
                "query": keyword,
                "mode": "artlist",
                "format": "json",
                "maxrecords": 25,
                "sort": "datedesc",
            }
            try:
                resp = httpx.get(GDELT_DOC_API, params=params, timeout=20)
                if resp.status_code != 200:
                    continue
                data = resp.json()
            except Exception:
                continue
            for article in data.get("articles", []):
                items.append({"article": article, "keyword": keyword})
        return items

    def normalize(self, raw_item: dict) -> dict:
        article = raw_item["article"]
        title = article.get("title", "")
        url = article.get("url", "")
        seendate = article.get("seendate")
        published = None
        if seendate:
            try:
                published = datetime.strptime(seendate, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
            except ValueError:
                published = None
        content_hash = hashlib.sha256(f"{url}|{title}".encode("utf-8")).hexdigest()
        return {
            "collector_name": self.name,
            "title": title,
            "body": article.get("domain", ""),
            "url": url,
            "published_at": published,
            "content_hash": content_hash,
            "raw_metadata": {"keyword": raw_item["keyword"], "sourcecountry": article.get("sourcecountry")},
            "is_synthetic": False,
        }
