"""Load reference seed data into the database.

Idempotent: every loader skips records that already exist, so this can run on
every startup without duplicating rows or overwriting analyst edits.

Deliberately conservative about the weapon catalog. Only clearly-attributed
public reference records are seeded, and no technical specification is invented
to fill a blank field -- see docs/weapon-data-policy.md.

Run inside the backend container:
    python /app/data/seeds/load_seeds.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SEEDS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SEEDS_DIR.parent.parent

# The `app` package lives with the API; support both the container layout and a
# local checkout so this script runs either way.
for candidate in ("/app/apps/api", str(REPO_ROOT / "apps" / "api")):
    if os.path.isdir(candidate) and candidate not in sys.path:
        sys.path.insert(0, candidate)

from app.database import SessionLocal  # noqa: E402
from app.models.core import Actor, Country, Source, WeaponAlias, WeaponSystem  # noqa: E402


def _read(name: str):
    path = SEEDS_DIR / name
    if not path.exists():
        print(f"  (skipped: {name} not present)")
        return []
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_countries(db) -> None:
    created = 0
    for record in _read("countries.json"):
        if db.query(Country).filter_by(iso2=record["iso2"]).one_or_none():
            continue
        db.add(Country(**record))
        created += 1
    db.commit()
    print(f"Countries: {created} created")


def load_actors(db) -> None:
    created = 0
    for record in _read("actors.json"):
        if db.query(Actor).filter_by(name=record["name"]).one_or_none():
            continue
        db.add(
            Actor(
                name=record["name"],
                actor_type=record.get("actor_type", "unknown"),
                aliases=record.get("aliases", []),
            )
        )
        created += 1
    db.commit()
    print(f"Actors: {created} created")


def load_sources(db) -> None:
    """Register the RSS source list so the admin dashboard can manage it."""
    created = 0
    for record in _read("sources.json"):
        if db.query(Source).filter_by(name=record["name"]).one_or_none():
            continue
        db.add(
            Source(
                name=record["name"],
                source_type=record.get("type", "rss"),
                url=record.get("url"),
                reliability_tier=record.get("reliability_tier", "unrated"),
                is_active=record.get("active", True),
            )
        )
        created += 1
    db.commit()
    print(f"Sources: {created} created")


def load_weapons(db) -> None:
    created = 0
    for record in _read("weapons.json"):
        if db.query(WeaponSystem).filter_by(name=record["name"]).one_or_none():
            continue

        origin = None
        if record.get("origin_iso2"):
            origin = db.query(Country).filter_by(iso2=record["origin_iso2"]).one_or_none()

        weapon = WeaponSystem(
            name=record["name"],
            category=record["category"],
            origin_country_id=origin.id if origin else None,
            # Left blank rather than invented when no citation exists.
            source_citation=record.get("source_citation"),
            notes=record.get("notes"),
        )
        db.add(weapon)
        db.flush()

        for alias in record.get("aliases", []):
            db.add(WeaponAlias(weapon_id=weapon.id, alias=alias))
        created += 1
    db.commit()
    print(f"Weapon systems: {created} created")


def main() -> None:
    db = SessionLocal()
    try:
        load_countries(db)
        load_actors(db)
        load_sources(db)
        load_weapons(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
