"""Overview Dashboard Metrics API Routes."""

from fastapi import APIRouter, Depends
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.document import FileUpload, Document
from app.models.dataset import Dataset
from app.models.workspace import ResearchWorkspace
from app.models.conversation import Conversation
from app.models.scenario import PolicyScenario
from app.schemas.dashboard import DashboardSummary
from app.schemas.document import FileUploadResponse

router = APIRouter(prefix="/dashboard", tags=["Overview Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def get_dashboard_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Total documents
    doc_count_res = await db.execute(
        select(func.count(Document.id)).join(FileUpload).where(FileUpload.user_id == current_user.id)
    )
    total_docs = doc_count_res.scalar_one() or 0

    # Total datasets
    ds_count_res = await db.execute(
        select(func.count(Dataset.id)).where(Dataset.user_id == current_user.id)
    )
    total_datasets = ds_count_res.scalar_one() or 0

    # Total uploads
    upload_count_res = await db.execute(
        select(func.count(FileUpload.id)).where(FileUpload.user_id == current_user.id)
    )
    total_uploads = upload_count_res.scalar_one() or 0

    # Active workspaces
    ws_count_res = await db.execute(
        select(func.count(ResearchWorkspace.id)).where(ResearchWorkspace.user_id == current_user.id)
    )
    active_workspaces = ws_count_res.scalar_one() or 0

    # Total conversations
    conv_count_res = await db.execute(
        select(func.count(Conversation.id)).where(Conversation.user_id == current_user.id)
    )
    total_convs = conv_count_res.scalar_one() or 0

    # Total scenarios
    scen_count_res = await db.execute(
        select(func.count(PolicyScenario.id)).where(PolicyScenario.user_id == current_user.id)
    )
    total_scenarios = scen_count_res.scalar_one() or 0

    # Recent uploads
    recent_uploads_stmt = (
        select(FileUpload)
        .where(FileUpload.user_id == current_user.id)
        .order_by(desc(FileUpload.created_at))
        .limit(5)
    )
    recent_res = await db.execute(recent_uploads_stmt)
    recent_uploads = recent_res.scalars().all()

    return DashboardSummary(
        total_documents=total_docs,
        total_datasets=total_datasets,
        total_uploads=total_uploads,
        active_workspaces=active_workspaces,
        total_conversations=total_convs,
        total_scenarios=total_scenarios,
        recent_uploads=[FileUploadResponse.model_validate(u) for u in recent_uploads],
        recent_activity=[],
    )
