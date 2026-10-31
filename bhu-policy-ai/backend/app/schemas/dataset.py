"""Dataset schemas."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel
from app.models.dataset import DatasetStatus


class DatasetColumnResponse(BaseModel):
    name: str
    data_type: str
    is_numeric: bool
    is_date: bool
    is_geographic: bool
    null_count: int
    distinct_count: int
    min_value: Optional[str] = None
    max_value: Optional[str] = None
    mean_value: Optional[float] = None
    column_index: int

    class Config:
        from_attributes = True


class DatasetResponse(BaseModel):
    id: uuid.UUID
    file_upload_id: Optional[uuid.UUID] = None
    name: str
    description: Optional[str] = None
    row_count: int
    column_count: int
    file_type: str
    sheet_name: Optional[str] = None
    status: DatasetStatus
    workspace_id: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DatasetProfileResponse(BaseModel):
    dataset: DatasetResponse
    columns: List[DatasetColumnResponse]
    sample_rows: List[Dict[str, Any]]
    summary_stats: Optional[Dict[str, Any]] = None


class DatasetPreviewResponse(BaseModel):
    columns: List[str]
    rows: List[Dict[str, Any]]
    total_rows: int


class ColumnMappingRequest(BaseModel):
    mappings: Dict[str, str]  # original_col -> target_indicator or normalized name


class AnalysisRequest(BaseModel):
    query: str
    operation: Optional[str] = None  # sum, mean, filter, group_by, sort, etc.


class AnalysisResponse(BaseModel):
    answer: str
    calculation_method: str
    columns_used: List[str]
    filters_applied: List[str]
    result_table: Optional[List[Dict[str, Any]]] = None
    chart_data: Optional[Dict[str, Any]] = None
    chart_type: Optional[str] = None
    formula_used: Optional[str] = None
    limitations: Optional[str] = None
