"""Errors raised by the v1 Qdrant store."""

from __future__ import annotations

from rasa.api.knowledge.v1.exceptions import KnowledgeStoreError


class PayloadNotFoundException(KnowledgeStoreError):
    """Exception raised for errors in missing payloads."""


class QdrantInformationRetrievalException(KnowledgeStoreError):
    """Exception raised for errors in the Qdrant vector store."""
