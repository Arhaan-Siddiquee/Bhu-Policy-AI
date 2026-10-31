"""Universal File Upload & Management API Routes."""

import os
import shutil
import uuid
from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.document import FileUpload, FileStatus, Document
from app.models.dataset import Dataset, DatasetRow
from app.schemas.document import FileUploadResponse, FileListResponse, FilePreviewResponse
from app.services.file_processing.processor import UniversalFileProcessor
from app.workers.ingestion_worker import IngestionWorker

settings = get_settings()
router = APIRouter(prefix="/files", tags=["File Management"])


@router.post("/upload", response_model=FileUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    source_url: Optional[str] = Form(None),
    workspace_id: Optional[uuid.UUID] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1. Validation
    filename = file.filename or "uploaded_file"
    ext = filename.split(".")[-1].lower() if "." in filename else ""

    # Ensure storage directory exists
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    # Generate safe unique storage name
    unique_filename = f"{uuid.uuid4().hex}_{filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)

    # Save to disk
    file_size = 0
    with open(file_path, "wb") as buffer:
        while content := await file.read(1024 * 1024):  # 1MB chunks
            file_size += len(content)
            buffer.write(content)

    # Validate size & extension
    try:
        UniversalFileProcessor.validate_file(filename, file_size, settings.MAX_UPLOAD_SIZE_MB)
    except ValueError as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # Create FileUpload record
    upload_rec = FileUpload(
        user_id=current_user.id,
        filename=unique_filename,
        original_filename=filename,
        file_type=ext,
        file_size=file_size,
        mime_type=file.content_type,
        storage_path=file_path,
        title=title or filename,
        description=description,
        category=category or "General",
        source_url=source_url,
        workspace_id=workspace_id,
        status=FileStatus.uploaded,
    )
    db.add(upload_rec)
    await db.commit()
    await db.refresh(upload_rec)

    # Trigger background ingestion
    background_tasks.add_task(IngestionWorker.process_file_job, upload_rec.id)

    return FileUploadResponse.model_validate(upload_rec)


@router.post("/upload-multiple", response_model=List[FileUploadResponse], status_code=status.HTTP_201_CREATED)
async def upload_multiple_files(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    category: Optional[str] = Form(None),
    workspace_id: Optional[uuid.UUID] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    uploaded_records = []
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    for file in files:
        filename = file.filename or "file"
        ext = filename.split(".")[-1].lower() if "." in filename else ""
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)

        file_size = 0
        with open(file_path, "wb") as buffer:
            while content := await file.read(1024 * 1024):
                file_size += len(content)
                buffer.write(content)

        try:
            UniversalFileProcessor.validate_file(filename, file_size, settings.MAX_UPLOAD_SIZE_MB)
        except ValueError:
            if os.path.exists(file_path):
                os.remove(file_path)
            continue

        upload_rec = FileUpload(
            user_id=current_user.id,
            filename=unique_filename,
            original_filename=filename,
            file_type=ext,
            file_size=file_size,
            mime_type=file.content_type,
            storage_path=file_path,
            title=filename,
            category=category or "General",
            workspace_id=workspace_id,
            status=FileStatus.uploaded,
        )
        db.add(upload_rec)
        uploaded_records.append(upload_rec)

    await db.commit()
    for rec in uploaded_records:
        await db.refresh(rec)
        background_tasks.add_task(IngestionWorker.process_file_job, rec.id)

    return [FileUploadResponse.model_validate(r) for r in uploaded_records]


@router.get("", response_model=FileListResponse)
async def list_files(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    status_filter: Optional[FileStatus] = None,
    category_filter: Optional[str] = None,
    workspace_id: Optional[uuid.UUID] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(FileUpload).where(FileUpload.user_id == current_user.id)

    if search:
        stmt = stmt.where(FileUpload.original_filename.ilike(f"%{search}%") | FileUpload.title.ilike(f"%{search}%"))
    if status_filter:
        stmt = stmt.where(FileUpload.status == status_filter)
    if category_filter:
        stmt = stmt.where(FileUpload.category == category_filter)
    if workspace_id:
        stmt = stmt.where(FileUpload.workspace_id == workspace_id)

    # Count total
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_res = await db.execute(count_stmt)
    total = total_res.scalar_one()

    # Paged query
    stmt = stmt.order_by(desc(FileUpload.created_at)).offset((page - 1) * page_size).limit(page_size)
    res = await db.execute(stmt)
    items = res.scalars().all()

    return FileListResponse(
        items=[FileUploadResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{file_id}", response_model=FileUploadResponse)
async def get_file(
    file_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = await db.get(FileUpload, file_id)
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")
    return FileUploadResponse.model_validate(rec)


@router.get("/{file_id}/status")
async def get_file_status(
    file_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = await db.get(FileUpload, file_id)
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")
    return {
        "id": str(rec.id),
        "status": rec.status.value,
        "error_message": rec.error_message,
        "updated_at": rec.updated_at.isoformat(),
    }


@router.get("/{file_id}/preview", response_model=FilePreviewResponse)
async def get_file_preview(
    file_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    file_rec = await db.get(FileUpload, file_id)
    if not file_rec or file_rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")

    preview_text = None
    preview_rows = None
    columns = None
    page_count = None

    # Check if Document exists
    doc_stmt = select(Document).where(Document.file_upload_id == file_id)
    doc_res = await db.execute(doc_stmt)
    doc = doc_res.scalar_one_or_none()
    if doc:
        page_count = doc.page_count
        if doc.chunks:
            preview_text = "\n\n".join([c.content for c in doc.chunks[:2]])

    # Check if Dataset exists
    ds_stmt = select(Dataset).where(Dataset.file_upload_id == file_id)
    ds_res = await db.execute(ds_stmt)
    ds = ds_res.scalar_one_or_none()
    if ds:
        columns = [c.name for c in ds.columns]
        rows_stmt = select(DatasetRow).where(DatasetRow.dataset_id == ds.id).order_by(DatasetRow.row_index).limit(10)
        rows_res = await db.execute(rows_stmt)
        preview_rows = [r.data_json for r in rows_res.scalars().all()]

    return FilePreviewResponse(
        file_id=file_rec.id,
        file_type=file_rec.file_type,
        original_filename=file_rec.original_filename,
        preview_text=preview_text,
        preview_rows=preview_rows,
        columns=columns,
        page_count=page_count,
        status=file_rec.status,
    )


@router.post("/{file_id}/retry")
async def retry_file_processing(
    file_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = await db.get(FileUpload, file_id)
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")

    rec.status = FileStatus.uploaded
    rec.error_message = None
    await db.commit()

    background_tasks.add_task(IngestionWorker.process_file_job, rec.id)
    return {"message": "Processing retry started.", "status": rec.status.value}


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(
    file_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = await db.get(FileUpload, file_id)
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")

    # Remove file on disk if exists
    if rec.storage_path and os.path.exists(rec.storage_path):
        try:
            os.remove(rec.storage_path)
        except Exception:
            pass

    await db.delete(rec)
    await db.commit()
    return None
