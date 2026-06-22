"""Embedding generation wrappers for local sentence-transformers and Gemini APIs."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from sentence_transformers import SentenceTransformer

from phase_0_foundation.config.settings import EmbeddingProvider, Settings
from phase_0_foundation.shared.exceptions import ConfigurationError, ProviderError

if TYPE_CHECKING:
    pass


class BaseEmbedder(ABC):
    """Abstract base class for all embedding providers."""

    @abstractmethod
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of text strings."""
        pass


class LocalEmbedder(BaseEmbedder):
    """Local SentenceTransformer embedder (runs on CPU/GPU, $0 cost)."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        # Lazy load model to speed up CLI startups if not embedding
        self._model: SentenceTransformer | None = None

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        embeddings = self.model.encode(texts, show_progress_bar=False)
        return [e.tolist() for e in embeddings]


class GeminiEmbedder(BaseEmbedder):
    """Gemini API-based embedder."""

    def __init__(self, settings: Settings) -> None:
        if not settings.gemini_api_key:
            raise ConfigurationError(
                "GEMINI_API_KEY is required to use the Gemini embedding provider."
            )
        import google.generativeai as genai

        genai.configure(api_key=settings.gemini_api_key.get_secret_value())
        self.model_name = settings.gemini_embedding_model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        import google.generativeai as genai

        try:
            # The SDK supports batch embedding
            response = genai.embed_content(
                model=self.model_name,
                content=texts,
                task_type="retrieval_document",
            )
            # Response['embedding'] is a list of embeddings
            embeddings = response.get("embedding", [])
            return [list(e) for e in embeddings]
        except Exception as e:
            raise ProviderError(f"Gemini embedding API error: {e}") from e


def get_embedder(settings: Settings) -> BaseEmbedder:
    """Factory to get the configured embedder instance."""
    if settings.embedding_provider == EmbeddingProvider.LOCAL:
        return LocalEmbedder(settings.local_embedding_model)
    elif settings.embedding_provider == EmbeddingProvider.GEMINI:
        return GeminiEmbedder(settings)
    else:
        raise ValueError(
            f"Unsupported embedding provider: {settings.embedding_provider}"
        )
