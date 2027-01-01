"""Mantle knowledge store contract — version 1.

A custom store subclasses ``KnowledgeStore`` and implements ``connect`` and
``search``. Builtins (``FAISSStore``, ``QdrantStore``, ``MilvusStore``) live
beside that base.

Publishing this package under ``rasa.api.knowledge.v1`` is enough for the
versioning framework to discover it — no registration call is required.
"""

from __future__ import annotations

from rasa.api.knowledge.v1.base import KnowledgeStore
from rasa.api.knowledge.v1.embeddings import EmbeddingResponse, Embeddings
from rasa.api.knowledge.v1.exceptions import KnowledgeStoreError
from rasa.api.knowledge.v1.faiss import FAISSStore
from rasa.api.knowledge.v1.milvus import MilvusStore
from rasa.api.knowledge.v1.qdrant import QdrantStore
from rasa.api.knowledge.v1.types import (
    Document,
    KnowledgeStoreSettings,
    SearchRequest,
    SearchResult,
    SearchResultList,
)

__all__ = [
    "Document",
    "EmbeddingResponse",
    "Embeddings",
    "FAISSStore",
    "KnowledgeStore",
    "KnowledgeStoreError",
    "KnowledgeStoreSettings",
    "MilvusStore",
    "QdrantStore",
    "SearchRequest",
    "SearchResult",
    "SearchResultList",
]
