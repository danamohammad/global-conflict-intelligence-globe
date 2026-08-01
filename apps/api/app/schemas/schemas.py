from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class SourceOut(BaseModel):
    id: UUID
    url: str | None = None
    added_at: datetime

    model_config = {"from_attributes": True}


class SourceGraphNode(BaseModel):
    report_id: str
    url: str | None
    publisher_host: str | None
    title: str | None


class SourceGraphEdge(BaseModel):
    from_report_id: str
    to_report_id: str
    relationship: str
    similarity: float


class SourceGraphOut(BaseModel):
    """How many *independent* families reported this, not how many articles exist."""

    total_reports: int
    independent_family_count: int
    nodes: list[SourceGraphNode]
    edges: list[SourceGraphEdge]


class CorrectionOut(BaseModel):
    id: UUID
    field_name: str
    old_value: str | None
    new_value: str | None
    reason: str
    corrected_by: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class EventVersionOut(BaseModel):
    id: UUID
    version_number: int
    snapshot: dict
    changed_by: str | None
    change_reason: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class EventWeaponOut(BaseModel):
    """A weapon *candidate*. identification_status is never TYPE_CONFIRMED here."""

    association_id: UUID
    weapon_id: UUID
    name: str
    category: str
    mention_text: str | None
    confidence: float
    identification_status: str
    source_citation: str | None = None
    specifications_disclaimer: str = (
        "Specifications are source-reported. Conflicting published values are preserved, "
        "not averaged, and no unpublished performance is calculated."
    )


class EventClaimOut(BaseModel):
    """A claim attributed to one report. Never presented as an established fact."""

    report_id: UUID
    claim_type: str
    attributed_to: str | None
    text: str
    url: str | None
    published_at: datetime | None


class EventOut(BaseModel):
    id: UUID
    title: str
    summary: str
    domain: str
    status: str
    confidence_score: int
    confidence_breakdown: dict
    event_time: datetime | None
    created_at: datetime
    updated_at: datetime
    latitude: float | None
    longitude: float | None
    accuracy_radius_m: int
    geolocation_method: str | None
    sensitivity_level: str
    is_synthetic: bool
    is_published: bool
    publish_after: datetime | None = None

    model_config = {"from_attributes": True}

    @field_validator("status", "sensitivity_level", mode="before")
    @classmethod
    def _enum_to_value(cls, value):
        return getattr(value, "value", value)


class EventListResponse(BaseModel):
    items: list[EventOut]
    total: int
    page: int
    page_size: int


class WeaponOut(BaseModel):
    id: UUID
    name: str
    category: str
    source_citation: str | None
    notes: str | None

    model_config = {"from_attributes": True}


class WeaponDetailOut(WeaponOut):
    aliases: list[str] = Field(default_factory=list)
    origin_country: str | None = None
    event_count: int = 0
    specifications_disclaimer: str = (
        "Specifications are source-reported. This catalog is informational and contains no "
        "fabrication, employment or defeat guidance."
    )


class ActorOut(BaseModel):
    id: UUID
    name: str
    actor_type: str
    aliases: list[str] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class CountryOut(BaseModel):
    id: UUID
    iso2: str
    iso3: str
    name: str
    centroid_lat: float
    centroid_lon: float

    model_config = {"from_attributes": True}


class SourceRegistryOut(BaseModel):
    id: UUID
    name: str
    source_type: str
    url: str | None
    reliability_tier: str | None
    is_active: bool

    model_config = {"from_attributes": True}


class CollectorStatusOut(BaseModel):
    collector_name: str
    source_type: str
    health_status: str
    last_success_at: datetime | None
    last_attempt_at: datetime | None
    items_collected_total: int
    last_error: str | None = None


class StatisticsOut(BaseModel):
    total_published_events: int
    by_status: dict[str, int]
    by_domain: dict[str, int]
    synthetic_events: int
    raw_reports_total: int
    raw_reports_unprocessed: int
    last_ingestion_at: datetime | None
    generated_at: datetime


class TimelineBucket(BaseModel):
    bucket_start: datetime
    count: int


class TimelineOut(BaseModel):
    interval: str
    buckets: list[TimelineBucket]


class ClusterOut(BaseModel):
    latitude: float
    longitude: float
    count: int
    max_confidence: int
    domains: list[str]


class AdminSetupRequest(BaseModel):
    email: str
    password: str = Field(min_length=12, description="Minimum 12 characters; no default password exists.")


class AdminLoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ReviewActionRequest(BaseModel):
    reason: str | None = None
    new_status: str | None = None


class CorrectionRequest(BaseModel):
    field_name: str
    new_value: str
    reason: str = Field(min_length=3)


class LocationUpdateRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy_radius_m: int = Field(ge=0, le=1_000_000)
    reason: str = Field(min_length=3)


class WeaponAssociationRequest(BaseModel):
    weapon_id: UUID
    mention_text: str | None = None
    confidence: float = Field(default=0.5, ge=0.0, le=0.9)


class PublicationDelayRequest(BaseModel):
    delay_minutes: int = Field(ge=0, le=10_080)
    reason: str = Field(min_length=3)


class ManualEventRequest(BaseModel):
    title: str = Field(min_length=3, max_length=500)
    summary: str = Field(min_length=3)
    domain: str = "unclassified"
    event_time: datetime | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    accuracy_radius_m: int = Field(default=0, ge=0, le=1_000_000)
    source_urls: list[str] = Field(default_factory=list, max_length=25)
    is_synthetic: bool = False
