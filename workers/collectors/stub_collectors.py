"""Minimal stub collectors for named-but-not-built sources.

Per spec: Telegram, Bluesky, Mastodon, YouTube, ACLED, NASA FIRMS, aviation,
and AIS collectors are NOT implemented in the MVP. Each stub implements
CollectorBase cleanly so /api/v1/system/collectors can enumerate them with
health_status="not_configured" and never performs any network I/O.
"""
from __future__ import annotations

from base import CollectorBase


class _StubCollector(CollectorBase):
    enabled = False

    def fetch(self) -> list[dict]:
        return []

    def normalize(self, raw_item: dict) -> dict:
        return {}


class TelegramCollector(_StubCollector):
    name = "telegram"
    source_type = "social"


class BlueskyCollector(_StubCollector):
    name = "bluesky"
    source_type = "social"


class MastodonCollector(_StubCollector):
    name = "mastodon"
    source_type = "social"


class YouTubeCollector(_StubCollector):
    name = "youtube"
    source_type = "video"


class ACLEDCollector(_StubCollector):
    name = "acled"
    source_type = "structured"


class NASAFirmsCollector(_StubCollector):
    name = "nasa_firms"
    source_type = "satellite"


class AviationCollector(_StubCollector):
    name = "aviation"
    source_type = "tracking"


class AISCollector(_StubCollector):
    name = "ais"
    source_type = "tracking"


ALL_STUBS = [
    TelegramCollector,
    BlueskyCollector,
    MastodonCollector,
    YouTubeCollector,
    ACLEDCollector,
    NASAFirmsCollector,
    AviationCollector,
    AISCollector,
]
