"""Stage 5: geolocation with an explicit, honest accuracy radius.

Resolution order (highest precision first):
  1. explicit coordinates present in the text
  2. a collector-supplied structured place hint
  3. named-place match against the gazetteer
  4. country-name match -> country centroid (last resort)

Every result carries accuracy_radius_m and a precision class. A vague phrase is
never resolved to a falsely exact point: the radius widens instead. When
nothing matches, the method is "none" and no coordinates are produced -- the
pipeline never fabricates a location.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from rules import countries, gazetteer
from app.core.text_utils import normalize_text

# Precision classes and the accuracy radius each implies, in metres.
PRECISION_RADIUS_M = {
    "EXACT": 500,
    "CITY": 10_000,
    "ADMIN": 50_000,
    "COUNTRY": 250_000,
    "NONE": 0,
}

# "31.5017, 34.4668" or "31.5017N 34.4668E"
_DECIMAL_PAIR = re.compile(
    r"(?<![\d.])(-?\d{1,2}(?:\.\d{1,6}))\s*°?\s*([NS])?\s*[,;/ ]\s*(-?\d{1,3}(?:\.\d{1,6}))\s*°?\s*([EW])?(?![\d.])",
    re.IGNORECASE,
)


@dataclass
class GeolocationResult:
    latitude: float | None
    longitude: float | None
    accuracy_radius_m: int
    method: str
    precision_class: str
    matched_place: str | None = None
    country_iso2: str | None = None
    confidence: float = 0.0

    @property
    def located(self) -> bool:
        return self.latitude is not None and self.longitude is not None


NOT_LOCATED = GeolocationResult(
    latitude=None,
    longitude=None,
    accuracy_radius_m=0,
    method="none",
    precision_class="NONE",
    confidence=0.0,
)


def valid_coordinates(lat: float | None, lon: float | None) -> bool:
    if lat is None or lon is None:
        return False
    return -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0


def _explicit_coordinates(text: str) -> GeolocationResult | None:
    match = _DECIMAL_PAIR.search(text)
    if not match:
        return None
    lat_raw, lat_hemi, lon_raw, lon_hemi = match.groups()
    try:
        lat, lon = float(lat_raw), float(lon_raw)
    except ValueError:
        return None
    if lat_hemi and lat_hemi.upper() == "S":
        lat = -abs(lat)
    if lon_hemi and lon_hemi.upper() == "W":
        lon = -abs(lon)
    if not valid_coordinates(lat, lon):
        return None
    return GeolocationResult(
        latitude=lat,
        longitude=lon,
        accuracy_radius_m=PRECISION_RADIUS_M["EXACT"],
        method="explicit_coordinates",
        precision_class="EXACT",
        matched_place=match.group(0),
        confidence=0.95,
    )


def _gazetteer_lookup(name: str) -> dict | None:
    target = normalize_text(name).lower()
    if not target:
        return None
    for city in gazetteer():
        if normalize_text(city["name"]).lower() == target:
            return city
    return None


def _named_place(text: str, method: str = "named_place") -> GeolocationResult | None:
    lowered = normalize_text(text).lower()
    matches = []
    for city in gazetteer():
        city_name = normalize_text(city["name"]).lower()
        if not city_name:
            continue
        if re.search(rf"(?<!\w){re.escape(city_name)}(?!\w)", lowered):
            matches.append(city)
    if not matches:
        return None
    # Prefer the longest name: "Gaza City" should beat a bare "Gaza" entry.
    best = max(matches, key=lambda c: len(c["name"]))
    return GeolocationResult(
        latitude=float(best["lat"]),
        longitude=float(best["lon"]),
        accuracy_radius_m=PRECISION_RADIUS_M["CITY"],
        method=method,
        precision_class="CITY",
        matched_place=best["name"],
        country_iso2=best.get("country_iso2"),
        # A single unqualified city name is a weak locator; say so.
        confidence=0.6 if len(matches) == 1 else 0.4,
    )


def _country_centroid(text: str) -> GeolocationResult | None:
    lowered = normalize_text(text).lower()
    for country in countries():
        name = normalize_text(country["name"]).lower()
        if name and re.search(rf"(?<!\w){re.escape(name)}(?!\w)", lowered):
            return GeolocationResult(
                latitude=float(country["centroid_lat"]),
                longitude=float(country["centroid_lon"]),
                accuracy_radius_m=PRECISION_RADIUS_M["COUNTRY"],
                method="country_centroid",
                precision_class="COUNTRY",
                matched_place=country["name"],
                country_iso2=country["iso2"],
                confidence=0.2,
            )
    return None


def geolocate(title: str | None, body: str | None, place_hint: str | None = None) -> GeolocationResult:
    text = f"{title or ''} {body or ''}"

    explicit = _explicit_coordinates(text)
    if explicit:
        return explicit

    if place_hint:
        city = _gazetteer_lookup(place_hint)
        if city:
            return GeolocationResult(
                latitude=float(city["lat"]),
                longitude=float(city["lon"]),
                accuracy_radius_m=PRECISION_RADIUS_M["CITY"],
                method="gazetteer_city",
                precision_class="CITY",
                matched_place=city["name"],
                country_iso2=city.get("country_iso2"),
                confidence=0.75,
            )

    named = _named_place(text)
    if named:
        return named

    country = _country_centroid(text)
    if country:
        return country

    return NOT_LOCATED
