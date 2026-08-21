"""Embedding provider abstraction, mirroring app.llm.client.

MockEmbeddings produces a deterministic pseudo-embedding from a hash of the
text so pgvector similarity search is exercisable offline, with results that
are stable across runs (same text -> same vector) but not semantically
meaningful -- good enough to prove the retrieval plumbing works end to end
before a real key is wired in.
"""

import asyncio
import hashlib
import logging
from abc import ABC, abstractmethod

import numpy as np

from app.core.config import get_settings

logger = logging.getLogger(__name__)

GEMINI_EMBED_TIMEOUT_SECONDS = 15.0


class EmbeddingClient(ABC):
    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        raise NotImplementedError


class MockEmbeddings(EmbeddingClient):
    def __init__(self, dim: int | None = None) -> None:
        self._dim = dim or get_settings().embedding_dim

    async def embed(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        seed = int.from_bytes(digest[:8], "big")
        rng = np.random.default_rng(seed)
        vector = rng.normal(size=self._dim)
        vector = vector / np.linalg.norm(vector)
        return vector.tolist()


class GeminiEmbeddings(EmbeddingClient):
    def __init__(self) -> None:
        from google import genai  # imported lazily, see app.llm.client

        settings = get_settings()
        self._client = genai.Client(api_key=settings.gemini_api_key)
        self._model = settings.gemini_embedding_model
        self._output_dim = settings.embedding_dim
        self._fallback = MockEmbeddings(dim=self._output_dim)

    async def embed(self, text: str) -> list[float]:
        try:
            response = await asyncio.wait_for(
                self._client.aio.models.embed_content(
                    model=self._model,
                    contents=text,
                    config={"output_dimensionality": self._output_dim},
                ),
                timeout=GEMINI_EMBED_TIMEOUT_SECONDS,
            )
            return list(response.embeddings[0].values)
        except Exception:
            logger.warning(
                "Gemini embed_content call failed or timed out; falling back to "
                "deterministic mock embedding for this text.",
                exc_info=True,
            )
            return await self._fallback.embed(text)


def get_embedding_client() -> EmbeddingClient:
    settings = get_settings()
    if settings.llm_provider == "gemini":
        return GeminiEmbeddings()
    return MockEmbeddings()
