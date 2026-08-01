"""RSS/Atom collector.

Fetches from a configurable source list (data/seeds/sources.json), parses
with feedparser, stores raw_reports, dedupes via content hash, and respects
ETag/Last-Modified when the feed server provides them.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone

import feedparser
import httpx
from sqlalchemy.orm import Session

from base import CollectorBase
from app.core.ssrf_guard import assert_safe_url

SEEDS_PATH = os.environ.get("SOURCES_SEED_PATH", "/app/data/seeds/sources.json")


def _content_hash(url: str, title: str) -> str:
    return hashlib.sha256(f"{url}|{title}".encode("utf-8")).hexdigest()


class RSSCollector(CollectorBase):
    name = "rss"
    source_type = "rss"

    def __init__(self, db: Session, enabled: bool = True):
        super().__init__(db)
        self.enabled = enabled
        self._etag_cache: dict[str, dict] = {}

    def _load_sources(self) -> list[dict]:
        if not os.path.exists(SEEDS_PATH):
            return []
        with open(SEEDS_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return [s for s in data if s.get("type") == "rss" and s.get("active", True)]

    def fetch(self) -> list[dict]:
        items = []
        for source in self._load_sources():
            url = source["url"]
            try:
                assert_safe_url(url)
            except Exception:
                continue
            headers = {}
            cached = self._etag_cache.get(url, {})
            if cached.get("etag"):
                headers["If-None-Match"] = cached["etag"]
            if cached.get("last_modified"):
                headers["If-Modified-Since"] = cached["last_modified"]
            try:
                resp = httpx.get(url, headers=headers, timeout=15, follow_redirects=True)
            except Exception:
                continue
            if resp.status_code == 304:
                continue
            if resp.status_code != 200:
                continue
            self._etag_cache[url] = {
                "etag": resp.headers.get("ETag"),
                "last_modified": resp.headers.get("Last-Modified"),
            }
            parsed = feedparser.parse(resp.text)
            for entry in parsed.entries:
                items.append({"entry": entry, "source_name": source.get("name", url), "source_url": url})
        return items

    def normalize(self, raw_item: dict) -> dict:
        entry = raw_item["entry"]
        title = entry.get("title", "")
        link = entry.get("link", "")
        summary = entry.get("summary", "")
        published = None
        if entry.get("published_parsed"):
            published = datetime(*entry["published_parsed"][:6], tzinfo=timezone.utc)
        return {
            "collector_name": self.name,
            "title": title,
            "body": summary,
            "url": link,
            "published_at": published,
            "content_hash": _content_hash(link or title, title),
            "raw_metadata": {"source_name": raw_item["source_name"], "source_url": raw_item["source_url"]},
            "is_synthetic": False,
        }
