"""Mantle ``KnowledgeStore`` abstract base (``rasa.api.knowledge.v1``)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from rasa.api.knowledge.v1.embeddings import Embeddings
from rasa.api.knowledge.v1.types import (
    KnowledgeStoreSettings,
    SearchRequest,
    SearchResultList,
)


class KnowledgeStore(ABC):
    """Published Mantle contract for custom document search backends.

    Customers subclass this base and import it from ``rasa.api.knowledge.v1``.
    YAML names the class only; the import names the version.

    A custom store implements ``connect`` and ``search``.
    """

    def __init__(self, embeddings: Embeddings) -> None:
        self.embeddings = embeddings

    @abstractmethod
    def connect(self, settings: KnowledgeStoreSettings) -> None:
        """Connect or configure the store using Mantle settings."""

    @abstractmethod
    async def search(self, request: SearchRequest) -> SearchResultList:
        """Search for documents matching ``request``."""
