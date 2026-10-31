"""Workspace schemas."""

import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class WorkspaceCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=256)
    description: Optional[str] = None
    is_default: bool = False


class WorkspaceUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=256)
    description: Optional[str] = None
    is_default: Optional[bool] = None


class WorkspaceFileResponse(BaseModel):
    id: uuid.UUID
    workspace_id: uuid.UUID
    file_upload_id: uuid.UUID
    added_at: datetime
    filename: Optional[str] = None
    file_type: Optional[str] = None
    file_size: Optional[int] = None

    class Config:
        from_attributes = True


class WorkspaceResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    description: Optional[str] = None
    is_default: bool
    file_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
