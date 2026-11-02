"""AI Research Assistant and Query Routing API Routes."""

import time
import uuid
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.workspace import ResearchWorkspace
from app.models.conversation import Conversation, Message, MessageRole, AnswerCitation, CitationType
from app.models.document import FileUpload, Document
from app.models.dataset import Dataset, DatasetRow
from app.schemas.research import (
    ResearchQuery,
    ResearchResponse,
    CitationResponse,
    ResearchMetadata,
    ConversationResponse,
    MessageResponse,
    AnalysisScope,
)
from app.services.rag.retriever import HybridRetriever
from app.services.rag.generator import GroundedAnswerGenerator
from app.services.reranking.reranker import CrossEncoderReranker
from app.services.dataset_analysis.analyzer import DatasetAnalyzer

router = APIRouter(prefix="/research", tags=["AI Research Assistant"])


@router.post("/ask", response_model=ResearchResponse)
async def ask_research_assistant(
    payload: ResearchQuery,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    start_time = time.time()
    t_retrieval_start = time.time()

    # 1. Manage or create conversation with strict ownership verification
    conv_id = payload.conversation_id
    if conv_id:
        conv = await db.get(Conversation, conv_id)
        if not conv or conv.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found or access denied.")
    else:
        # Validate workspace ownership if specified
        if payload.workspace_id:
            ws = await db.get(ResearchWorkspace, payload.workspace_id)
            if not ws or ws.user_id != current_user.id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Workspace access denied.")

        conv = Conversation(
            user_id=current_user.id,
            workspace_id=payload.workspace_id,
            title=payload.question[:60],
        )
        db.add(conv)
        await db.flush()
        conv_id = conv.id

    # Validate file ownership
    valid_file_ids: List[uuid.UUID] = []
    if payload.file_ids:
        verify_files_stmt = select(FileUpload.id).where(
            FileUpload.id.in_(payload.file_ids),
            FileUpload.user_id == current_user.id,
        )
        vf_res = await db.execute(verify_files_stmt)
        valid_file_ids = vf_res.scalars().all()
        if not valid_file_ids and payload.file_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to one or more requested file resources.",
            )

    # Validate dataset ownership
    valid_dataset_ids: List[uuid.UUID] = []
    if payload.dataset_ids:
        verify_ds_stmt = select(Dataset.id).where(
            Dataset.id.in_(payload.dataset_ids),
            Dataset.user_id == current_user.id,
        )
        vds_res = await db.execute(verify_ds_stmt)
        valid_dataset_ids = vds_res.scalars().all()
        if not valid_dataset_ids and payload.dataset_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to one or more requested dataset resources.",
            )

    # Record User Message
    user_msg = Message(
        conversation_id=conv_id,
        role=MessageRole.user,
        content=payload.question,
        metadata_json={
            "analysis_scope": payload.analysis_scope.value,
            "file_ids": [str(fid) for fid in valid_file_ids],
            "dataset_ids": [str(did) for did in valid_dataset_ids],
        },
    )
    db.add(user_msg)
    await db.flush()

    retrieved_chunks: List[Dict[str, Any]] = []
    dataset_findings_list: List[str] = []
    calculations: List[Dict[str, Any]] = []
    charts: List[Dict[str, Any]] = []
    tables: List[Dict[str, Any]] = []

    # 2. Scope & Route
    scope = payload.analysis_scope
    needs_doc = scope in [
        AnalysisScope.single_file,
        AnalysisScope.selected_files,
        AnalysisScope.workspace,
        AnalysisScope.compare_documents,
        AnalysisScope.combined,
    ]
    needs_data = scope in [
        AnalysisScope.dataset,
        AnalysisScope.compare_datasets,
        AnalysisScope.combined,
    ]

    # --- Document Retrieval ---
    if needs_doc:
        target_file_ids = valid_file_ids

        # If workspace scope, get all files in workspace owned by user
        if scope == AnalysisScope.workspace and payload.workspace_id:
            ws_files_stmt = select(FileUpload.id).where(
                FileUpload.workspace_id == payload.workspace_id,
                FileUpload.user_id == current_user.id,
            )
            ws_res = await db.execute(ws_files_stmt)
            target_file_ids = ws_res.scalars().all()

        retriever = HybridRetriever(db=db)
        candidates = await retriever.hybrid_search(
            query=payload.question, top_k=15, file_ids=target_file_ids
        )

        # Cross-encoder rerank
        retrieved_chunks = CrossEncoderReranker.rerank(
            query=payload.question, chunks=candidates, top_k=6
        )

    t_retrieval_ms = (time.time() - t_retrieval_start) * 1000

    # --- Dataset Analysis (Supports single or multi-dataset comparison) ---
    if needs_data:
        ds_ids = valid_dataset_ids
        if not ds_ids and valid_file_ids:
            ds_stmt = select(Dataset.id).where(
                Dataset.file_upload_id.in_(valid_file_ids),
                Dataset.user_id == current_user.id,
            )
            ds_res = await db.execute(ds_stmt)
            ds_ids = ds_res.scalars().all()

        # Iterate through all selected datasets
        for ds_id in ds_ids:
            ds_rec = await db.get(Dataset, ds_id)
            if not ds_rec:
                continue

            rows_stmt = (
                select(DatasetRow.data_json)
                .where(DatasetRow.dataset_id == ds_id)
                .order_by(DatasetRow.row_index)
                .limit(5000)
            )
            rows_res = await db.execute(rows_stmt)
            raw_rows = rows_res.scalars().all()

            if raw_rows:
                df = pd.DataFrame(raw_rows)
                cols_meta = [
                    {"name": c.name, "is_numeric": c.is_numeric, "is_geographic": c.is_geographic}
                    for c in ds_rec.columns
                ]
                analysis_out = DatasetAnalyzer.analyze_dataframe(df, payload.question, cols_meta)

                dataset_findings_list.append(
                    f"Dataset '{ds_rec.name}':\n"
                    f"Calculation: {analysis_out['calculation_method']}\n"
                    f"Computed Result: {analysis_out['answer']}"
                )
                calculations.append({
                    "dataset": ds_rec.name,
                    "method": analysis_out["calculation_method"],
                    "summary": analysis_out["answer"],
                    "columns": analysis_out["columns_used"],
                })
                if analysis_out.get("result_table"):
                    tables.append({"name": f"{ds_rec.name} Results", "data": analysis_out["result_table"]})
                if analysis_out.get("chart_data"):
                    charts.append({
                        "type": analysis_out.get("chart_type", "bar"),
                        "data": analysis_out["chart_data"],
                    })

    combined_dataset_context = "\n\n".join(dataset_findings_list) if dataset_findings_list else None

    # 3. Grounded Answer Generation
    t_gen_start = time.time()
    generator = GroundedAnswerGenerator()
    gen_result = await generator.generate_answer(
        question=payload.question,
        chunks=retrieved_chunks,
        dataset_context=combined_dataset_context,
    )
    t_gen_ms = (time.time() - t_gen_start) * 1000

    # 4. Save Assistant Message and Citations
    assistant_msg = Message(
        conversation_id=conv_id,
        role=MessageRole.assistant,
        content=gen_result["answer"],
        metadata_json={
            "retrieval_time_ms": round(t_retrieval_ms, 2),
            "generation_time_ms": round(t_gen_ms, 2),
            "chunks_retrieved": len(retrieved_chunks),
            "generator_status": gen_result.get("generator_status", "local_llm"),
            "calculations": calculations,
        },
    )
    db.add(assistant_msg)
    await db.flush()

    citations_response = []
    for c in gen_result["citations"]:
        cit = AnswerCitation(
            message_id=assistant_msg.id,
            document_id=uuid.UUID(c["document_id"]) if c.get("document_id") else None,
            chunk_id=uuid.UUID(c["chunk_id"]) if c.get("chunk_id") else None,
            citation_text=c["citation_text"],
            page_number=c.get("page_number"),
            relevance_score=c.get("relevance_score", 0.8),
            citation_type=CitationType.document,
        )
        db.add(cit)
        citations_response.append(
            CitationResponse(
                id=cit.id,
                document_id=cit.document_id,
                chunk_id=cit.chunk_id,
                document_title=c.get("document_title"),
                page_number=cit.page_number,
                citation_text=cit.citation_text,
                relevance_score=cit.relevance_score,
                citation_type=CitationType.document,
                source_url=c.get("source_url"),
            )
        )

    await db.commit()

    return ResearchResponse(
        conversation_id=conv_id,
        message_id=assistant_msg.id,
        answer=gen_result["answer"],
        citations=citations_response,
        calculations=calculations,
        charts=charts,
        tables=tables,
        metadata=ResearchMetadata(
            retrieval_time_ms=round(t_retrieval_ms, 2),
            generation_time_ms=round(t_gen_ms, 2),
            total_chunks_retrieved=len(retrieved_chunks),
            analysis_type=scope.value,
        ),
        limitations=gen_result.get("limitations"),
    )


@router.get("/conversations", response_model=List[ConversationResponse])
async def list_conversations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = (
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .limit(30)
    )
    res = await db.execute(stmt)
    convs = res.scalars().all()
    return [ConversationResponse.model_validate(c) for c in convs]


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = (
        select(Conversation)
        .where(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
    )
    res = await db.execute(stmt)
    conv = res.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return ConversationResponse.model_validate(conv)


@router.get("/citations/{citation_id}", response_model=CitationResponse)
async def get_citation_detail(
    citation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves citation detail with strict conversation ownership check."""
    stmt = (
        select(AnswerCitation)
        .join(Message, AnswerCitation.message_id == Message.id)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(AnswerCitation.id == citation_id, Conversation.user_id == current_user.id)
    )
    res = await db.execute(stmt)
    cit = res.scalar_one_or_none()
    if not cit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Citation not found or access denied.")
    return CitationResponse.model_validate(cit)
