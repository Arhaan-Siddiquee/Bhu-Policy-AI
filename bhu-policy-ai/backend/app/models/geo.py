"""SQLAlchemy models for geographic / GIS data."""

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AreaLevel(str, enum.Enum):
    """Administrative hierarchy level."""
    country = "country"
    state = "state"
    district = "district"


class ValidationStatus(str, enum.Enum):
    """Data validation status for indicator observations."""
    pending = "pending"
    validated = "validated"
    rejected = "rejected"


class AdministrativeArea(Base):
    """An administrative region (country → state → district)."""

    __tablename__ = "administrative_areas"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    name_normalized: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    level: Mapped[AreaLevel] = mapped_column(
        Enum(AreaLevel, name="area_level", create_constraint=True), nullable=False
    )
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("administrative_areas.id", ondelete="SET NULL"),
        nullable=True,
    )
    code: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    geometry_geojson: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    centroid_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    centroid_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    properties_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    parent = relationship(
        "AdministrativeArea", remote_side="AdministrativeArea.id", backref="children"
    )
    observations = relationship("IndicatorObservation", back_populates="area", lazy="selectin")
    scenarios = relationship("PolicyScenario", back_populates="area", lazy="selectin")


class Indicator(Base):
    """A measurable policy indicator (e.g. literacy rate, GDP per capita)."""

    __tablename__ = "indicators"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    category: Mapped[str | None] = mapped_column(String(128), nullable=True)
    source: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    observations = relationship("IndicatorObservation", back_populates="indicator", lazy="selectin")
    scenarios = relationship("PolicyScenario", back_populates="indicator", lazy="selectin")


class IndicatorObservation(Base):
    """A single data point for an indicator in a region."""

    __tablename__ = "indicator_observations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    indicator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("indicators.id", ondelete="CASCADE"),
        nullable=False,
    )
    area_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("administrative_areas.id", ondelete="CASCADE"),
        nullable=False,
    )
    value: Mapped[float | None] = mapped_column(Float, nullable=True)
    reporting_period: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reporting_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source: Mapped[str | None] = mapped_column(String(512), nullable=True)
    page_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    validation_status: Mapped[ValidationStatus] = mapped_column(
        Enum(ValidationStatus, name="validation_status", create_constraint=True),
        default=ValidationStatus.pending,
        nullable=False,
    )
    import_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("import_jobs.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    indicator = relationship("Indicator", back_populates="observations")
    area = relationship("AdministrativeArea", back_populates="observations")
    import_job = relationship("ImportJob", back_populates="observations")


class MapLayer(Base):
    """A visual map layer (base tile, overlay, etc.)."""

    __tablename__ = "map_layers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    layer_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    attribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    config_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
