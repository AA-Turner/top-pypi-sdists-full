"""CALM compatibility wrapper for the v1 FAISS knowledge store."""

from __future__ import annotations

from typing import Any, Dict, Text

from rasa.api.knowledge.v1.exceptions import KnowledgeStoreError
from rasa.api.knowledge.v1.faiss import (
    DEFAULT_CHUNK_OVERLAP as DEFAULT_CHUNK_OVERLAP,
)
from rasa.api.knowledge.v1.faiss import DEFAULT_CHUNK_SIZE as DEFAULT_CHUNK_SIZE
from rasa.api.knowledge.v1.faiss import DEFAULT_SEARCH_K as DEFAULT_SEARCH_K
from rasa.api.knowledge.v1.faiss import (
    DISTANCE_METRIC_INNER_PRODUCT as DISTANCE_METRIC_INNER_PRODUCT,
)
from rasa.api.knowledge.v1.faiss import DISTANCE_METRIC_L2 as DISTANCE_METRIC_L2
from rasa.api.knowledge.v1.faiss import EMBEDDING_BATCH_SIZE as EMBEDDING_BATCH_SIZE
from rasa.api.knowledge.v1.faiss import INDEX_FAISS_FILENAME as INDEX_FAISS_FILENAME
from rasa.api.knowledge.v1.faiss import (
    LEGACY_PICKLE_FILENAME as LEGACY_PICKLE_FILENAME,
)
from rasa.api.knowledge.v1.faiss import (
    LEGACY_RETRAIN_ERROR_MESSAGE as LEGACY_RETRAIN_ERROR_MESSAGE,
)
from rasa.api.knowledge.v1.faiss import (
    MISSING_INDEX_ERROR_MESSAGE as MISSING_INDEX_ERROR_MESSAGE,
)
from rasa.api.knowledge.v1.faiss import STORE_JSON_FILENAME as STORE_JSON_FILENAME
from rasa.api.knowledge.v1.faiss import STORE_JSON_VERSION as STORE_JSON_VERSION
from rasa.api.knowledge.v1.faiss import FAISSStore as V1FAISSStore
from rasa.api.knowledge.v1.faiss import LegacyFaissModelError as LegacyFaissModelError
from rasa.api.knowledge.v1.faiss import MissingFaissIndexError as MissingFaissIndexError
from rasa.api.knowledge.v1.types import KnowledgeStoreSettings, SearchRequest
from rasa.core.information_retrieval._results import to_core_search_results
from rasa.core.information_retrieval.information_retrieval import (
    InformationRetrieval,
    InformationRetrievalException,
    SearchResultList,
)
from rasa.utils.endpoints import EndpointConfig


class FAISS_Store(V1FAISSStore, InformationRetrieval):
    """CALM search signature for the ported in-model FAISS store.

    Construction, persistence, and similarity search are the v1 implementation.
    """

    def connect(  # type: ignore[override]
        self, config: EndpointConfig | None = None
    ) -> None:
        """In-model FAISS does not connect to a remote server.

        Enterprise Search calls this with no vector-store endpoint when FAISS
        is the default in-model store.
        """
        params = dict(config.kwargs) if config is not None else {}
        V1FAISSStore.connect(self, KnowledgeStoreSettings(params=params))

    async def search(  # type: ignore[override]
        self, query: Text, tracker_state: Dict[str, Any], threshold: float = 0.0
    ) -> SearchResultList:
        """Search the in-model FAISS index."""
        try:
            found = await V1FAISSStore.search(
                self,
                SearchRequest.model_construct(query=query, threshold=threshold),
            )
        except KnowledgeStoreError as error:
            raise InformationRetrievalException() from (error.__cause__ or error)
        return to_core_search_results(found)
