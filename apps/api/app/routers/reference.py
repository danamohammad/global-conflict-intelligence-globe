"""Reference data: weapons, actors, countries, sources and the taxonomy.

The weapon catalog is informational and attribution-based. It stores what
public sources say, with the citation attached, and deliberately contains no
fabrication, employment or defeat guidance.
"""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.core import (
    Actor,
    Country,
    EventWeaponAssociation,
    Source,
    WeaponAlias,
    WeaponSystem,
)
from app.schemas.schemas import (
    ActorOut,
    CountryOut,
    SourceRegistryOut,
    WeaponDetailOut,
    WeaponOut,
)

router = APIRouter(prefix="/api/v1", tags=["reference"])

CATALOG_DISCLAIMER = (
    "Specifications are source-reported and may conflict between publications. Conflicting "
    "values are preserved rather than averaged, and no unpublished performance is calculated."
)

# Catalog categories that describe platforms rather than munitions.
PLATFORM_CATEGORIES = ("armor", "aircraft", "naval", "air_defense", "helicopter", "vehicle")


@router.get("/weapons", response_model=list[WeaponOut])
def list_weapons(
    db: Session = Depends(get_db),
    category: str | None = None,
    search: str | None = Query(None, max_length=100),
    limit: int = Query(200, ge=1, le=1000),
):
    stmt = select(WeaponSystem)
    if category:
        stmt = stmt.where(WeaponSystem.category == category)
    if search:
        stmt = stmt.where(WeaponSystem.name.ilike(f"%{search}%"))
    weapons = db.scalars(stmt.order_by(WeaponSystem.name).limit(limit)).all()
    return [WeaponOut.model_validate(w) for w in weapons]


@router.get("/weapons/{weapon_id}", response_model=WeaponDetailOut)
def get_weapon(weapon_id: UUID, db: Session = Depends(get_db)):
    weapon = db.get(WeaponSystem, weapon_id)
    if not weapon:
        raise HTTPException(status_code=404, detail="Weapon system not found")

    aliases = db.scalars(select(WeaponAlias.alias).where(WeaponAlias.weapon_id == weapon_id)).all()
    origin = db.get(Country, weapon.origin_country_id) if weapon.origin_country_id else None
    event_count = (
        db.scalar(
            select(func.count())
            .select_from(EventWeaponAssociation)
            .where(EventWeaponAssociation.weapon_id == weapon_id)
        )
        or 0
    )

    return WeaponDetailOut(
        id=weapon.id,
        name=weapon.name,
        category=weapon.category,
        source_citation=weapon.source_citation,
        notes=weapon.notes,
        aliases=list(aliases),
        origin_country=origin.name if origin else None,
        event_count=event_count,
        specifications_disclaimer=CATALOG_DISCLAIMER,
    )


@router.get(
    "/platforms",
    response_model=list[WeaponOut],
    summary="Military platforms (catalog entries in platform categories)",
)
def list_platforms(db: Session = Depends(get_db), limit: int = Query(200, ge=1, le=1000)):
    weapons = db.scalars(
        select(WeaponSystem)
        .where(WeaponSystem.category.in_(PLATFORM_CATEGORIES))
        .order_by(WeaponSystem.name)
        .limit(limit)
    ).all()
    return [WeaponOut.model_validate(w) for w in weapons]


@router.get("/platforms/{platform_id}", response_model=WeaponDetailOut)
def get_platform(platform_id: UUID, db: Session = Depends(get_db)):
    return get_weapon(platform_id, db)


@router.get("/actors", response_model=list[ActorOut])
def list_actors(
    db: Session = Depends(get_db),
    actor_type: str | None = None,
    limit: int = Query(200, ge=1, le=1000),
):
    stmt = select(Actor)
    if actor_type:
        stmt = stmt.where(Actor.actor_type == actor_type)
    actors = db.scalars(stmt.order_by(Actor.name).limit(limit)).all()
    return [
        ActorOut(id=a.id, name=a.name, actor_type=a.actor_type, aliases=list(a.aliases or []))
        for a in actors
    ]


@router.get("/actors/{actor_id}", response_model=ActorOut)
def get_actor(actor_id: UUID, db: Session = Depends(get_db)):
    actor = db.get(Actor, actor_id)
    if not actor:
        raise HTTPException(status_code=404, detail="Actor not found")
    return ActorOut(
        id=actor.id, name=actor.name, actor_type=actor.actor_type, aliases=list(actor.aliases or [])
    )


@router.get("/countries", response_model=list[CountryOut])
def list_countries(db: Session = Depends(get_db)):
    countries = db.scalars(select(Country).order_by(Country.name)).all()
    return [CountryOut.model_validate(c) for c in countries]


@router.get("/countries/{iso2}", response_model=CountryOut)
def get_country(iso2: str, db: Session = Depends(get_db)):
    country = db.scalar(select(Country).where(Country.iso2 == iso2.upper()))
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")
    return CountryOut.model_validate(country)


@router.get("/sources", response_model=list[SourceRegistryOut], summary="Registered source outlets")
def list_sources(db: Session = Depends(get_db), active_only: bool = True):
    stmt = select(Source)
    if active_only:
        stmt = stmt.where(Source.is_active.is_(True))
    sources = db.scalars(stmt.order_by(Source.name)).all()
    return [SourceRegistryOut.model_validate(s) for s in sources]
