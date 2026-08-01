"""Loader for the editable, file-backed rule sets used by the pipeline.

Rules live in data/aliases/*.json and data/seeds/*.json so an operator can edit
matching behaviour without a rebuild. Paths resolve from DATA_DIR when set
(the containers set it to /app/data), otherwise from the repository layout so
tests and local runs work unchanged.
"""
from __future__ import annotations

import functools
import json
import os
from pathlib import Path

from app.core.text_utils import normalize_text

_REPO_DATA = Path(__file__).resolve().parents[2] / "data"


def _match_key(term: str) -> str:
    """Rule terms must be folded exactly like report text, or non-Latin
    scripts never match (e.g. Arabic "غارة جوية" folds ة->ه on both sides)."""
    return normalize_text(term).lower()


def data_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", str(_REPO_DATA)))


def _load(relative: str) -> dict | list:
    path = data_dir() / relative
    if not path.exists():
        return {} if relative.endswith(".json") and "keywords" in relative else []
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


@functools.lru_cache(maxsize=None)
def domain_keywords() -> dict[str, list[str]]:
    """Flatten the per-language keyword lists into {domain: [lowercased terms]}."""
    raw = _load("aliases/domain_keywords.json")
    domains = raw.get("domains", {}) if isinstance(raw, dict) else {}
    flat: dict[str, list[str]] = {}
    for domain, by_language in domains.items():
        terms: list[str] = []
        for language_terms in by_language.values():
            terms.extend(_match_key(t) for t in language_terms)
        flat[domain] = terms
    return flat


@functools.lru_cache(maxsize=None)
def relevance_rules() -> dict:
    raw = _load("aliases/relevance_rules.json")
    if not isinstance(raw, dict):
        raw = {}
    return {
        "strong": [_match_key(t) for t in raw.get("strong", [])],
        "weak": [_match_key(t) for t in raw.get("weak", [])],
        "exclude": [_match_key(t) for t in raw.get("exclude", [])],
        "satire_domains": [d.lower() for d in raw.get("satire_domains", [])],
    }


@functools.lru_cache(maxsize=None)
def gazetteer() -> list[dict]:
    raw = _load("seeds/gazetteer_cities.json")
    return raw if isinstance(raw, list) else []


@functools.lru_cache(maxsize=None)
def countries() -> list[dict]:
    raw = _load("seeds/countries.json")
    return raw if isinstance(raw, list) else []


def reset_cache() -> None:
    """Drop cached rule sets (used by tests and the admin 'reload rules' action)."""
    domain_keywords.cache_clear()
    relevance_rules.cache_clear()
    gazetteer.cache_clear()
    countries.cache_clear()
