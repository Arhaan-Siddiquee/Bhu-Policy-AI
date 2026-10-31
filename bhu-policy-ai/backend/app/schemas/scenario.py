"""Policy Scenario schemas."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from app.models.scenario import FormulaType


class ScenarioCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=256)
    description: Optional[str] = None
    indicator_id: uuid.UUID
    area_id: uuid.UUID
    baseline_value: float
    baseline_period: str
    formula_type: FormulaType = FormulaType.absolute_increase
    annual_increment: float
    num_periods: int = Field(..., ge=1, le=50)
    upper_bound: Optional[float] = None


class ScenarioPeriodResult(BaseModel):
    period: int
    year: str
    projected_value: float
    baseline_value: float
    absolute_change: float
    percentage_change: float


class ScenarioResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    description: Optional[str] = None
    indicator_id: uuid.UUID
    indicator_name: Optional[str] = None
    area_id: uuid.UUID
    area_name: Optional[str] = None
    baseline_value: float
    baseline_period: str
    formula_type: FormulaType
    annual_increment: float
    num_periods: int
    upper_bound: Optional[float] = None
    results_json: Optional[Dict[str, Any]] = None
    created_at: datetime
    disclaimer: str = "Illustrative hypothetical scenario — not a validated prediction or official policy forecast."

    class Config:
        from_attributes = True


class ScenarioCompareRequest(BaseModel):
    scenario_ids: List[uuid.UUID]
