"""Cross-encoder neural reranker running on CPU to conserve GPU VRAM."""

from typing import Any, Dict, List, Optional
from app.core.config import get_settings

settings = get_settings()


class CrossEncoderReranker:
    """Reranks candidate retrieved chunks using cross-encoder/ms-marco-MiniLM-L-6-v2."""

    _model = None

    @classmethod
    def get_model(cls):
        if not settings.ENABLE_RERANKER:
            return None
        if cls._model is None:
            try:
                from sentence_transformers import CrossEncoder
                # Load on CPU as mandated by development environment spec
                cls._model = CrossEncoder(settings.RERANKER_MODEL, device="cpu")
            except Exception:
                cls._model = None
        return cls._model

    @classmethod
    def rerank(
        cls, query: str, chunks: List[Dict[str, Any]], top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Rerank chunks based on cross-encoder scoring against the user query."""
        if not chunks:
            return []

        model = cls.get_model()
        if model is None:
            # Fallback to current ranking if model is not loaded
            return chunks[:top_k]

        try:
            pairs = [[query, chunk.get("content", "")] for chunk in chunks]
            scores = model.predict(pairs)

            for i, score in enumerate(scores):
                chunks[i]["rerank_score"] = float(score)

            reranked = sorted(chunks, key=lambda x: x.get("rerank_score", 0.0), reverse=True)
            return reranked[:top_k]
        except Exception:
            return chunks[:top_k]
