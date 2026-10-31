"""Unit tests for BhuPolicy AI RAG & Retrieval Subsystems."""

import pytest
from app.services.document_intelligence.chunker import DocumentChunker
from app.services.rag.retriever import HybridRetriever


def test_document_chunker_token_preservation():
    chunker = DocumentChunker(chunk_size=100, chunk_overlap=20)
    pages = [
        {
            "page_number": 1,
            "text": "The Digital India Land Records Modernization Programme (DILRMP) aims to build an integrated land management system. " * 5,
            "headings": ["Executive Summary"],
        },
        {
            "page_number": 2,
            "text": "Cadastral map digitization ensures spatial boundaries match revenue records across all districts. " * 5,
            "headings": ["Cadastral Survey"],
        },
    ]

    chunks = chunker.chunk_document_pages(pages, doc_title="DILRMP Report")
    assert len(chunks) >= 2
    assert chunks[0]["page_number"] == 1
    assert chunks[-1]["page_number"] == 2
    assert chunks[0]["metadata"]["document_title"] == "DILRMP Report"


def test_reciprocal_rank_fusion():
    retriever = HybridRetriever(db=None)

    dense_results = [
        {"chunk_id": "chunk-1", "content": "Text A", "score": 0.95},
        {"chunk_id": "chunk-2", "content": "Text B", "score": 0.85},
    ]

    lexical_results = [
        {"chunk_id": "chunk-2", "content": "Text B", "score": 1.0},
        {"chunk_id": "chunk-3", "content": "Text C", "score": 0.8},
    ]

    fused = retriever.reciprocal_rank_fusion(dense_results, lexical_results, top_k=3)
    assert len(fused) == 3
    # chunk-2 appeared in both rankings, so its fused score should be highest
    assert fused[0]["chunk_id"] == "chunk-2"
    assert fused[0]["rrf_score"] > fused[1]["rrf_score"]

