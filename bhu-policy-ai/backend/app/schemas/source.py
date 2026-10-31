"""Official Data Sources schemas."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel
from app.models.data_source import SourceCategory, IntegrationMethod, SourceStatus, JobStatus


class DataSourceResponse(BaseModel):
    id: uuid.UUID
    name: str
    official_url: str
    category: SourceCategory
    integration_method: IntegrationMethod
    status: SourceStatus
    last_sync: Optional[datetime] = None
    last_reporting_period: Optional[str] = None
    attribution: Optional[str] = None
    limitations: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DataSourceSyncRequest(BaseModel):
    category: Optional[str] = None
    target_year: Optional[int] = None


class ImportJobResponse(BaseModel):
    id: uuid.UUID
    data_source_id: Optional[uuid.UUID] = None
    file_upload_id: Optional[uuid.UUID] = None
    job_type: str
    status: JobStatus
    progress: float
    total_records: Optional[int] = None
    processed_records: Optional[int] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True
