"""SQLAlchemy models for tabular datasets."""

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


class DatasetStatus(str, enum.Enum):
    """Processing status of a dataset."""
    pending = "pending"
    profiling = "profiling"
    ready = "ready"
    failed = "failed"


class Dataset(Base):
    """A tabular dataset ingested from CSV or Excel."""

    __tablename__ = "datasets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    file_upload_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("file_uploads.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    row_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    column_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    file_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    sheet_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    profile_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[DatasetStatus] = mapped_column(
        Enum(DatasetStatus, name="dataset_status", create_constraint=True),
        default=DatasetStatus.pending,
        nullable=False,
    )
    workspace_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("research_workspaces.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    file_upload = relationship("FileUpload", back_populates="datasets")
    user = relationship("User", back_populates="datasets")
    columns = relationship(
        "DatasetColumn", back_populates="dataset", lazy="selectin", cascade="all, delete-orphan"
    )
    rows = relationship(
        "DatasetRow", back_populates="dataset", lazy="noload", cascade="all, delete-orphan"
    )
    citations = relationship("AnswerCitation", back_populates="dataset", lazy="selectin")


class DatasetColumn(Base):
    """Metadata about a single column in a dataset."""

    __tablename__ = "dataset_columns"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    data_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_numeric: Mapped[bool] = mapped_column(Boolean, default=False)
    is_date: Mapped[bool] = mapped_column(Boolean, default=False)
    is_geographic: Mapped[bool] = mapped_column(Boolean, default=False)
    null_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    distinct_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    min_value: Mapped[str | None] = mapped_column(String(256), nullable=True)
    max_value: Mapped[str | None] = mapped_column(String(256), nullable=True)
    mean_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    column_index: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relationships
    dataset = relationship("Dataset", back_populates="columns")


class DatasetRow(Base):
    """A single row of data stored as JSON."""

    __tablename__ = "dataset_rows"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
    )
    row_index: Mapped[int] = mapped_column(Integer, nullable=False)
    data_json: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Relationships
    dataset = relationship("Dataset", back_populates="rows")
