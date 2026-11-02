"""Hybrid RAG Retrieval Engine combining Dense (pgvector) and Lexical (PostgreSQL FTS) with RRF."""

import re
import uuid
from typing import Any, Dict, List, Optional
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import get_settings
from app.services.rag.embedder import OllamaEmbedder

settings = get_settings()


class HybridRetriever:
    """Performs dense semantic vector search via pgvector, lexical full-text search via PostgreSQL FTS,

    and merges the two ranked candidate sets using Reciprocal Rank Fusion (RRF).
    All database queries strictly use safe parameter binding.
    """

    def __init__(self, db: AsyncSession, embedder: Optional[OllamaEmbedder] = None):
        self.db = db
        self.embedder = embedder or OllamaEmbedder()
        self.rrf_k = settings.RRF_K

    async def dense_search(
        self, query_embedding: List[float], top_k: int = 20, file_ids: Optional[List[uuid.UUID]] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve top_k chunks by cosine similarity using pgvector with bound parameters."""
        embedding_str = "[" + ",".join(f"{x:.6f}" for x in query_embedding) + "]"

        params: Dict[str, Any] = {"emb": embedding_str, "top_k": top_k}
        where_clause = ""

        if file_ids:
            params["file_ids"] = [str(fid) for fid in file_ids]
            where_clause = "AND d.file_upload_id = ANY(:file_ids::uuid[])"

        query = f"""
            SELECT 
                c.id as chunk_id,
                c.document_id,
                c.chunk_index,
                c.content,
                c.page_number,
                c.section_heading,
                d.title as document_title,
                d.file_upload_id,
                1 - (e.embedding <=> :emb::vector) as similarity_score
            FROM document_chunks c
            JOIN document_embeddings e ON c.id = e.chunk_id
            JOIN documents d ON c.document_id = d.id
            WHERE 1=1 {where_clause}
            ORDER BY e.embedding <=> :emb::vector ASC
            LIMIT :top_k
        """

        try:
            result = await self.db.execute(text(query), params)
            rows = result.fetchall()
            return [
                {
                    "chunk_id": str(row.chunk_id),
                    "document_id": str(row.document_id),
                    "file_upload_id": str(row.file_upload_id),
                    "chunk_index": row.chunk_index,
                    "content": row.content,
                    "page_number": row.page_number,
                    "section_heading": row.section_heading,
                    "document_title": row.document_title,
                    "score": float(row.similarity_score) if row.similarity_score is not None else 0.0,
                    "retrieval_type": "dense",
                }
                for row in rows
            ]
        except Exception as exc:
            # Fallback if vector extension is unavailable or table is empty
            return []

    async def keyword_search(
        self, query_text: str, top_k: int = 20, file_ids: Optional[List[uuid.UUID]] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve top_k chunks using PostgreSQL Full Text Search (to_tsvector & ts_rank_cd),

        with fallback to bound ILIKE for exact technical phrases/acronyms.
        """
        clean_query = query_text.strip()
        if not clean_query:
            return []

        params: Dict[str, Any] = {"query_text": clean_query, "top_k": top_k}
        where_clause = ""

        if file_ids:
            params["file_ids"] = [str(fid) for fid in file_ids]
            where_clause = "AND d.file_upload_id = ANY(:file_ids::uuid[])"

        fts_query = f"""
            SELECT 
                c.id as chunk_id,
                c.document_id,
                c.chunk_index,
                c.content,
                c.page_number,
                c.section_heading,
                d.title as document_title,
                d.file_upload_id,
                ts_rank_cd(
                    to_tsvector('english', coalesce(c.section_heading, '') || ' ' || c.content),
                    plainto_tsquery('english', :query_text)
                ) as rank_score
            FROM document_chunks c
            JOIN documents d ON c.document_id = d.id
            WHERE to_tsvector('english', coalesce(c.section_heading, '') || ' ' || c.content) @@ plainto_tsquery('english', :query_text)
            {where_clause}
            ORDER BY rank_score DESC
            LIMIT :top_k
        """

        try:
            result = await self.db.execute(text(fts_query), params)
            rows = result.fetchall()

            # If FTS matched records, return them
            if rows:
                return [
                    {
                        "chunk_id": str(row.chunk_id),
                        "document_id": str(row.document_id),
                        "file_upload_id": str(row.file_upload_id),
                        "chunk_index": row.chunk_index,
                        "content": row.content,
                        "page_number": row.page_number,
                        "section_heading": row.section_heading,
                        "document_title": row.document_title,
                        "score": float(row.rank_score) if row.rank_score is not None else 1.0,
                        "retrieval_type": "lexical_fts",
                    }
                    for row in rows
                ]

            # Fallback to bound ILIKE substring matching for acronyms, numbers, or terms
            params["ilike_term"] = f"%{clean_query[:50]}%"
            fallback_query = f"""
                SELECT 
                    c.id as chunk_id,
                    c.document_id,
                    c.chunk_index,
                    c.content,
                    c.page_number,
                    c.section_heading,
                    d.title as document_title,
                    d.file_upload_id,
                    0.5 as rank_score
                FROM document_chunks c
                JOIN documents d ON c.document_id = d.id
                WHERE (c.content ILIKE :ilike_term OR c.section_heading ILIKE :ilike_term)
                {where_clause}
                LIMIT :top_k
            """
            fb_res = await self.db.execute(text(fallback_query), params)
            fb_rows = fb_res.fetchall()
            return [
                {
                    "chunk_id": str(row.chunk_id),
                    "document_id": str(row.document_id),
                    "file_upload_id": str(row.file_upload_id),
                    "chunk_index": row.chunk_index,
                    "content": row.content,
                    "page_number": row.page_number,
                    "section_heading": row.section_heading,
                    "document_title": row.document_title,
                    "score": 0.5,
                    "retrieval_type": "lexical_ilike",
                }
                for row in fb_rows
            ]
        except Exception:
            return []

    def reciprocal_rank_fusion(
        self, dense_results: List[Dict[str, Any]], lexical_results: List[Dict[str, Any]], top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """Combine dense and lexical results using Reciprocal Rank Fusion:

        RRF(d) = Σ [ 1 / (k + rank(d)) ] with configurable k (default: 60).
        """
        rrf_scores: Dict[str, float] = {}
        chunks_map: Dict[str, Dict[str, Any]] = {}

        for rank, item in enumerate(dense_results):
            cid = item["chunk_id"]
            chunks_map[cid] = item
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (self.rrf_k + rank + 1))

        for rank, item in enumerate(lexical_results):
            cid = item["chunk_id"]
            if cid not in chunks_map:
                chunks_map[cid] = item
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (self.rrf_k + rank + 1))

        # Sort chunks by fused score descending
        sorted_cids = sorted(rrf_scores.keys(), key=lambda cid: rrf_scores[cid], reverse=True)

        fused_results = []
        for cid in sorted_cids[:top_k]:
            chunk = chunks_map[cid].copy()
            chunk["rrf_score"] = round(rrf_scores[cid], 5)
            fused_results.append(chunk)

        return fused_results

    async def hybrid_search(
        self, query: str, top_k: int = 10, file_ids: Optional[List[uuid.UUID]] = None
    ) -> List[Dict[str, Any]]:
        """Executes full hybrid retrieval pipeline."""
        dense_hits = []
        try:
            query_embedding = await self.embedder.generate_embedding(query)
            dense_hits = await self.dense_search(query_embedding, top_k=top_k * 2, file_ids=file_ids)
        except Exception:
            # Ollama offline or embedding error: continue with lexical retrieval
            pass

        lexical_hits = await self.keyword_search(query, top_k=top_k * 2, file_ids=file_ids)
        return self.reciprocal_rank_fusion(dense_hits, lexical_hits, top_k=top_k)
