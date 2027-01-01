"""Mistral Search Index backend: a VectorStoreIndex over the Mistral Search Index REST API.

Also exposes MistralSearchIndexService for index lifecycle.
"""

from typing import Any, cast

from mistralai.client import Mistral
from pydantic import TypeAdapter

from mistralai.search.toolkit.clients.mistral import build_mistral_client
from mistralai.search.toolkit.context import IngestContext, RetrievalContext
from mistralai.search.toolkit.document import ChunkType, Document, SourceId, VespaKey
from mistralai.search.toolkit.embedding import EmbeddingModel
from mistralai.search.toolkit.mistral_search_index._transport import MistralSearchIndexTransport
from mistralai.search.toolkit.mistral_search_index.errors import IndexNotFoundError, raise_if_rejected
from mistralai.search.toolkit.mistral_search_index.filter import And, In, Not
from mistralai.search.toolkit.mistral_search_index.mapping import (
    document_to_input_documents,
    hit_to_search_result,
    nav_chunk_to_search_result,
)
from mistralai.search.toolkit.mistral_search_index.models import (
    MistralSearchIndexInfo,
    MistralSearchIndexResponse,
)
from mistralai.search.toolkit.mistral_search_index.retriever import (
    Filter,
    KeywordRetriever,
    NearestNeighbourRetriever,
    Retriever,
    RRFRetriever,
)
from mistralai.search.toolkit.mistral_search_index.schema import MistralSearchIndexCollectionSchema
from mistralai.search.toolkit.search import (
    GrepMode,
    NavigationDirection,
    SearchResult,
    VectorSearchQuery,
)
from mistralai.search.toolkit.search.errors import (
    ChunkNotFoundError,
    DocumentNotFoundError,
    IndexingError,
)
from mistralai.search.toolkit.search.index import NavigableIndex, RetrievableIndex, VectorStoreIndex

__all__ = ["MistralSearchIndex", "MistralSearchIndexService", "MistralSearchIndexInfo"]


class MistralSearchIndex(VectorStoreIndex, RetrievableIndex[Retriever], NavigableIndex):
    """A VectorStoreIndex backed by the Mistral Search Index REST API.

    Constructed by ``MistralSearchIndexService.get_search_index``, which reads the index from the
    server, or ``MistralSearchIndexService.search_index_from_schema``, which makes no server call.
    Not constructed by callers directly.
    """

    def __init__(
        self,
        collection: MistralSearchIndexCollectionSchema,
        transport: MistralSearchIndexTransport,
    ) -> None:
        self._collection = collection
        self._transport = transport
        self.embedding_model: EmbeddingModel = cast(EmbeddingModel, collection.embedding_model)

    @property
    def index_uuid(self) -> str | None:
        """Server-assigned UUID of the index, populated by ``get_search_index`` or a lifecycle call."""
        return self._transport.index_uuid

    async def read_uuid(self, context: IngestContext | RetrievalContext = RetrievalContext()) -> str:
        """Server-assigned UUID of the index, read on every call as the context's identity.

        Never served from ``index_uuid``: the read is also the check that the context's identity
        can see the index, so a caller that cannot fails here, whoever read it before.
        """
        response = await self._transport.get_index(self._collection.index_name, context=context)
        return response.id

    async def index_document(
        self,
        document: Document,
        context: IngestContext = IngestContext(),
    ) -> None:
        self._collection.validate_document(document)
        wire_docs = document_to_input_documents(document)
        response = await self._transport.ingest_documents(wire_docs, context=context)
        # A document with no result at all was neither accepted nor rejected: the
        # server dropped it. Counting that as success would report an indexed
        # document that is absent from the index.
        if len(response.results) != len(wire_docs):
            raise IndexingError(
                f"Mistral Search Index ingest returned {len(response.results)} results for "
                f"{len(wire_docs)} submitted documents; the unreported documents "
                "were neither accepted nor rejected"
            )
        for result in response.results:
            raise_if_rejected(result)

    async def delete_document(
        self,
        doc_id: VespaKey,
        context: IngestContext = IngestContext(),
    ) -> None:
        response = await self._transport.delete_documents([doc_id], context=context)
        if doc_id in response.missing:
            raise DocumentNotFoundError(doc_id)

    async def search(
        self,
        query: VectorSearchQuery,
        context: RetrievalContext = RetrievalContext(),
    ) -> list[SearchResult]:
        filter = _exclude_filter(query.exclude_ids, query.exclude_source_ids)
        if query.filter is not None:
            # The same DSL, bound to this backend's closed union.
            asked = _FILTER.validate_python(query.filter.model_dump())
            filter = asked if filter is None else And(matches=[filter, asked])
        max_candidates = query.approximate_options.max_candidates
        if query.query is None:
            retriever: Retriever = NearestNeighbourRetriever(
                query_embedding=query.embedding,
                top_k=query.top_k,
                filter=filter,
                max_candidates=max_candidates,
            )
        else:
            # Hybrid ranking: fuse the keyword and vector arms via RRF so both
            # signals shape the result, instead of sending the text as a side
            # note on a nearest-neighbour query the server ignores it on.
            retriever = RRFRetriever(
                top_k=query.top_k,
                filter=filter,
                retrievers=[
                    KeywordRetriever(query=query.query, top_k=query.top_k),
                    NearestNeighbourRetriever(
                        query=query.query,
                        query_embedding=query.embedding,
                        top_k=query.top_k,
                        max_candidates=max_candidates,
                    ),
                ],
            )
        return await self.retrieve(retriever, context)

    async def retrieve(
        self,
        retriever: Retriever,
        context: RetrievalContext = RetrievalContext(),
    ) -> list[SearchResult]:
        if not isinstance(retriever, (KeywordRetriever, NearestNeighbourRetriever, RRFRetriever)):
            raise TypeError(
                "a retriever must be one of KeywordRetriever, NearestNeighbourRetriever, RRFRetriever "
                f"from {KeywordRetriever.__module__}; got {type(retriever).__module__}.{type(retriever).__qualname__}"
            )
        response = await self._transport.retrieve(retriever, context=context)
        return [hit_to_search_result(hit, self._collection.index_name) for hit in response.hits]

    async def navigate(
        self,
        source_id: SourceId,
        start_offset: int,
        end_offset: int,
        direction: NavigationDirection,
        *,
        top_k: int = 1,
        content_type: ChunkType = ChunkType.CONTENT,
        context: RetrievalContext = RetrievalContext(),
    ) -> list[SearchResult]:
        response = await self._transport.navigate(
            {
                "source_id": source_id,
                "start_offset": start_offset,
                "end_offset": end_offset,
                "direction": direction.value,
                "top_k": top_k,
                "content_type": content_type.value,
            },
            context=context,
        )
        return self._nav_results(response)

    async def read(
        self,
        source_id: SourceId,
        start_offset: int | None,
        end_offset: int | None,
        *,
        content_type: ChunkType = ChunkType.CONTENT,
        top_k: int = 20,
        context: RetrievalContext = RetrievalContext(),
    ) -> list[SearchResult]:
        body: dict[str, Any] = {
            "source_id": source_id,
            "top_k": top_k,
            "content_type": content_type.value,
        }
        if start_offset is not None:
            body["start_offset"] = start_offset
        if end_offset is not None:
            body["end_offset"] = end_offset
        response = await self._transport.read(body, context=context)
        return self._nav_results(response)

    async def grep(
        self,
        source_id: SourceId,
        pattern: str,
        *,
        mode: GrepMode = GrepMode.PHRASE,
        content_type: ChunkType = ChunkType.CONTENT,
        top_k: int = 5,
        context: RetrievalContext = RetrievalContext(),
    ) -> list[SearchResult]:
        response = await self._transport.grep(
            {
                "source_id": source_id,
                "pattern": pattern,
                "mode": mode.value,
                "top_k": top_k,
                "content_type": content_type.value,
            },
            context=context,
        )
        return self._nav_results(response)

    async def get_chunk(
        self,
        chunk_id: VespaKey,
        *,
        context: RetrievalContext = RetrievalContext(),
    ) -> SearchResult | None:
        try:
            response = await self._transport.get_chunk(chunk_id, context=context)
        except ChunkNotFoundError:
            return None
        if not response.chunks:
            return None
        return nav_chunk_to_search_result(response.chunks[0], self._collection.index_name)

    def _nav_results(self, response: Any) -> list[SearchResult]:
        return [nav_chunk_to_search_result(chunk, self._collection.index_name) for chunk in response.chunks]


class MistralSearchIndexService:
    """Runtime handle: resolves a collection to a live store and drives index lifecycle.

    The server is the source of truth for what indexes exist and their schemas.
    ``get_search_index`` reads the schema from the server; ``create_index`` and
    ``update_index`` push a locally-declared schema to the server.
    ``search_index_from_schema`` trusts a locally-declared schema instead, for callers that
    cannot or should not read the index when they build it.

    Every method that calls the server takes a call context whose Mistral client headers are
    sent with the request, so a context carrying an ``Authorization`` header makes the call as
    that identity.
    """

    def __init__(self, client: Mistral | None = None) -> None:
        self._client = client or build_mistral_client()

    async def get_search_index(
        self,
        index_name: str,
        *,
        context: RetrievalContext = RetrievalContext(),
    ) -> MistralSearchIndex:
        """Resolve a live index to a store, reading schema and UUID from the server."""
        transport = MistralSearchIndexTransport(self._client, index_name)
        response = await transport.get_index(index_name, context=context)
        embedding_model = _embedding_from_config(response.config)
        collection = MistralSearchIndexCollectionSchema.from_server(
            name=response.name,
            embedding_model=embedding_model,
            wire_schema=response.schema_,
        )
        return MistralSearchIndex(collection, transport)

    def search_index_from_schema(self, schema: MistralSearchIndexCollectionSchema) -> MistralSearchIndex:
        """Build a store from a locally-declared schema, without a server call.

        For an identity that cannot read the index when the store is built, such as a worker
        whose calls act as each run's user. Every call then acts as its context's identity, and
        ``read_uuid`` reads the UUID. The schema must match the server's: a
        mismatch surfaces as rejected documents or failed searches, not here.
        """
        return MistralSearchIndex(schema, MistralSearchIndexTransport(self._client, schema.index_name))

    async def create_index(
        self,
        schema: MistralSearchIndexCollectionSchema,
        *,
        context: IngestContext = IngestContext(),
    ) -> MistralSearchIndexInfo:
        """Provision a new index on the server from a locally-declared schema."""
        transport = MistralSearchIndexTransport(self._client, schema.index_name)
        response = await transport.create_index(
            schema.index_name,
            schema.to_wire_schema(),
            schema.to_wire_config(),
            context=context,
        )
        return _to_info(response)

    async def update_index(
        self,
        schema: MistralSearchIndexCollectionSchema,
        *,
        context: IngestContext = IngestContext(),
    ) -> MistralSearchIndexInfo:
        """Update an existing index's schema on the server."""
        transport = MistralSearchIndexTransport(self._client, schema.index_name)
        response = await transport.update_index(schema.index_name, schema.to_wire_schema(), context=context)
        return _to_info(response)

    async def delete_index(
        self,
        index_name: str,
        *,
        context: IngestContext = IngestContext(),
    ) -> MistralSearchIndexInfo:
        """Delete an index from the server."""
        transport = MistralSearchIndexTransport(self._client, index_name)
        response = await transport.delete_index(index_name, context=context)
        return MistralSearchIndexInfo(id=response.id, name=response.name, status=response.status)

    async def get_index_info(
        self,
        index_name: str,
        *,
        context: RetrievalContext = RetrievalContext(),
    ) -> MistralSearchIndexInfo:
        """Fetch the index's identity and lifecycle state from the server."""
        transport = MistralSearchIndexTransport(self._client, index_name)
        response = await transport.get_index(index_name, context=context)
        return _to_info(response)

    async def index_exists(
        self,
        index_name: str,
        *,
        context: RetrievalContext = RetrievalContext(),
    ) -> bool:
        """Whether an index with this name exists on the server."""
        transport = MistralSearchIndexTransport(self._client, index_name)
        try:
            await transport.get_index(index_name, context=context)
            return True
        except IndexNotFoundError:
            return False


def _embedding_from_config(config: dict[str, Any]) -> EmbeddingModel:
    """Reconstruct an EmbeddingModel from the server's wire config dict."""
    embedding_dict = config.get("embedding", {})
    return TypeAdapter(EmbeddingModel).validate_python(embedding_dict)


def _to_info(response: MistralSearchIndexResponse) -> MistralSearchIndexInfo:
    return MistralSearchIndexInfo(
        id=response.id,
        name=response.name,
        status=response.status,
        status_message=response.status_message,
    )


_FILTER: TypeAdapter[Filter] = TypeAdapter(Filter)


def _exclude_filter(exclude_ids: set[str], exclude_source_ids: set[str]) -> Filter | None:
    """Build a filter excluding specific chunk ids and source ids from results."""
    negations: list[Filter] = []
    if exclude_ids:
        negations.append(Not(match=In(field="id", values=sorted(exclude_ids))))
    if exclude_source_ids:
        negations.append(Not(match=In(field="source_id", values=sorted(exclude_source_ids))))
    if not negations:
        return None
    return negations[0] if len(negations) == 1 else And(matches=negations)
