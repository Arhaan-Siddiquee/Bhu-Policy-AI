"""Research Workspaces API Routes."""

import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.workspace import ResearchWorkspace, WorkspaceFile
from app.models.document import FileUpload
from app.schemas.workspace import WorkspaceCreate, WorkspaceUpdate, WorkspaceResponse

router = APIRouter(prefix="/workspaces", tags=["Research Workspaces"])


@router.get("", response_model=List[WorkspaceResponse])
async def list_workspaces(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = (
        select(ResearchWorkspace)
        .where(ResearchWorkspace.user_id == current_user.id)
        .order_by(desc(ResearchWorkspace.created_at))
    )
    res = await db.execute(stmt)
    workspaces = res.scalars().all()

    response = []
    for ws in workspaces:
        # Count files
        file_cnt_res = await db.execute(
            select(func.count(FileUpload.id)).where(FileUpload.workspace_id == ws.id)
        )
        cnt = file_cnt_res.scalar_one() or 0

        response.append(
            WorkspaceResponse(
                id=ws.id,
                user_id=ws.user_id,
                name=ws.name,
                description=ws.description,
                is_default=ws.is_default,
                file_count=cnt,
                created_at=ws.created_at,
                updated_at=ws.updated_at,
            )
        )
    return response


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ws = ResearchWorkspace(
        user_id=current_user.id,
        name=payload.name,
        description=payload.description,
        is_default=payload.is_default,
    )
    db.add(ws)
    await db.commit()
    await db.refresh(ws)

    return WorkspaceResponse(
        id=ws.id,
        user_id=ws.user_id,
        name=ws.name,
        description=ws.description,
        is_default=ws.is_default,
        file_count=0,
        created_at=ws.created_at,
        updated_at=ws.updated_at,
    )


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(
    workspace_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ws = await db.get(ResearchWorkspace, workspace_id)
    if not ws or ws.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found.")

    file_cnt_res = await db.execute(
        select(func.count(FileUpload.id)).where(FileUpload.workspace_id == ws.id)
    )
    cnt = file_cnt_res.scalar_one() or 0

    return WorkspaceResponse(
        id=ws.id,
        user_id=ws.user_id,
        name=ws.name,
        description=ws.description,
        is_default=ws.is_default,
        file_count=cnt,
        created_at=ws.created_at,
        updated_at=ws.updated_at,
    )


@router.put("/{workspace_id}", response_model=WorkspaceResponse)
async def update_workspace(
    workspace_id: uuid.UUID,
    payload: WorkspaceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ws = await db.get(ResearchWorkspace, workspace_id)
    if not ws or ws.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found.")

    if payload.name is not None:
        ws.name = payload.name
    if payload.description is not None:
        ws.description = payload.description
    if payload.is_default is not None:
        ws.is_default = payload.is_default

    await db.commit()
    await db.refresh(ws)

    file_cnt_res = await db.execute(
        select(func.count(FileUpload.id)).where(FileUpload.workspace_id == ws.id)
    )
    cnt = file_cnt_res.scalar_one() or 0

    return WorkspaceResponse(
        id=ws.id,
        user_id=ws.user_id,
        name=ws.name,
        description=ws.description,
        is_default=ws.is_default,
        file_count=cnt,
        created_at=ws.created_at,
        updated_at=ws.updated_at,
    )


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workspace(
    workspace_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ws = await db.get(ResearchWorkspace, workspace_id)
    if not ws or ws.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found.")

    if ws.is_default:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete default workspace.")

    await db.delete(ws)
    await db.commit()
    return None
