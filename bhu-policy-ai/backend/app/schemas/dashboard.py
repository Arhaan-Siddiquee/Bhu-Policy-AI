"""Dashboard KPI and summary schemas."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel
from app.schemas.document import FileUploadResponse


class DashboardSummary(BaseModel):
    total_documents: int
    total_datasets: int
    total_uploads: int
    active_workspaces: int
    total_conversations: int
    total_scenarios: int
    recent_uploads: List[FileUploadResponse] = []
    recent_activity: List[Dict[str, Any]] = []


class ActivityItem(BaseModel):
    id: uuid.UUID
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    created_at: datetime
