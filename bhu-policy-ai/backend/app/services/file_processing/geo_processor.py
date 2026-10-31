"""Geographic file processor for GeoJSON and Shapefiles."""

import hashlib
import json
import os
import tempfile
import zipfile
from typing import Any, Dict, List, Optional
import geopandas as gpd
from shapely.geometry import mapping, shape


class GeoProcessingResult:
    def __init__(
        self,
        features: List[Dict[str, Any]],
        feature_count: int,
        crs: str,
        bounds: List[float],
        columns: List[str],
        checksum_sha256: str,
    ):
        self.features = features
        self.feature_count = feature_count
        self.crs = crs
        self.bounds = bounds
        self.columns = columns
        self.checksum_sha256 = checksum_sha256


class GeoProcessor:
    """Validates and extracts geographic boundaries and indicators from GeoJSON / Shapefiles."""

    @staticmethod
    def compute_checksum(file_path: str) -> str:
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    @classmethod
    def process_geojson(cls, file_path: str) -> GeoProcessingResult:
        checksum = cls.compute_checksum(file_path)
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        features = data.get("features", [])
        if not features and data.get("type") == "Feature":
            features = [data]

        columns = []
        if features and "properties" in features[0]:
            columns = list(features[0]["properties"].keys())

        # Simple bounding box approximation
        bounds = [-180, -90, 180, 90]

        return GeoProcessingResult(
            features=features,
            feature_count=len(features),
            crs="EPSG:4326",
            bounds=bounds,
            columns=columns,
            checksum_sha256=checksum,
        )

    @classmethod
    def process_shapefile_zip(cls, file_path: str) -> GeoProcessingResult:
        checksum = cls.compute_checksum(file_path)
        with tempfile.TemporaryDirectory() as tmpdir:
            with zipfile.ZipFile(file_path, "r") as zf:
                zf.extractall(tmpdir)

            # Find .shp file
            shp_files = [
                os.path.join(root, f)
                for root, _, files in os.walk(tmpdir)
                for f in files
                if f.endswith(".shp")
            ]
            if not shp_files:
                raise ValueError("No .shp file found inside the uploaded ZIP archive.")

            gdf = gpd.read_file(shp_files[0])
            # Ensure WGS84 for GeoJSON/Leaflet
            if gdf.crs and gdf.crs.to_string() != "EPSG:4326":
                gdf = gdf.to_crs(epsg=4326)

            geojson_dict = json.loads(gdf.to_json())
            features = geojson_dict.get("features", [])
            bounds = list(gdf.total_bounds) if not gdf.empty else [-180, -90, 180, 90]

            return GeoProcessingResult(
                features=features,
                feature_count=len(features),
                crs="EPSG:4326",
                bounds=bounds,
                columns=list(gdf.columns),
                checksum_sha256=checksum,
            )
