"""Research and RAG Assistant schemas."""

import enum
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel
from app.models.conversation import MessageRole, CitationType


class AnalysisScope(str, enum.Enum):
    single_file = "single_file"
    selected_files = "selected_files"
    workspace = "workspace"
    dataset = "dataset"
    compare_datasets = "compare_datasets"
    compare_documents = "compare_documents"
    combined = "combined"


class ResearchQuery(BaseModel):
    question: str
    file_ids: Optional[List[uuid.UUID]] = []
    dataset_ids: Optional[List[uuid.UUID]] = []
    workspace_id: Optional[uuid.UUID] = None
    conversation_id: Optional[uuid.UUID] = None
    analysis_scope: AnalysisScope = AnalysisScope.single_file


class CitationResponse(BaseModel):
    id: uuid.UUID
    document_id: Optional[uuid.UUID] = None
    chunk_id: Optional[uuid.UUID] = None
    dataset_id: Optional[uuid.UUID] = None
    document_title: Optional[str] = None
    page_number: Optional[int] = None
    citation_text: str
    relevance_score: float
    citation_type: CitationType
    source_url: Optional[str] = None

    class Config:
        from_attributes = True


class ResearchMetadata(BaseModel):
    retrieval_time_ms: float
    generation_time_ms: float
    total_chunks_retrieved: int
    analysis_type: str
    dense_scores: Optional[List[float]] = None
    lexical_scores: Optional[List[float]] = None
    rerank_scores: Optional[List[float]] = None


class ResearchResponse(BaseModel):
    conversation_id: uuid.UUID
    message_id: uuid.UUID
    answer: str
    citations: List[CitationResponse] = []
    calculations: List[Dict[str, Any]] = []
    charts: List[Dict[str, Any]] = []
    tables: List[Dict[str, Any]] = []
    metadata: ResearchMetadata
    limitations: Optional[str] = None


class MessageResponse(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: MessageRole
    content: str
    metadata_json: Optional[Dict[str, Any]] = None
    citations: List[CitationResponse] = []
    created_at: datetime

    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    id: uuid.UUID
    title: str
    workspace_id: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime
    messages: Optional[List[MessageResponse]] = None

    class Config:
        from_attributes = True
