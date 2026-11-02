"""SQLAlchemy model for policy scenario analysis."""

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class FormulaType(str, enum.Enum):
    """Mathematical projection formulas."""
    absolute_increase = "absolute_increase"
    percentage_increase = "percentage_increase"
    compound_growth = "compound_growth"


class PolicyScenario(Base):
    """Hypothetical policy intervention scenario."""

    __tablename__ = "policy_scenarios"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    indicator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("indicators.id", ondelete="CASCADE"), nullable=False
    )
    area_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("administrative_areas.id", ondelete="CASCADE"), nullable=False
    )
    baseline_value: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_period: Mapped[str] = mapped_column(String(64), nullable=False)
    formula_type: Mapped[FormulaType] = mapped_column(
        Enum(FormulaType, name="formula_type", create_constraint=True),
        default=FormulaType.absolute_increase,
        nullable=False,
    )
    annual_increment: Mapped[float] = mapped_column(Float, nullable=False)
    num_periods: Mapped[int] = mapped_column(Integer, nullable=False)
    upper_bound: Mapped[float | None] = mapped_column(Float, nullable=True)
    results_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    user = relationship("User", back_populates="scenarios")
    indicator = relationship("Indicator", back_populates="scenarios")
    area = relationship("AdministrativeArea", back_populates="scenarios")
