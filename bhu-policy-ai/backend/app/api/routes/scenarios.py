"""Policy Simulator API Routes."""

import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.scenario import PolicyScenario
from app.models.geo import AdministrativeArea, Indicator
from app.schemas.scenario import (
    ScenarioCreate,
    ScenarioResponse,
    ScenarioCompareRequest,
)
from app.services.scenarios.simulator import ScenarioSimulator

router = APIRouter(prefix="/scenarios", tags=["Policy Simulator"])


@router.post("", response_model=ScenarioResponse, status_code=status.HTTP_201_CREATED)
async def create_scenario(
    payload: ScenarioCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    indicator = await db.get(Indicator, payload.indicator_id)
    if not indicator:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Indicator not found.")

    area = await db.get(AdministrativeArea, payload.area_id)
    if not area:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Administrative area not found.")

    # Calculate deterministic simulation results
    sim_results = ScenarioSimulator.calculate_scenario(
        baseline_value=payload.baseline_value,
        baseline_period=payload.baseline_period,
        formula_type=payload.formula_type,
        annual_increment=payload.annual_increment,
        num_periods=payload.num_periods,
        upper_bound=payload.upper_bound,
    )

    scenario = PolicyScenario(
        user_id=current_user.id,
        name=payload.name,
        description=payload.description,
        indicator_id=payload.indicator_id,
        area_id=payload.area_id,
        baseline_value=payload.baseline_value,
        baseline_period=payload.baseline_period,
        formula_type=payload.formula_type,
        annual_increment=payload.annual_increment,
        num_periods=payload.num_periods,
        upper_bound=payload.upper_bound,
        results_json=sim_results,
    )
    db.add(scenario)
    await db.commit()
    await db.refresh(scenario)

    return ScenarioResponse(
        id=scenario.id,
        user_id=scenario.user_id,
        name=scenario.name,
        description=scenario.description,
        indicator_id=scenario.indicator_id,
        indicator_name=indicator.name,
        area_id=scenario.area_id,
        area_name=area.name,
        baseline_value=scenario.baseline_value,
        baseline_period=scenario.baseline_period,
        formula_type=scenario.formula_type,
        annual_increment=scenario.annual_increment,
        num_periods=scenario.num_periods,
        upper_bound=scenario.upper_bound,
        results_json=scenario.results_json,
        created_at=scenario.created_at,
    )


@router.get("", response_model=List[ScenarioResponse])
async def list_scenarios(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = (
        select(PolicyScenario)
        .where(PolicyScenario.user_id == current_user.id)
        .order_by(desc(PolicyScenario.created_at))
    )
    res = await db.execute(stmt)
    scenarios = res.scalars().all()

    response = []
    for s in scenarios:
        response.append(
            ScenarioResponse(
                id=s.id,
                user_id=s.user_id,
                name=s.name,
                description=s.description,
                indicator_id=s.indicator_id,
                indicator_name=s.indicator.name if s.indicator else "Indicator",
                area_id=s.area_id,
                area_name=s.area.name if s.area else "Region",
                baseline_value=s.baseline_value,
                baseline_period=s.baseline_period,
                formula_type=s.formula_type,
                annual_increment=s.annual_increment,
                num_periods=s.num_periods,
                upper_bound=s.upper_bound,
                results_json=s.results_json,
                created_at=s.created_at,
            )
        )
    return response


@router.get("/{scenario_id}", response_model=ScenarioResponse)
async def get_scenario(
    scenario_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    s = await db.get(PolicyScenario, scenario_id)
    if not s or s.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scenario not found.")

    return ScenarioResponse(
        id=s.id,
        user_id=s.user_id,
        name=s.name,
        description=s.description,
        indicator_id=s.indicator_id,
        indicator_name=s.indicator.name if s.indicator else "Indicator",
        area_id=s.area_id,
        area_name=s.area.name if s.area else "Region",
        baseline_value=s.baseline_value,
        baseline_period=s.baseline_period,
        formula_type=s.formula_type,
        annual_increment=s.annual_increment,
        num_periods=s.num_periods,
        upper_bound=s.upper_bound,
        results_json=s.results_json,
        created_at=s.created_at,
    )
