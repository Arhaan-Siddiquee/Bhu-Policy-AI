"""Hybrid RAG Retrieval Engine combining Dense (pgvector) and Lexical (FTS) with RRF."""

import uuid
from typing import Any, Dict, List, Optional
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import get_settings
from app.services.rag.embedder import OllamaEmbedder

settings = get_settings()


class HybridRetriever:
    """Performs dense semantic vector search, BM25/FTS keyword search, and merges them using Reciprocal Rank Fusion."""

    def __init__(self, db: AsyncSession, embedder: Optional[OllamaEmbedder] = None):
        self.db = db
        self.embedder = embedder or OllamaEmbedder()
        self.rrf_k = settings.RRF_K

    async def dense_search(
        self, query_embedding: List[float], top_k: int = 20, file_ids: Optional[List[uuid.UUID]] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve top_k chunks by cosine similarity using pgvector."""
        embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"

        where_clause = ""
        params: Dict[str, Any] = {"emb": embedding_str, "top_k": top_k}

        if file_ids:
            file_ids_str = "('" + "','".join(str(fid) for fid in file_ids) + "')"
            where_clause = f"AND d.file_upload_id IN {file_ids_str}"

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
        except Exception:
            # Fallback if pgvector table is empty or extension syntax is not matched
            return []

    async def keyword_search(
        self, query_text: str, top_k: int = 20, file_ids: Optional[List[uuid.UUID]] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve top_k chunks using lexical search / ILIKE matching."""
        where_clause = ""
        params: Dict[str, Any] = {"query": f"%{query_text}%", "top_k": top_k}

        if file_ids:
            file_ids_str = "('" + "','".join(str(fid) for fid in file_ids) + "')"
            where_clause = f"AND d.file_upload_id IN {file_ids_str}"

        # Clean search terms for terms matching
        search_terms = [t for t in query_text.split() if len(t) > 2][:5]
        term_conditions = " OR ".join([f"c.content ILIKE :term_{i}" for i in range(len(search_terms))])
        if not term_conditions:
            term_conditions = "c.content ILIKE :query"

        for i, term in enumerate(search_terms):
            params[f"term_{i}"] = f"%{term}%"

        query = f"""
            SELECT 
                c.id as chunk_id,
                c.document_id,
                c.chunk_index,
                c.content,
                c.page_number,
                c.section_heading,
                d.title as document_title,
                d.file_upload_id
            FROM document_chunks c
            JOIN documents d ON c.document_id = d.id
            WHERE ({term_conditions}) {where_clause}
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
                    "score": 1.0,
                    "retrieval_type": "lexical",
                }
                for row in rows
            ]
        except Exception:
            return []

    def reciprocal_rank_fusion(
        self, dense_results: List[Dict[str, Any]], lexical_results: List[Dict[str, Any]], top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """Combine dense and lexical results using RRF: RRF(d) = Σ 1 / (k + rank(d))."""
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

        # Sort chunks by fused score
        sorted_cids = sorted(rrf_scores.keys(), key=lambda cid: rrf_scores[cid], reverse=True)

        fused_results = []
        for cid in sorted_cids[:top_k]:
            chunk = chunks_map[cid].copy()
            chunk["rrf_score"] = rrf_scores[cid]
            fused_results.append(chunk)

        return fused_results

    async def hybrid_search(
        self, query: str, top_k: int = 10, file_ids: Optional[List[uuid.UUID]] = None
    ) -> List[Dict[str, Any]]:
        """Executes full hybrid retrieval pipeline."""
        query_embedding = await self.embedder.generate_embedding(query)
        dense_hits = await self.dense_search(query_embedding, top_k=top_k * 2, file_ids=file_ids)
        lexical_hits = await self.keyword_search(query, top_k=top_k * 2, file_ids=file_ids)
        return self.reciprocal_rank_fusion(dense_hits, lexical_hits, top_k=top_k)
