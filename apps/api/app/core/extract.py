"""Stage 3: entity and claim extraction.

Everything produced here is a *reported claim* attributed to the report it came
from. Nothing in this module converts a statement into a fact -- the attribution
phrase and certainty language are preserved precisely so the interface can keep
"X said Y" distinct from "Y happened".
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.core.text_utils import normalize_text

# "according to X", "X said", "X claimed", "sources told"
# The trigger phrase is case-insensitive (it can open a sentence), but the
# captured source name must stay capitalised so we don't scoop up prose.
_ATTRIBUTION = re.compile(
    r"(?i:according to|citing|quoted by|as reported by)\s+([A-Z][\w'’.\- ]{2,60})"
    r"|([A-Z][\w'’.\- ]{2,60})\s+(?i:said|claimed|announced|reported|stated|alleged)",
)

_ANONYMOUS = re.compile(
    r"\b(?:anonymous|unnamed|who (?:spoke|asked) (?:on condition of anonymity|not to be named)"
    r"|a source (?:close to|familiar with)|officials? speaking on condition)\b",
    re.IGNORECASE,
)

_HEDGE = re.compile(
    r"\b(?:reportedly|allegedly|unconfirmed|claimed|purportedly|appears to|it is unclear"
    r"|could not be independently verified|no independent confirmation)\b",
    re.IGNORECASE,
)

_DENIAL = re.compile(
    r"\b(?:denied|denies|rejected the claim|dismissed the report|no such|refuted)\b",
    re.IGNORECASE,
)

_RETRACTION = re.compile(
    r"\b(?:retracted|withdrew the report|correction:|editor'?s note:|an earlier version)\b",
    re.IGNORECASE,
)

_CASUALTIES = re.compile(
    r"\b(?:at least\s+)?(\d{1,5})\s+(?:people\s+)?(killed|dead|died|wounded|injured|casualties|missing)\b",
    re.IGNORECASE,
)

_DAMAGE = re.compile(
    r"\b(damaged|destroyed|struck|hit|set (?:on )?fire|collapsed|leveled|levelled)\b",
    re.IGNORECASE,
)

_INFRASTRUCTURE = re.compile(
    r"\b(hospital|school|power (?:plant|station|grid)|substation|airport|airbase|air base|port|refinery"
    r"|pipeline|bridge|water treatment|telecom|residential building|market)\b",
    re.IGNORECASE,
)

_CIVILIAN = re.compile(r"\b(civilian|civilians|children|residential|non-combatant)\b", re.IGNORECASE)


@dataclass
class CasualtyClaim:
    count: int
    category: str
    phrase: str


@dataclass
class ExtractionResult:
    attributions: list[str] = field(default_factory=list)
    has_anonymous_source: bool = False
    hedging_terms: list[str] = field(default_factory=list)
    denial_terms: list[str] = field(default_factory=list)
    retraction_terms: list[str] = field(default_factory=list)
    casualty_claims: list[CasualtyClaim] = field(default_factory=list)
    damage_terms: list[str] = field(default_factory=list)
    infrastructure_terms: list[str] = field(default_factory=list)
    civilian_impact_reported: bool = False

    def as_dict(self) -> dict:
        return {
            "attributions": self.attributions,
            "has_anonymous_source": self.has_anonymous_source,
            "hedging_terms": self.hedging_terms,
            "denial_terms": self.denial_terms,
            "retraction_terms": self.retraction_terms,
            "casualty_claims": [
                {"count": c.count, "category": c.category, "phrase": c.phrase} for c in self.casualty_claims
            ],
            "damage_terms": self.damage_terms,
            "infrastructure_terms": self.infrastructure_terms,
            "civilian_impact_reported": self.civilian_impact_reported,
        }


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        key = value.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(value.strip())
    return out


def extract_claims(title: str | None, body: str | None) -> ExtractionResult:
    text = normalize_text(f"{title or ''}. {body or ''}")
    if not text.strip():
        return ExtractionResult()

    attributions = []
    for match in _ATTRIBUTION.finditer(text):
        attributions.append((match.group(1) or match.group(2) or "").strip(" .,"))

    casualties = [
        CasualtyClaim(count=int(count), category=category.lower(), phrase=match.group(0))
        for match in _CASUALTIES.finditer(text)
        for count, category in [match.groups()]
    ]

    return ExtractionResult(
        attributions=_dedupe(attributions)[:10],
        has_anonymous_source=bool(_ANONYMOUS.search(text)),
        hedging_terms=_dedupe(m.group(0) for m in _HEDGE.finditer(text)),
        denial_terms=_dedupe(m.group(0) for m in _DENIAL.finditer(text)),
        retraction_terms=_dedupe(m.group(0) for m in _RETRACTION.finditer(text)),
        casualty_claims=casualties,
        damage_terms=_dedupe(m.group(1) for m in _DAMAGE.finditer(text)),
        infrastructure_terms=_dedupe(m.group(1) for m in _INFRASTRUCTURE.finditer(text)),
        civilian_impact_reported=bool(_CIVILIAN.search(text)),
    )
