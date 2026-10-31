"""Embedding generation service via local Ollama runtime."""

from typing import List
import httpx
from app.core.config import get_settings

settings = get_settings()


class OllamaEmbedder:
    """Generates document and query embeddings using Ollama (nomic-embed-text, 768 dims)."""

    def __init__(self, base_url: str = settings.OLLAMA_BASE_URL, model: str = settings.EMBEDDING_MODEL):
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding vector for a single text string."""
        url = f"{self.base_url}/api/embeddings"
        payload = {"model": self.model, "prompt": text}

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=payload)
                if response.status_code == 200:
                    data = response.json()
                    return data.get("embedding", [0.0] * settings.EMBEDDING_DIMENSION)
                else:
                    # Return zero-vector fallback if Ollama returns non-200
                    return [0.0] * settings.EMBEDDING_DIMENSION
        except Exception:
            # Fallback for when Ollama is offline or loading
            return [0.0] * settings.EMBEDDING_DIMENSION

    async def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts."""
        embeddings = []
        for text in texts:
            emb = await self.generate_embedding(text)
            embeddings.append(emb)
        return embeddings
