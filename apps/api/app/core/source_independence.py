"""Source-independence graph: distinguishes corroboration from repetition.

Ten outlets running the same wire copy are one source family, not ten
confirmations. This module groups an event's reports into independent families
by publisher host and by near-duplicate text, and it is what the confidence
score consumes -- so copied reporting can never inflate a score.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import urlparse

from app.core.text_utils import jaccard, normalize_text, shingle_set

# Above this text overlap two reports are treated as the same copy.
COPY_SIMILARITY_THRESHOLD = 0.55

# Hosts that syndicate to many outlets: reports citing them collapse together.
WIRE_HOSTS = {"reuters.com", "apnews.com", "afp.com", "bloomberg.com", "upi.com"}

# Relationship vocabulary exposed in the event source graph.
ORIGINAL = "ORIGINAL"
SYNDICATED_COPY = "SYNDICATED_COPY"
SAME_PUBLISHER = "SAME_PUBLISHER"


@dataclass
class ReportRef:
    id: str
    url: str | None
    title: str | None
    body: str | None


@dataclass
class SourceRelationship:
    from_report_id: str
    to_report_id: str
    relationship: str
    similarity: float = 0.0


@dataclass
class IndependenceResult:
    total_reports: int
    independent_family_count: int
    families: list[list[str]] = field(default_factory=list)
    relationships: list[SourceRelationship] = field(default_factory=list)
    hosts: list[str] = field(default_factory=list)


def registrable_host(url: str | None) -> str | None:
    """Best-effort publisher host, dropping a leading www and any subdomain noise."""
    if not url:
        return None
    host = (urlparse(url).hostname or "").lower()
    if not host:
        return None
    if host.startswith("www."):
        host = host[4:]
    parts = host.split(".")
    # Keep the last two labels for common TLDs, three for things like co.uk.
    if len(parts) >= 3 and parts[-2] in {"co", "com", "org", "net", "gov", "ac"}:
        return ".".join(parts[-3:])
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return host


class _UnionFind:
    def __init__(self, keys: list[str]) -> None:
        self.parent = {k: k for k in keys}

    def find(self, key: str) -> str:
        while self.parent[key] != key:
            self.parent[key] = self.parent[self.parent[key]]
            key = self.parent[key]
        return key

    def union(self, a: str, b: str) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def analyze_independence(reports: list[ReportRef]) -> IndependenceResult:
    if not reports:
        return IndependenceResult(total_reports=0, independent_family_count=0)

    ids = [r.id for r in reports]
    union = _UnionFind(ids)
    relationships: list[SourceRelationship] = []

    hosts = {r.id: registrable_host(r.url) for r in reports}
    shingles = {r.id: shingle_set(f"{r.title or ''} {r.body or ''}") for r in reports}
    titles = {r.id: normalize_text(r.title or "").lower() for r in reports}

    for i, left in enumerate(reports):
        for right in reports[i + 1 :]:
            left_host, right_host = hosts[left.id], hosts[right.id]

            if left_host and left_host == right_host:
                union.union(left.id, right.id)
                relationships.append(
                    SourceRelationship(left.id, right.id, SAME_PUBLISHER, similarity=1.0)
                )
                continue

            if left_host in WIRE_HOSTS and right_host in WIRE_HOSTS:
                union.union(left.id, right.id)
                relationships.append(SourceRelationship(left.id, right.id, SYNDICATED_COPY, similarity=1.0))
                continue

            similarity = jaccard(shingles[left.id], shingles[right.id])
            identical_title = bool(titles[left.id]) and titles[left.id] == titles[right.id]
            if similarity >= COPY_SIMILARITY_THRESHOLD or identical_title:
                union.union(left.id, right.id)
                relationships.append(
                    SourceRelationship(
                        left.id,
                        right.id,
                        SYNDICATED_COPY,
                        similarity=round(max(similarity, 1.0 if identical_title else 0.0), 3),
                    )
                )

    grouped: dict[str, list[str]] = {}
    for report_id in ids:
        grouped.setdefault(union.find(report_id), []).append(report_id)

    return IndependenceResult(
        total_reports=len(reports),
        independent_family_count=len(grouped),
        families=list(grouped.values()),
        relationships=relationships,
        hosts=sorted({h for h in hosts.values() if h}),
    )
