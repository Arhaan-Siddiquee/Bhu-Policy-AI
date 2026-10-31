"""Official Government Data Sources API Routes."""

import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.data_source import (
    DataSource,
    SourceCategory,
    IntegrationMethod,
    SourceStatus,
    ImportJob,
    JobStatus,
)
from app.schemas.source import DataSourceResponse, DataSourceSyncRequest, ImportJobResponse

router = APIRouter(prefix="/sources", tags=["Official Data Sources"])

INITIAL_SOURCES = [
    {
        "name": "DILRMP-MIS (Digital India Land Records Modernization Programme)",
        "official_url": "https://dilrmp.gov.in/reports/physical-progress-report",
        "category": SourceCategory.dilrmp,
        "integration_method": IntegrationMethod.download,
        "status": SourceStatus.upload_required,
        "attribution": "Department of Land Resources, Ministry of Rural Development, Government of India",
        "limitations": "Physical progress reports are downloadable as PDF/Excel; automatic download requires session cookies.",
    },
    {
        "name": "Open Government Data Platform (data.gov.in) - Land Use Statistics",
        "official_url": "https://data.gov.in/catalog/land-use-statistics-lus",
        "category": SourceCategory.data_gov,
        "integration_method": IntegrationMethod.api,
        "status": SourceStatus.requires_credentials,
        "attribution": "Ministry of Agriculture and Farmers Welfare / NIC",
        "limitations": "API access requires a registered Data.gov.in API key in DATA_GOV_API_KEY environment variable.",
    },
    {
        "name": "ISRO Bhuvan Geo-Portal (Land Use/Land Cover Thematic Layers)",
        "official_url": "https://bhuvan-app1.nrsc.gov.in/2dresources/bhuvanstore.php",
        "category": SourceCategory.bhuvan,
        "integration_method": IntegrationMethod.wms,
        "status": SourceStatus.available,
        "attribution": "National Remote Sensing Centre (NRSC) / ISRO",
        "limitations": "WMS/WMTS map layers provide visual raster map tiles, not tabular statistical records.",
    },
    {
        "name": "Survey of India - Administrative Boundary Database (ABDB)",
        "official_url": "https://surveyofindia.gov.in/pages/administrative-boundary-data-base-abdb-",
        "category": SourceCategory.survey_of_india,
        "integration_method": IntegrationMethod.upload,
        "status": SourceStatus.upload_required,
        "attribution": "Survey of India, Department of Science and Technology",
        "limitations": "Official digital boundary shapefiles require authorized registration and download.",
    },
    {
        "name": "National Water Data Portal - District Boundaries",
        "official_url": "https://nwdp.nwic.gov.in/dataset/district-boundary",
        "category": SourceCategory.water_portal,
        "integration_method": IntegrationMethod.download,
        "status": SourceStatus.available,
        "attribution": "National Water Informatics Centre (NWIC)",
        "limitations": "Public district boundary dataset available for administrative polygon rendering.",
    },
]


@router.get("", response_model=List[DataSourceResponse])
async def list_sources(db: AsyncSession = Depends(get_db)):
    stmt = select(DataSource).order_by(DataSource.name)
    res = await db.execute(stmt)
    sources = res.scalars().all()

    # Seed initial sources if table is empty
    if not sources:
        for s in INITIAL_SOURCES:
            src = DataSource(**s)
            db.add(src)
        await db.commit()
        res = await db.execute(stmt)
        sources = res.scalars().all()

    return [DataSourceResponse.model_validate(s) for s in sources]


@router.get("/{source_id}", response_model=DataSourceResponse)
async def get_source(source_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    src = await db.get(DataSource, source_id)
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Data source not found.")
    return DataSourceResponse.model_validate(src)


@router.post("/{source_id}/sync", response_model=ImportJobResponse)
async def sync_source(
    source_id: uuid.UUID,
    payload: DataSourceSyncRequest,
    db: AsyncSession = Depends(get_db),
):
    src = await db.get(DataSource, source_id)
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Data source not found.")

    # Create an ImportJob record
    job = ImportJob(
        data_source_id=src.id,
        job_type="api_sync",
        status=JobStatus.pending,
        progress=0.0,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    return ImportJobResponse.model_validate(job)
