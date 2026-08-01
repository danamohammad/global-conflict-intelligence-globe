"""Stage 1 preprocessing: sanitize, normalize and fingerprint report text.

Deliberately deterministic and dependency-light so the pipeline works with
LLM_PROVIDER=rules and no model available. Original source text is never
overwritten by these helpers -- callers keep the raw value and use the
normalized form only for matching.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata

import bleach

# Arabic/Persian presentation and diacritic characters that add no matching
# value but break naive string comparison.
_ARABIC_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭ]")

# Arabic-Indic and Extended Arabic-Indic digits -> ASCII digits.
_DIGIT_MAP = {ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}
_DIGIT_MAP.update(
    {ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")}
)

# Letter forms that vary by orthography (Persian vs Arabic keyboards).
_LETTER_MAP = {
    "أ": "ا",  # alef with hamza above -> alef
    "إ": "ا",  # alef with hamza below -> alef
    "آ": "ا",  # alef madda -> alef
    "ى": "ي",  # alef maksura -> yeh
    "ی": "ي",  # farsi yeh -> yeh
    "ة": "ه",  # teh marbuta -> heh
    "ک": "ك",  # keheh -> kaf
}

_WHITESPACE = re.compile(r"\s+")

# Script ranges used for cheap, dependency-free language detection. This is a
# script hint, not a full language identifier; it is stored as such.
_SCRIPT_RANGES = [
    ("he", (0x0590, 0x05FF)),
    ("ar", (0x0600, 0x06FF)),  # covers Arabic, Persian, Kurdish Sorani script
    ("ru", (0x0400, 0x04FF)),
]


def sanitize_html(value: str | None) -> str:
    """Strip all markup. Feed content is untrusted and must never be rendered raw."""
    if not value:
        return ""
    return bleach.clean(value, tags=[], attributes={}, strip=True)


def normalize_text(value: str | None) -> str:
    """Unicode NFKC + Arabic-script folding + digit folding + whitespace collapse."""
    if not value:
        return ""
    text = unicodedata.normalize("NFKC", value)
    text = _ARABIC_DIACRITICS.sub("", text)
    text = text.translate(_DIGIT_MAP)
    for src, dst in _LETTER_MAP.items():
        text = text.replace(src, dst)
    text = _WHITESPACE.sub(" ", text)
    return text.strip()


def detect_language(value: str) -> str:
    """Return a coarse language/script hint: he, ar, ru, tr or en.

    Only a hint. Persian, Kurdish Sorani and Arabic share a script and are all
    reported as "ar" here; the original text is preserved so a real detector
    can refine this later without data loss.
    """
    if not value:
        return "und"
    counts = {code: 0 for code, _ in _SCRIPT_RANGES}
    latin = 0
    for ch in value:
        cp = ord(ch)
        for code, (lo, hi) in _SCRIPT_RANGES:
            if lo <= cp <= hi:
                counts[code] += 1
                break
        else:
            if ch.isalpha():
                latin += 1
    best = max(counts, key=lambda k: counts[k])
    if counts[best] > latin:
        return best
    # Turkish-specific letters only, and deliberately without IGNORECASE:
    # Python's case folding treats dotless "ı" as equivalent to ASCII "i",
    # which would tag ordinary English text as Turkish.
    if latin and re.search(r"[ğışĞİŞ]", value):
        return "tr"
    return "en" if latin else "und"


def content_fingerprint(*parts: str) -> str:
    """Stable SHA-256 over normalized parts, used for dedupe and copy detection."""
    joined = "|".join(normalize_text(p).lower() for p in parts if p)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def shingle_set(value: str, size: int = 5) -> set[str]:
    """Word shingles used to detect syndicated/copied article bodies."""
    words = normalize_text(value).lower().split()
    if len(words) < size:
        return {" ".join(words)} if words else set()
    return {" ".join(words[i : i + size]) for i in range(len(words) - size + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)
