"""Document and File Upload schemas."""

import uuid
from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel
from app.models.document import FileStatus


class FileUploadCreate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    source_url: Optional[str] = None
    workspace_id: Optional[uuid.UUID] = None


class FileUploadResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    mime_type: Optional[str] = None
    checksum_sha256: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    source_url: Optional[str] = None
    workspace_id: Optional[uuid.UUID] = None
    status: FileStatus
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FileListResponse(BaseModel):
    items: List[FileUploadResponse]
    total: int
    page: int
    page_size: int


class ChunkResponse(BaseModel):
    id: uuid.UUID
    chunk_index: int
    content: str
    page_number: Optional[int] = None
    section_heading: Optional[str] = None
    token_count: Optional[int] = None

    class Config:
        from_attributes = True


class DocumentResponse(BaseModel):
    id: uuid.UUID
    file_upload_id: uuid.UUID
    title: str
    doc_type: Optional[str] = None
    page_count: Optional[int] = None
    extracted_text_length: Optional[int] = None
    created_at: datetime
    chunks: Optional[List[ChunkResponse]] = None

    class Config:
        from_attributes = True


class FilePreviewResponse(BaseModel):
    file_id: uuid.UUID
    file_type: str
    original_filename: str
    preview_text: Optional[str] = None
    preview_rows: Optional[List[dict[str, Any]]] = None
    columns: Optional[List[str]] = None
    page_count: Optional[int] = None
    status: FileStatus
