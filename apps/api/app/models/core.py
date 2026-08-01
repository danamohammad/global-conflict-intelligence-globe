"""Core SQLAlchemy models for the Global Conflict Intelligence Globe MVP.

Covers the Section 39 minimum-viable subset: events + provenance + review
workflow, raw report ingestion, actors/countries/weapons taxonomy, collector
health checkpoints, and admin users.
"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


def _now() -> datetime:
    return datetime.now(timezone.utc)


class EventStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    UNCONFIRMED = "UNCONFIRMED"
    DEVELOPING = "DEVELOPING"
    PROBABLE = "PROBABLE"
    CONFIRMED = "CONFIRMED"
    DISPUTED = "DISPUTED"
    RETRACTED = "RETRACTED"
    ARCHIVED = "ARCHIVED"


class SensitivityLevel(str, enum.Enum):
    STANDARD = "STANDARD"
    SENSITIVE = "SENSITIVE"
    RESTRICTED = "RESTRICTED"


class Country(Base):
    __tablename__ = "countries"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    iso2: Mapped[str] = mapped_column(String(2), unique=True, nullable=False)
    iso3: Mapped[str] = mapped_column(String(3), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    centroid_lat: Mapped[float] = mapped_column(Float, nullable=False)
    centroid_lon: Mapped[float] = mapped_column(Float, nullable=False)


class Actor(Base):
    __tablename__ = "actors"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    actor_type: Mapped[str] = mapped_column(String(100), nullable=False, default="unknown")
    country_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("countries.id"), nullable=True)
    aliases: Mapped[list] = mapped_column(JSON, default=list)


class WeaponSystem(Base):
    __tablename__ = "weapon_systems"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    origin_country_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("countries.id"), nullable=True)
    # Only populate with clearly-sourced public reference facts; leave blank otherwise.
    source_citation: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    aliases: Mapped[list["WeaponAlias"]] = relationship(back_populates="weapon", cascade="all, delete-orphan")


class WeaponAlias(Base):
    __tablename__ = "weapon_aliases"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    weapon_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("weapon_systems.id"), nullable=False)
    alias: Mapped[str] = mapped_column(String(300), nullable=False)

    weapon: Mapped[WeaponSystem] = relationship(back_populates="aliases")


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)  # rss, gdelt, synthetic, etc.
    url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    reliability_tier: Mapped[str] = mapped_column(String(50), default="unrated")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class CollectorCheckpoint(Base):
    __tablename__ = "collector_checkpoints"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    collector_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)
    health_status: Mapped[str] = mapped_column(String(30), default="not_configured")
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    checkpoint_data: Mapped[dict] = mapped_column(JSON, default=dict)
    items_collected_total: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class RawReport(Base):
    __tablename__ = "raw_reports"
    __table_args__ = (UniqueConstraint("content_hash", name="uq_raw_reports_content_hash"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    source_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sources.id"), nullable=True)
    collector_name: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    raw_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    processed: Mapped[bool] = mapped_column(Boolean, default=False)
    relevance_label: Mapped[str | None] = mapped_column(String(30), nullable=True)  # RELEVANT/NOT_RELEVANT/SPAM
    event_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("events.id"), nullable=True)


class Event(Base):
    __tablename__ = "events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False, default="unclassified")
    status: Mapped[EventStatus] = mapped_column(Enum(EventStatus, name="event_status"), default=EventStatus.UNCONFIRMED)
    confidence_score: Mapped[int] = mapped_column(Integer, default=0)
    confidence_breakdown: Mapped[dict] = mapped_column(JSON, default=dict)

    event_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    # Publication gate. Both must pass before an event is served publicly:
    #   is_published  - an analyst approved it (or AUTO_PUBLISH_ENABLED is on)
    #   publish_after - the safety publication delay has elapsed
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    publish_after: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    geom: Mapped[str | None] = mapped_column(Geometry(geometry_type="POINT", srid=4326), nullable=True)
    accuracy_radius_m: Mapped[int] = mapped_column(Integer, default=0)
    geolocation_method: Mapped[str | None] = mapped_column(String(50), nullable=True)
    sensitivity_level: Mapped[SensitivityLevel] = mapped_column(
        Enum(SensitivityLevel, name="sensitivity_level"), default=SensitivityLevel.STANDARD
    )

    country_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("countries.id"), nullable=True)

    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)

    sources: Mapped[list["EventSource"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    versions: Mapped[list["EventVersion"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    corrections: Mapped[list["EventCorrection"]] = relationship(back_populates="event", cascade="all, delete-orphan")
    weapon_associations: Mapped[list["EventWeaponAssociation"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )


class EventSource(Base):
    __tablename__ = "event_sources"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    event_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("events.id"), nullable=False)
    raw_report_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("raw_reports.id"), nullable=True)
    source_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sources.id"), nullable=True)
    url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    event: Mapped[Event] = relationship(back_populates="sources")


class EventVersion(Base):
    __tablename__ = "event_versions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    event_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("events.id"), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    changed_by: Mapped[str | None] = mapped_column(String(200), nullable=True)
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    event: Mapped[Event] = relationship(back_populates="versions")


class EventCorrection(Base):
    __tablename__ = "event_corrections"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    event_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("events.id"), nullable=False)
    field_name: Mapped[str] = mapped_column(String(100), nullable=False)
    old_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    corrected_by: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    event: Mapped[Event] = relationship(back_populates="corrections")


class EventWeaponAssociation(Base):
    __tablename__ = "event_weapon_associations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    event_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("events.id"), nullable=False)
    weapon_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("weapon_systems.id"), nullable=False)
    mention_text: Mapped[str | None] = mapped_column(String(300), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)

    event: Mapped[Event] = relationship(back_populates="weapon_associations")
    weapon: Mapped[WeaponSystem] = relationship()


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(300), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="reviewer")  # admin, reviewer
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
