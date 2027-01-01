"""CALM compatibility wrapper for the v1 Qdrant knowledge store."""

from __future__ import annotations

from typing import Any, Dict, Text

from rasa.api.knowledge.v1 import qdrant as v1_qdrant
from rasa.api.knowledge.v1.exceptions import KnowledgeStoreError
from rasa.api.knowledge.v1.qdrant import QdrantStore as V1QdrantStore
from rasa.api.knowledge.v1.types import KnowledgeStoreSettings, SearchRequest
from rasa.core.information_retrieval._results import to_core_search_results
from rasa.core.information_retrieval.information_retrieval import (
    InformationRetrieval,
    InformationRetrievalException,
    SearchResultList,
)
from rasa.utils.endpoints import EndpointConfig


class PayloadNotFoundException(InformationRetrievalException):
    """Exception raised for errors in missing payloads."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__()

    def __str__(self) -> str:
        return self.base_message + self.message + f"{self.__cause__}"


class QdrantInformationRetrievalException(InformationRetrievalException):
    """Exception raised for errors in the Qdrant vector store."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__()

    def __str__(self) -> str:
        return self.base_message + self.message + f"{self.__cause__}"


class Qdrant_Store(V1QdrantStore, InformationRetrieval):  # type: ignore[misc]
    """CALM ``EndpointConfig`` entry to the ported Qdrant store."""

    def connect(self, config: EndpointConfig) -> None:  # type: ignore[override]
        """Connect using connection keys from ``config.kwargs``."""
        V1QdrantStore.connect(self, KnowledgeStoreSettings(params=dict(config.kwargs)))

    async def search(  # type: ignore[override]
        self, query: Text, tracker_state: Dict[str, Any], threshold: float = 0.0
    ) -> SearchResultList:
        """Search for a document in the Qdrant vector store."""
        try:
            found = await V1QdrantStore.search(
                self,
                SearchRequest.model_construct(query=query, threshold=threshold),
            )
        except v1_qdrant.PayloadNotFoundException as error:
            raise PayloadNotFoundException(error.message) from error.__cause__
        except v1_qdrant.QdrantInformationRetrievalException as error:
            raise QdrantInformationRetrievalException(
                error.message
            ) from error.__cause__
        except KnowledgeStoreError as error:
            raise InformationRetrievalException() from error
        return to_core_search_results(found)
