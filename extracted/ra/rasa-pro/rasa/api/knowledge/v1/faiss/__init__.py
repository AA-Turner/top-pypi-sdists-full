"""Version 1 FAISS knowledge store.

CALM and other callers import this package as ``rasa.api.knowledge.v1.faiss``.
The names below stay importable from that path.
"""

from __future__ import annotations

from rasa.api.knowledge.v1.faiss.constants import (
    BYTES_PER_GIBIBYTE,
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_SEARCH_K,
    DISTANCE_METRIC_INNER_PRODUCT,
    DISTANCE_METRIC_L2,
    EMBEDDING_BATCH_SIZE,
    INDEX_FAISS_FILENAME,
    LARGE_DOCUMENT_WARNING_GIBIBYTES,
    LEGACY_PICKLE_FILENAME,
    LEGACY_RETRAIN_ERROR_MESSAGE,
    MISSING_INDEX_ERROR_MESSAGE,
    STORE_JSON_FILENAME,
    STORE_JSON_VERSION,
)
from rasa.api.knowledge.v1.faiss.exceptions import (
    LegacyFaissModelError,
    MissingFaissIndexError,
)
from rasa.api.knowledge.v1.faiss.knowledge import FAISSStore

__all__ = [
    "BYTES_PER_GIBIBYTE",
    "DEFAULT_CHUNK_OVERLAP",
    "DEFAULT_CHUNK_SIZE",
    "DEFAULT_SEARCH_K",
    "DISTANCE_METRIC_INNER_PRODUCT",
    "DISTANCE_METRIC_L2",
    "EMBEDDING_BATCH_SIZE",
    "FAISSStore",
    "INDEX_FAISS_FILENAME",
    "LARGE_DOCUMENT_WARNING_GIBIBYTES",
    "LEGACY_PICKLE_FILENAME",
    "LEGACY_RETRAIN_ERROR_MESSAGE",
    "LegacyFaissModelError",
    "MISSING_INDEX_ERROR_MESSAGE",
    "MissingFaissIndexError",
    "STORE_JSON_FILENAME",
    "STORE_JSON_VERSION",
]
