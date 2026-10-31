"""GIS and Spatial Data Service."""

import uuid
from typing import Any, Dict, List, Optional
import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.geo import AdministrativeArea, AreaLevel, Indicator, IndicatorObservation


class GeoService:
    """Provides spatial boundary mapping and choropleth GeoJSON generation."""

    @staticmethod
    def calculate_equal_intervals(values: List[float], num_classes: int = 5) -> List[float]:
        """Calculates equal interval bucket breaks."""
        if not values:
            return []
        min_v, max_v = min(values), max(values)
        if min_v == max_v:
            return [min_v, max_v]
        return list(np.linspace(min_v, max_v, num_classes + 1))

    @staticmethod
    def calculate_quantiles(values: List[float], num_classes: int = 5) -> List[float]:
        """Calculates quantile bucket breaks."""
        if not values:
            return []
        quantiles = np.linspace(0, 1, num_classes + 1)
        return list(np.quantile(values, quantiles))

    @classmethod
    async def get_map_geojson(
        cls,
        db: AsyncSession,
        indicator_id: Optional[uuid.UUID] = None,
        reporting_period: Optional[str] = None,
        level: AreaLevel = AreaLevel.state,
        classification: str = "equal_intervals",
    ) -> Dict[str, Any]:
        """Generates GeoJSON FeatureCollection with attached indicator values for choropleth rendering."""
        # 1. Fetch administrative areas
        area_stmt = select(AdministrativeArea).where(AdministrativeArea.level == level)
        area_res = await db.execute(area_stmt)
        areas = area_res.scalars().all()

        # 2. Fetch observations if indicator is provided
        obs_map: Dict[uuid.UUID, float] = {}
        values_list: List[float] = []

        if indicator_id:
            obs_stmt = select(IndicatorObservation).where(
                IndicatorObservation.indicator_id == indicator_id
            )
            if reporting_period:
                obs_stmt = obs_stmt.where(
                    IndicatorObservation.reporting_period == reporting_period
                )
            obs_res = await db.execute(obs_stmt)
            observations = obs_res.scalars().all()

            for obs in observations:
                if obs.value is not None:
                    obs_map[obs.area_id] = float(obs.value)
                    values_list.append(float(obs.value))

        # 3. Calculate classification breaks
        breaks: List[float] = []
        if values_list:
            if classification == "quantiles":
                breaks = cls.calculate_quantiles(values_list)
            else:
                breaks = cls.calculate_equal_intervals(values_list)

        # 4. Build GeoJSON features
        features = []
        for area in areas:
            val = obs_map.get(area.id)
            geom = area.geometry_geojson or {
                "type": "Point",
                "coordinates": [area.centroid_lon or 78.9629, area.centroid_lat or 20.5937],
            }

            features.append({
                "type": "Feature",
                "id": str(area.id),
                "geometry": geom,
                "properties": {
                    "area_id": str(area.id),
                    "name": area.name,
                    "code": area.code,
                    "level": area.level.value,
                    "value": val,  # None is preserved if missing
                    "has_data": val is not None,
                },
            })

        min_val = min(values_list) if values_list else None
        max_val = max(values_list) if values_list else None

        return {
            "type": "FeatureCollection",
            "features": features,
            "min_value": min_val,
            "max_value": max_val,
            "classification_method": classification,
            "breaks": breaks,
        }
