"""SQLAlchemy models for data sources and import jobs."""

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class IntegrationMethod(str, enum.Enum):
    """How data is ingested from a source."""
    api = "api"
    download = "download"
    upload = "upload"
    wms = "wms"


class SourceStatus(str, enum.Enum):
    """Connectivity / availability of a data source."""
    connected = "connected"
    available = "available"
    upload_required = "upload_required"
    requires_credentials = "requires_credentials"
    unavailable = "unavailable"
    not_verified = "not_verified"


class JobStatus(str, enum.Enum):
    """Lifecycle status of an import job."""
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class DataSource(Base):
    """An external data source (API, portal, etc.)."""

    __tablename__ = "data_sources"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    official_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    category: Mapped[str | None] = mapped_column(String(128), nullable=True)
    integration_method: Mapped[IntegrationMethod] = mapped_column(
        Enum(IntegrationMethod, name="integration_method", create_constraint=True),
        nullable=False,
    )
    status: Mapped[SourceStatus] = mapped_column(
        Enum(SourceStatus, name="source_status", create_constraint=True),
        default=SourceStatus.not_verified,
        nullable=False,
    )
    last_sync: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_reporting_period: Mapped[str | None] = mapped_column(String(64), nullable=True)
    attribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    limitations: Mapped[str | None] = mapped_column(Text, nullable=True)
    config_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    import_jobs = relationship("ImportJob", back_populates="data_source", lazy="selectin")


class ImportJob(Base):
    """Tracks a data import operation."""

    __tablename__ = "import_jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    data_source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_sources.id", ondelete="SET NULL"),
        nullable=True,
    )
    file_upload_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("file_uploads.id", ondelete="SET NULL"),
        nullable=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    job_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus, name="job_status", create_constraint=True),
        default=JobStatus.pending,
        nullable=False,
    )
    progress: Mapped[float | None] = mapped_column(Float, nullable=True, default=0.0)
    total_records: Mapped[int | None] = mapped_column(Integer, nullable=True)
    processed_records: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    data_source = relationship("DataSource", back_populates="import_jobs")
    file_upload = relationship("FileUpload", back_populates="import_jobs")
    user = relationship("User", back_populates="import_jobs")
    column_mappings = relationship(
        "ImportColumnMapping",
        back_populates="import_job",
        lazy="selectin",
        cascade="all, delete-orphan",
    )
    observations = relationship("IndicatorObservation", back_populates="import_job", lazy="selectin")


class ImportColumnMapping(Base):
    """Maps a source column to a target column during import."""

    __tablename__ = "import_column_mappings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    import_job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("import_jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_column: Mapped[str] = mapped_column(String(256), nullable=False)
    target_column: Mapped[str] = mapped_column(String(256), nullable=False)
    transform_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    import_job = relationship("ImportJob", back_populates="column_mappings")
