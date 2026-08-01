"""Stage 6: weapon identification by alias matching against the catalog.

Produces *candidates*, never confirmations. A match here sets an association
with an identification confidence and the exact phrase that triggered it, so a
reviewer can see why the system proposed it. Per the weapon-data policy, a
guessed system is never surfaced as a confirmed identification.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.text_utils import normalize_text

# An alias shorter than this is too generic to match safely on its own
# (e.g. a two-letter designator inside an unrelated word).
MIN_ALIAS_LENGTH = 3


@dataclass
class WeaponCandidate:
    weapon_id: str
    weapon_name: str
    category: str
    mention_text: str
    confidence: float
    matched_alias: str
    identification_status: str


def _identification_status(confidence: float) -> str:
    """Map a match score onto the published identification-certainty vocabulary."""
    if confidence >= 0.8:
        return "TYPE_REPORTED"
    if confidence >= 0.55:
        return "TYPE_SUSPECTED"
    if confidence > 0:
        return "FAMILY_SUSPECTED"
    return "UNKNOWN"


def _alias_confidence(alias: str, canonical_name: str, is_canonical: bool) -> float:
    """Longer, more specific aliases and exact canonical names score higher."""
    base = 0.8 if is_canonical else 0.6
    if len(alias) >= 8:
        base += 0.1
    elif len(alias) <= 4:
        base -= 0.15
    if alias.lower() == canonical_name.lower():
        base = max(base, 0.85)
    return round(min(base, 0.9), 3)


def match_weapons(
    title: str | None,
    body: str | None,
    catalog: list[dict],
    hints: list[str] | None = None,
) -> list[WeaponCandidate]:
    """Match report text against `catalog`.

    `catalog` entries are plain dicts so this stays unit-testable without a
    database: {"id", "name", "category", "aliases": [...]}.
    """
    text = normalize_text(f"{title or ''} {body or ''}").lower()
    hint_terms = {normalize_text(h).lower() for h in (hints or []) if h}
    if not text and not hint_terms:
        return []

    candidates: dict[str, WeaponCandidate] = {}

    for weapon in catalog:
        name = weapon.get("name") or ""
        aliases = list(weapon.get("aliases") or [])
        if name and name not in aliases:
            aliases.append(name)

        for alias in aliases:
            normalized_alias = normalize_text(alias).lower()
            if len(normalized_alias) < MIN_ALIAS_LENGTH:
                continue

            in_hints = normalized_alias in hint_terms
            # Word-boundary match so "M142" does not fire inside "M1420".
            in_text = bool(re.search(rf"(?<![\w-]){re.escape(normalized_alias)}(?![\w-])", text))
            if not (in_hints or in_text):
                continue

            confidence = _alias_confidence(normalized_alias, name, is_canonical=(alias == name))
            if in_hints:
                confidence = round(min(confidence + 0.05, 0.9), 3)

            weapon_id = str(weapon["id"])
            existing = candidates.get(weapon_id)
            if existing and existing.confidence >= confidence:
                continue
            candidates[weapon_id] = WeaponCandidate(
                weapon_id=weapon_id,
                weapon_name=name,
                category=weapon.get("category", "unknown"),
                mention_text=alias,
                confidence=confidence,
                matched_alias=normalized_alias,
                identification_status=_identification_status(confidence),
            )

    return sorted(candidates.values(), key=lambda c: c.confidence, reverse=True)
