"""GIS and Geographic schemas."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel
from app.models.geo import AreaLevel, ValidationStatus


class RegionResponse(BaseModel):
    id: uuid.UUID
    name: str
    name_normalized: str
    level: AreaLevel
    parent_id: Optional[uuid.UUID] = None
    code: Optional[str] = None
    centroid_lat: Optional[float] = None
    centroid_lon: Optional[float] = None
    properties_json: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class IndicatorResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    unit: Optional[str] = None
    category: Optional[str] = None
    source: Optional[str] = None

    class Config:
        from_attributes = True


class ObservationResponse(BaseModel):
    id: uuid.UUID
    indicator_id: uuid.UUID
    area_id: uuid.UUID
    area_name: Optional[str] = None
    value: Optional[float] = None
    reporting_period: Optional[str] = None
    reporting_year: Optional[int] = None
    source: Optional[str] = None
    validation_status: ValidationStatus

    class Config:
        from_attributes = True


class MapFeature(BaseModel):
    type: str = "Feature"
    geometry: Optional[Dict[str, Any]] = None
    properties: Dict[str, Any]


class MapDataResponse(BaseModel):
    type: str = "FeatureCollection"
    features: List[MapFeature]
    indicator: Optional[IndicatorResponse] = None
    reporting_period: Optional[str] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    classification_method: str = "equal_intervals"
    breaks: List[float] = []


class RegionComparisonItem(BaseModel):
    area_id: uuid.UUID
    area_name: str
    value: Optional[float]
    reporting_period: Optional[str]
    unit: Optional[str]


class ComparisonResponse(BaseModel):
    indicator_name: str
    reporting_period: str
    unit: Optional[str]
    items: List[RegionComparisonItem]
