"""Deprecated — use mistralai.search.toolkit.embedding.mistral_embedder instead."""

from mistralai.search.toolkit.embedding.mistral_embedder import (
    MODEL_128_EMBEDDING,
    MODEL_256_EMBEDDING,
    MODEL_1024_EMBEDDING,
    MistralBatchEmbeddingResult,
    MistralEmbedder,
)

__all__ = [
    "MODEL_1024_EMBEDDING",
    "MODEL_128_EMBEDDING",
    "MODEL_256_EMBEDDING",
    "MistralBatchEmbeddingResult",
    "MistralEmbedder",
]
