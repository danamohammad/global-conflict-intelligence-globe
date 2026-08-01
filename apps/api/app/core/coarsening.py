"""Coordinate coarsening for SENSITIVE/RESTRICTED locations.

Safety requirement: precise coordinates of sensitive military-adjacent
locations must be coarsened before public display. We snap the point to a
grid whose cell size approximates the requested radius, which both blurs the
exact position and produces stable, repeatable output for the same input.
This is NOT trajectory prediction or targeting data — it deliberately
degrades precision.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from app.models.core import SensitivityLevel

EARTH_RADIUS_M = 6_371_000.0


@dataclass
class CoarsenedPoint:
    latitude: float
    longitude: float
    accuracy_radius_m: int


def _grid_size_degrees(radius_m: float, latitude: float) -> tuple[float, float]:
    lat_deg = (radius_m / EARTH_RADIUS_M) * (180 / math.pi)
    lon_deg = lat_deg / max(math.cos(math.radians(latitude)), 1e-6)
    return lat_deg, lon_deg


def coarsen_coordinates(
    latitude: float,
    longitude: float,
    sensitivity: SensitivityLevel,
    sensitive_radius_m: int = 5000,
    restricted_radius_m: int = 25000,
) -> CoarsenedPoint:
    if sensitivity == SensitivityLevel.STANDARD:
        return CoarsenedPoint(latitude=latitude, longitude=longitude, accuracy_radius_m=0)

    radius_m = restricted_radius_m if sensitivity == SensitivityLevel.RESTRICTED else sensitive_radius_m
    lat_step, lon_step = _grid_size_degrees(radius_m, latitude)

    coarse_lat = round(latitude / lat_step) * lat_step if lat_step else latitude
    coarse_lon = round(longitude / lon_step) * lon_step if lon_step else longitude

    coarse_lat = max(-90.0, min(90.0, coarse_lat))
    coarse_lon = ((coarse_lon + 180) % 360) - 180

    return CoarsenedPoint(latitude=round(coarse_lat, 4), longitude=round(coarse_lon, 4), accuracy_radius_m=radius_m)
