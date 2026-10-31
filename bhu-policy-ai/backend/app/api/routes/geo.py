"""GeoInsights and Spatial Mapping API Routes."""

import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.geo import AdministrativeArea, AreaLevel, Indicator, IndicatorObservation
from app.schemas.geo import (
    RegionResponse,
    IndicatorResponse,
    ObservationResponse,
    MapDataResponse,
    ComparisonResponse,
    RegionComparisonItem,
)
from app.services.gis.geo_service import GeoService

router = APIRouter(prefix="/geo", tags=["GeoInsights GIS"])


@router.get("/regions", response_model=List[RegionResponse])
async def list_regions(
    level: Optional[AreaLevel] = None,
    parent_id: Optional[uuid.UUID] = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(AdministrativeArea)
    if level:
        stmt = stmt.where(AdministrativeArea.level == level)
    if parent_id:
        stmt = stmt.where(AdministrativeArea.parent_id == parent_id)
    stmt = stmt.order_by(AdministrativeArea.name)
    res = await db.execute(stmt)
    areas = res.scalars().all()
    return [RegionResponse.model_validate(a) for a in areas]


@router.get("/indicators", response_model=List[IndicatorResponse])
async def list_indicators(db: AsyncSession = Depends(get_db)):
    stmt = select(Indicator).order_by(Indicator.name)
    res = await db.execute(stmt)
    indicators = res.scalars().all()
    return [IndicatorResponse.model_validate(i) for i in indicators]


@router.get("/map", response_model=MapDataResponse)
async def get_map_data(
    indicator_id: Optional[uuid.UUID] = None,
    reporting_period: Optional[str] = None,
    level: AreaLevel = AreaLevel.state,
    classification: str = "equal_intervals",
    db: AsyncSession = Depends(get_db),
):
    geojson_data = await GeoService.get_map_geojson(
        db=db,
        indicator_id=indicator_id,
        reporting_period=reporting_period,
        level=level,
        classification=classification,
    )

    indicator_meta = None
    if indicator_id:
        ind_rec = await db.get(Indicator, indicator_id)
        if ind_rec:
            indicator_meta = IndicatorResponse.model_validate(ind_rec)

    return MapDataResponse(
        type="FeatureCollection",
        features=geojson_data["features"],
        indicator=indicator_meta,
        reporting_period=reporting_period,
        min_value=geojson_data["min_value"],
        max_value=geojson_data["max_value"],
        classification_method=classification,
        breaks=geojson_data["breaks"],
    )


@router.get("/regions/{region_id}", response_model=RegionResponse)
async def get_region_detail(
    region_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    area = await db.get(AdministrativeArea, region_id)
    if not area:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Region not found.")
    return RegionResponse.model_validate(area)


@router.get("/regions/{region_id}/observations", response_model=List[ObservationResponse])
async def get_region_observations(
    region_id: uuid.UUID,
    indicator_id: Optional[uuid.UUID] = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(IndicatorObservation).where(IndicatorObservation.area_id == region_id)
    if indicator_id:
        stmt = stmt.where(IndicatorObservation.indicator_id == indicator_id)
    stmt = stmt.order_by(IndicatorObservation.reporting_period.desc())
    res = await db.execute(stmt)
    observations = res.scalars().all()

    return [
        ObservationResponse(
            id=o.id,
            indicator_id=o.indicator_id,
            area_id=o.area_id,
            area_name=o.area.name if o.area else None,
            value=o.value,
            reporting_period=o.reporting_period,
            reporting_year=o.reporting_year,
            source=o.source,
            validation_status=o.validation_status,
        )
        for o in observations
    ]


@router.get("/comparisons", response_model=ComparisonResponse)
async def compare_regions(
    indicator_id: uuid.UUID,
    reporting_period: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    indicator = await db.get(Indicator, indicator_id)
    if not indicator:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Indicator not found.")

    stmt = select(IndicatorObservation).where(IndicatorObservation.indicator_id == indicator_id)
    if reporting_period:
        stmt = stmt.where(IndicatorObservation.reporting_period == reporting_period)
    res = await db.execute(stmt)
    observations = res.scalars().all()

    items = [
        RegionComparisonItem(
            area_id=obs.area_id,
            area_name=obs.area.name if obs.area else "Region",
            value=obs.value,
            reporting_period=obs.reporting_period,
            unit=indicator.unit,
        )
        for obs in observations
    ]

    return ComparisonResponse(
        indicator_name=indicator.name,
        reporting_period=reporting_period or "Latest",
        unit=indicator.unit,
        items=items,
    )
