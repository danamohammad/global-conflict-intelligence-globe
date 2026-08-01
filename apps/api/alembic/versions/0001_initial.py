"""Initial schema: PostGIS, taxonomy, ingestion, events, provenance, users.

Revision ID: 0001_initial
Revises:
Create Date: 2026-08-01
"""
from __future__ import annotations

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


EVENT_STATUS_VALUES = (
    "DRAFT",
    "UNCONFIRMED",
    "DEVELOPING",
    "PROBABLE",
    "CONFIRMED",
    "DISPUTED",
    "RETRACTED",
    "ARCHIVED",
)
SENSITIVITY_LEVEL_VALUES = ("STANDARD", "SENSITIVE", "RESTRICTED")

# Created once, explicitly, before any table that uses them.
EVENT_STATUS_TYPE = postgresql.ENUM(*EVENT_STATUS_VALUES, name="event_status")
SENSITIVITY_LEVEL_TYPE = postgresql.ENUM(*SENSITIVITY_LEVEL_VALUES, name="sensitivity_level")

# Column-level references with create_type=False. Without this, create_table
# emits its own unconditional CREATE TYPE and collides with the explicit
# creation above.
EVENT_STATUS = postgresql.ENUM(*EVENT_STATUS_VALUES, name="event_status", create_type=False)
SENSITIVITY_LEVEL = postgresql.ENUM(
    *SENSITIVITY_LEVEL_VALUES, name="sensitivity_level", create_type=False
)


def upgrade() -> None:
    # PostGIS is required for the geometry column and spatial index.
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    bind = op.get_bind()
    EVENT_STATUS_TYPE.create(bind, checkfirst=True)
    SENSITIVITY_LEVEL_TYPE.create(bind, checkfirst=True)

    op.create_table(
        "countries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("iso2", sa.String(2), nullable=False, unique=True),
        sa.Column("iso3", sa.String(3), nullable=False, unique=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("centroid_lat", sa.Float(), nullable=False),
        sa.Column("centroid_lon", sa.Float(), nullable=False),
    )

    op.create_table(
        "actors",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("actor_type", sa.String(100), nullable=False, server_default="unknown"),
        sa.Column("country_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("countries.id"), nullable=True),
        sa.Column("aliases", sa.JSON(), nullable=True),
    )
    op.create_index("ix_actors_name", "actors", ["name"])

    op.create_table(
        "weapon_systems",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("category", sa.String(100), nullable=False),
        sa.Column("origin_country_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("countries.id"), nullable=True),
        sa.Column("source_citation", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
    )
    op.create_index("ix_weapon_systems_name", "weapon_systems", ["name"])

    op.create_table(
        "weapon_aliases",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "weapon_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("weapon_systems.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("alias", sa.String(300), nullable=False),
    )
    op.create_index("ix_weapon_aliases_alias", "weapon_aliases", ["alias"])

    op.create_table(
        "sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("source_type", sa.String(50), nullable=False),
        sa.Column("url", sa.String(1000), nullable=True),
        sa.Column("reliability_tier", sa.String(50), nullable=True, server_default="unrated"),
        sa.Column("is_active", sa.Boolean(), nullable=True, server_default=sa.true()),
    )

    op.create_table(
        "collector_checkpoints",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("collector_name", sa.String(100), nullable=False, unique=True),
        sa.Column("source_type", sa.String(50), nullable=False),
        sa.Column("health_status", sa.String(30), nullable=True, server_default="not_configured"),
        sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("checkpoint_data", sa.JSON(), nullable=True),
        sa.Column("items_collected_total", sa.Integer(), nullable=True, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(300), nullable=False),
        sa.Column("role", sa.String(50), nullable=True, server_default="reviewer"),
        sa.Column("is_active", sa.Boolean(), nullable=True, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("domain", sa.String(100), nullable=False, server_default="unclassified"),
        sa.Column("status", EVENT_STATUS, nullable=True, server_default="UNCONFIRMED"),
        sa.Column("confidence_score", sa.Integer(), nullable=True, server_default="0"),
        sa.Column("confidence_breakdown", sa.JSON(), nullable=True),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("publish_after", sa.DateTime(timezone=True), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column(
            "geom",
            geoalchemy2.types.Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=True,
        ),
        sa.Column("accuracy_radius_m", sa.Integer(), nullable=True, server_default="0"),
        sa.Column("geolocation_method", sa.String(50), nullable=True),
        sa.Column("sensitivity_level", SENSITIVITY_LEVEL, nullable=True, server_default="STANDARD"),
        sa.Column("country_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("countries.id"), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=True, server_default=sa.false()),
    )
    op.create_index("ix_events_event_time", "events", ["event_time"])
    op.create_index("ix_events_status", "events", ["status"])
    op.create_index("ix_events_domain", "events", ["domain"])
    op.create_index("ix_events_publish_after", "events", ["publish_after"])
    op.create_index("ix_events_is_published", "events", ["is_published"])
    # Spatial index for viewport/radius queries at 100k+ events.
    op.create_index("ix_events_geom", "events", ["geom"], postgresql_using="gist")

    op.create_table(
        "raw_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("sources.id"), nullable=True),
        sa.Column("collector_name", sa.String(100), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("url", sa.String(2000), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("raw_metadata", sa.JSON(), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=True, server_default=sa.false()),
        sa.Column("processed", sa.Boolean(), nullable=True, server_default=sa.false()),
        sa.Column("relevance_label", sa.String(30), nullable=True),
        sa.Column("event_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("events.id"), nullable=True),
        sa.UniqueConstraint("content_hash", name="uq_raw_reports_content_hash"),
    )
    op.create_index("ix_raw_reports_processed", "raw_reports", ["processed"])
    op.create_index("ix_raw_reports_published_at", "raw_reports", ["published_at"])

    op.create_table(
        "event_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "event_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("raw_report_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("raw_reports.id"), nullable=True),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("sources.id"), nullable=True),
        sa.Column("url", sa.String(2000), nullable=True),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_event_sources_event_id", "event_sources", ["event_id"])

    op.create_table(
        "event_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "event_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("changed_by", sa.String(200), nullable=True),
        sa.Column("change_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_event_versions_event_id", "event_versions", ["event_id"])

    op.create_table(
        "event_corrections",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "event_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("field_name", sa.String(100), nullable=False),
        sa.Column("old_value", sa.Text(), nullable=True),
        sa.Column("new_value", sa.Text(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("corrected_by", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_event_corrections_event_id", "event_corrections", ["event_id"])

    op.create_table(
        "event_weapon_associations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "event_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("weapon_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("weapon_systems.id"), nullable=False),
        sa.Column("mention_text", sa.String(300), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True, server_default="0.5"),
    )
    op.create_index("ix_event_weapon_associations_event_id", "event_weapon_associations", ["event_id"])


def downgrade() -> None:
    op.drop_table("event_weapon_associations")
    op.drop_table("event_corrections")
    op.drop_table("event_versions")
    op.drop_table("event_sources")
    op.drop_table("raw_reports")
    op.drop_index("ix_events_geom", table_name="events")
    op.drop_table("events")
    op.drop_table("users")
    op.drop_table("collector_checkpoints")
    op.drop_table("sources")
    op.drop_table("weapon_aliases")
    op.drop_table("weapon_systems")
    op.drop_table("actors")
    op.drop_table("countries")

    bind = op.get_bind()
    SENSITIVITY_LEVEL_TYPE.drop(bind, checkfirst=True)
    EVENT_STATUS_TYPE.drop(bind, checkfirst=True)
