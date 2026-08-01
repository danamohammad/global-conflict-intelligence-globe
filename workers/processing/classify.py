"""Stages 2 and 4: relevance classification and event-domain classification.

Deterministic keyword logic only. An optional LLM may later refine a
POSSIBLY_RELEVANT verdict, but per the safety policy no model output alone may
promote an event to CONFIRMED -- classification here only routes reports into
the review pipeline.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import urlparse

from rules import domain_keywords, relevance_rules
from app.core.text_utils import normalize_text

RELEVANT = "RELEVANT"
POSSIBLY_RELEVANT = "POSSIBLY_RELEVANT"
NOT_RELEVANT = "NOT_RELEVANT"
SPAM = "SPAM"
SATIRE = "SATIRE"

UNCLASSIFIED_DOMAIN = "unclassified"


@dataclass
class RelevanceResult:
    label: str
    matched_strong: list[str] = field(default_factory=list)
    matched_weak: list[str] = field(default_factory=list)
    matched_exclude: list[str] = field(default_factory=list)
    reason: str = ""


@dataclass
class DomainResult:
    domain: str
    confidence: float
    matched_terms: list[str] = field(default_factory=list)
    alternatives: list[tuple[str, int]] = field(default_factory=list)


def _hits(haystack: str, terms: list[str]) -> list[str]:
    return [t for t in terms if t and t in haystack]


def classify_relevance(title: str | None, body: str | None, url: str | None = None) -> RelevanceResult:
    rules = relevance_rules()
    text = normalize_text(f"{title or ''} {body or ''}").lower()

    if url:
        host = (urlparse(url).hostname or "").lower()
        if any(host == d or host.endswith("." + d) for d in rules["satire_domains"]):
            return RelevanceResult(label=SATIRE, reason="Publisher is on the known-satire list")

    if not text.strip():
        return RelevanceResult(label=NOT_RELEVANT, reason="Empty report text")

    strong = _hits(text, rules["strong"])
    weak = _hits(text, rules["weak"])
    excluded = _hits(text, rules["exclude"])

    if excluded and not strong:
        return RelevanceResult(
            label=NOT_RELEVANT,
            matched_weak=weak,
            matched_exclude=excluded,
            reason="Matched exclusion terms with no conflict-specific term",
        )
    if strong:
        return RelevanceResult(
            label=RELEVANT,
            matched_strong=strong,
            matched_weak=weak,
            matched_exclude=excluded,
            reason=f"Matched {len(strong)} conflict-specific term(s)",
        )
    if len(weak) >= 2:
        return RelevanceResult(
            label=POSSIBLY_RELEVANT,
            matched_weak=weak,
            reason=f"Matched {len(weak)} general security term(s), no specific event term",
        )
    return RelevanceResult(label=NOT_RELEVANT, matched_weak=weak, reason="No conflict-relevant terms matched")


def classify_domain(title: str | None, body: str | None, hint: str | None = None) -> DomainResult:
    """Assign an event domain. A collector-supplied hint wins only if it is a known domain."""
    keywords = domain_keywords()
    if hint and hint in keywords:
        return DomainResult(domain=hint, confidence=0.9, matched_terms=[f"hint:{hint}"])

    text = normalize_text(f"{title or ''} {body or ''}").lower()
    scores: dict[str, list[str]] = {}
    for domain, terms in keywords.items():
        matched = _hits(text, terms)
        if matched:
            scores[domain] = matched

    if not scores:
        return DomainResult(domain=UNCLASSIFIED_DOMAIN, confidence=0.0)

    ranked = sorted(scores.items(), key=lambda kv: len(kv[1]), reverse=True)
    best_domain, best_matches = ranked[0]
    total = sum(len(m) for m in scores.values())
    confidence = round(len(best_matches) / total, 3) if total else 0.0
    return DomainResult(
        domain=best_domain,
        confidence=confidence,
        matched_terms=best_matches,
        alternatives=[(d, len(m)) for d, m in ranked[1:]],
    )
