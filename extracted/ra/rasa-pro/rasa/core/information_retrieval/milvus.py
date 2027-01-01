"""CALM compatibility wrapper for the v1 Milvus knowledge store."""

from __future__ import annotations

from typing import Any, Dict, Text

from rasa.api.knowledge.v1.exceptions import KnowledgeStoreError
from rasa.api.knowledge.v1.milvus import DEFAULT_METRIC_TYPE as DEFAULT_METRIC_TYPE
from rasa.api.knowledge.v1.milvus import MilvusStore as V1MilvusStore
from rasa.api.knowledge.v1.milvus import _passes_threshold as _passes_threshold
from rasa.api.knowledge.v1.types import KnowledgeStoreSettings, SearchRequest
from rasa.core.information_retrieval._results import to_core_search_results
from rasa.core.information_retrieval.information_retrieval import (
    InformationRetrieval,
    InformationRetrievalException,
    SearchResultList,
)
from rasa.utils.endpoints import EndpointConfig


class Milvus_Store(V1MilvusStore, InformationRetrieval):  # type: ignore[misc]
    """CALM ``EndpointConfig`` entry to the ported Milvus store."""

    def connect(self, config: EndpointConfig) -> None:  # type: ignore[override]
        """Connect using connection keys from ``config.kwargs``."""
        V1MilvusStore.connect(self, KnowledgeStoreSettings(params=dict(config.kwargs)))

    async def search(  # type: ignore[override]
        self, query: Text, tracker_state: Dict[str, Any], threshold: float = 0.0
    ) -> SearchResultList:
        """Search for documents in the Milvus store."""
        try:
            found = await V1MilvusStore.search(
                self,
                SearchRequest.model_construct(query=query, threshold=threshold),
            )
        except KnowledgeStoreError as error:
            raise InformationRetrievalException() from (error.__cause__ or error)
        return to_core_search_results(found)
