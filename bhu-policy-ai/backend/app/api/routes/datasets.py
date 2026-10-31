"""Structured Dataset Operations API Routes."""

import io
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
import pandas as pd
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.dataset import Dataset, DatasetColumn, DatasetRow
from app.schemas.dataset import (
    DatasetResponse,
    DatasetProfileResponse,
    DatasetPreviewResponse,
    DatasetColumnResponse,
    AnalysisRequest,
    AnalysisResponse,
)
from app.services.dataset_analysis.analyzer import DatasetAnalyzer

router = APIRouter(prefix="/datasets", tags=["Dataset Operations"])


@router.get("", response_model=List[DatasetResponse])
async def list_datasets(
    workspace_id: Optional[uuid.UUID] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Dataset).where(Dataset.user_id == current_user.id)
    if workspace_id:
        stmt = stmt.where(Dataset.workspace_id == workspace_id)
    stmt = stmt.order_by(desc(Dataset.created_at))
    res = await db.execute(stmt)
    datasets = res.scalars().all()
    return [DatasetResponse.model_validate(d) for d in datasets]


@router.get("/{dataset_id}/preview", response_model=DatasetPreviewResponse)
async def preview_dataset(
    dataset_id: uuid.UUID,
    limit: int = Query(25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = await db.get(Dataset, dataset_id)
    if not dataset or dataset.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")

    columns = [col.name for col in dataset.columns]
    rows_stmt = (
        select(DatasetRow.data_json)
        .where(DatasetRow.dataset_id == dataset_id)
        .order_by(DatasetRow.row_index)
        .limit(limit)
    )
    rows_res = await db.execute(rows_stmt)
    rows = rows_res.scalars().all()

    return DatasetPreviewResponse(
        columns=columns,
        rows=rows,
        total_rows=dataset.row_count,
    )


@router.get("/{dataset_id}/profile", response_model=DatasetProfileResponse)
async def get_dataset_profile(
    dataset_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = await db.get(Dataset, dataset_id)
    if not dataset or dataset.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")

    # 10 sample rows
    rows_stmt = (
        select(DatasetRow.data_json)
        .where(DatasetRow.dataset_id == dataset_id)
        .order_by(DatasetRow.row_index)
        .limit(10)
    )
    rows_res = await db.execute(rows_stmt)
    sample_rows = rows_res.scalars().all()

    cols = [DatasetColumnResponse.model_validate(c) for c in dataset.columns]

    return DatasetProfileResponse(
        dataset=DatasetResponse.model_validate(dataset),
        columns=cols,
        sample_rows=sample_rows,
        summary_stats=dataset.profile_json.get("summary_stats") if dataset.profile_json else None,
    )


@router.post("/{dataset_id}/analyse", response_model=AnalysisResponse)
async def analyse_dataset(
    dataset_id: uuid.UUID,
    payload: AnalysisRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = await db.get(Dataset, dataset_id)
    if not dataset or dataset.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")

    rows_stmt = (
        select(DatasetRow.data_json)
        .where(DatasetRow.dataset_id == dataset_id)
        .order_by(DatasetRow.row_index)
        .limit(10000)
    )
    rows_res = await db.execute(rows_stmt)
    raw_rows = rows_res.scalars().all()

    if not raw_rows:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Dataset has no records.")

    df = pd.DataFrame(raw_rows)
    cols_meta = [
        {"name": c.name, "is_numeric": c.is_numeric, "is_geographic": c.is_geographic}
        for c in dataset.columns
    ]

    result = DatasetAnalyzer.analyze_dataframe(df, payload.query, cols_meta)

    return AnalysisResponse(
        answer=result["answer"],
        calculation_method=result["calculation_method"],
        columns_used=result["columns_used"],
        filters_applied=result["filters_applied"],
        result_table=result.get("result_table"),
        chart_data=result.get("chart_data"),
        chart_type=result.get("chart_type"),
        formula_used=result.get("formula_used"),
        limitations=result.get("limitations"),
    )


@router.get("/{dataset_id}/export")
async def export_dataset_csv(
    dataset_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = await db.get(Dataset, dataset_id)
    if not dataset or dataset.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")

    rows_stmt = (
        select(DatasetRow.data_json)
        .where(DatasetRow.dataset_id == dataset_id)
        .order_by(DatasetRow.row_index)
    )
    rows_res = await db.execute(rows_stmt)
    raw_rows = rows_res.scalars().all()

    df = pd.DataFrame(raw_rows)
    stream = io.StringIO()
    df.to_csv(stream, index=False)

    return Response(
        content=stream.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={dataset.name}.csv"},
    )
