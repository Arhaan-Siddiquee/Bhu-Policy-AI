"""Embedding generation service via local Ollama runtime."""

from typing import List
import httpx
from app.core.config import get_settings

settings = get_settings()


class EmbeddingError(Exception):
    """Raised when vector embedding generation fails."""
    pass


class OllamaEmbedder:
    """Generates document and query embeddings using Ollama (nomic-embed-text, 768 dims)."""

    def __init__(self, base_url: str = settings.OLLAMA_BASE_URL, model: str = settings.EMBEDDING_MODEL):
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding vector for a single text string.
        
        Never returns zero vectors on error; raises EmbeddingError so that
        ingestion failures are visible and documents are not marked ready with corrupted embeddings.
        """
        if not text or not text.strip():
            raise EmbeddingError("Cannot generate embedding for empty text passage.")

        url = f"{self.base_url}/api/embeddings"
        payload = {"model": self.model, "prompt": text}

        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                response = await client.post(url, json=payload)
                if response.status_code != 200:
                    raise EmbeddingError(
                        f"Ollama embedding returned HTTP {response.status_code}: {response.text}"
                    )
                data = response.json()
                embedding = data.get("embedding")
                if not embedding or not isinstance(embedding, list):
                    raise EmbeddingError(
                        f"Ollama response missing 'embedding' field: {data}"
                    )
                if len(embedding) != settings.EMBEDDING_DIMENSION:
                    raise EmbeddingError(
                        f"Embedding dimension mismatch: expected {settings.EMBEDDING_DIMENSION}, "
                        f"got {len(embedding)} from model '{self.model}'."
                    )
                return [float(x) for x in embedding]
        except httpx.RequestError as exc:
            raise EmbeddingError(
                f"Failed to connect to local Ollama service at {self.base_url}. "
                f"Ensure Ollama is running and model '{self.model}' is pulled. Error: {exc}"
            ) from exc

    async def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts sequentially."""
        embeddings = []
        for i, text in enumerate(texts):
            emb = await self.generate_embedding(text)
            embeddings.append(emb)
        return embeddings
