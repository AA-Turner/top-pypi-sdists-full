"""Narrow embeddings surface handed to Mantle knowledge stores."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from rasa.shared.providers.embedding.embedding_response import (
    EmbeddingResponse as EmbeddingResponse,
)

__all__ = ["EmbeddingResponse", "Embeddings"]


@runtime_checkable
class Embeddings(Protocol):
    """Versioned embeddings call-in surface for ``KnowledgeStore``."""

    def embed(self, documents: list[str], **kwargs: Any) -> EmbeddingResponse:
        """Embed ``documents`` synchronously."""
        ...

    async def aembed(self, documents: list[str], **kwargs: Any) -> EmbeddingResponse:
        """Embed ``documents`` asynchronously."""
        ...
