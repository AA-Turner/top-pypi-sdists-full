"""Deprecated — use mistralai.search.toolkit.embedding instead."""

import warnings

from mistralai.search.toolkit.embedding import (
    MODEL_128_EMBEDDING,
    MODEL_256_EMBEDDING,
    MODEL_1024_EMBEDDING,
    Embedder,
    EmbedderException,
    EmbedderInstrumentation,
    EmbeddingResult,
    MistralBatchEmbeddingResult,
    MistralEmbedder,
    TooManyTokensException,
)

warnings.warn(
    "mistralai.search.toolkit.embedders is deprecated; use mistralai.search.toolkit.embedding instead",
    DeprecationWarning,
    stacklevel=2,
)

__all__ = [
    "Embedder",
    "EmbedderException",
    "EmbedderInstrumentation",
    "EmbeddingResult",
    "MistralBatchEmbeddingResult",
    "MistralEmbedder",
    "TooManyTokensException",
    "MODEL_1024_EMBEDDING",
    "MODEL_256_EMBEDDING",
    "MODEL_128_EMBEDDING",
]
