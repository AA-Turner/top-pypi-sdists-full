import hashlib
from collections.abc import Hashable
from typing import Protocol, runtime_checkable

from structlog import get_logger

from mistralai.search.toolkit.context import RetrievalContext
from mistralai.search.toolkit.embedding import Embedder
from mistralai.search.toolkit.retrieval.cache.core import SemanticCache
from mistralai.search.toolkit.retrieval.cache.metrics import CacheMetrics, _time_ms
from mistralai.search.toolkit.retrieval.cache.models import CacheEntry
from mistralai.search.toolkit.retrieval.query_engine import (
    DEFAULT_TOP_K,
    QueryEngine,
    QueryEngineResult,
)


@runtime_checkable
class CacheableContext(Protocol):
    """Protocol for retrieval contexts that participate in cache keying.

    Contexts that implement this protocol control which of their fields
    affect the cache key.  Contexts that do *not* implement it are treated
    as identical for caching purposes (same behaviour as a bare
    ``RetrievalContext()``).
    """

    def cache_key(self) -> Hashable: ...


logger = get_logger(__name__)


class CachedQueryEngine:
    """Wraps a QueryEngine with semantic caching.

    Cache is checked BEFORE query rewriting to save maximum cost on hits.
    On cache hit, returns cached QueryEngineResult without running the pipeline.
    On cache miss, runs the full pipeline and caches the result.

    Cache failures are non-fatal: errors are logged and the uncached path is used.
    """

    def __init__(
        self,
        engine: QueryEngine,
        cache: SemanticCache,
        embedder: Embedder,
        namespace: str = "query_engine",
        metrics: CacheMetrics | None = None,
        max_cacheable_top_k: int = 20,
    ) -> None:
        self._engine = engine
        self._cache = cache
        self._embedder = embedder
        self._namespace = namespace
        self._metrics = metrics
        self._max_cacheable_top_k = max_cacheable_top_k
        if self._metrics:
            self._cache.add_eviction_callback(self._on_cache_eviction)

    def _on_cache_eviction(self, entry: CacheEntry) -> None:
        if self._metrics and entry.namespace.startswith(self._namespace + ":"):
            self._metrics.record_eviction()

    async def search(
        self,
        query: str,
        top_k: int = DEFAULT_TOP_K,
        include_metadata: bool = True,
        include_content: bool = True,
        context: RetrievalContext = RetrievalContext(),
        exclude_ids: set[str] | None = None,
    ) -> QueryEngineResult:
        """Perform a cached search using the query engine pipeline.

        Args:
            query: Original search query string.
            top_k: Maximum number of results to return.
            include_metadata: Whether to include metadata in results.
            include_content: Whether to include content in results.
            context: Retrieval context.
            exclude_ids: Chunk ids to exclude from retrieval. When set, the
                cache is bypassed: an exclusion set that grows every turn (the
                agentic-loop case) would never hit and would only bloat the cache.

        Returns:
            QueryEngineResult containing results and metadata.
        """
        # A context is cacheable if it's a plain RetrievalContext or
        # explicitly opts in via the CacheableContext protocol.
        cacheable_context = context == RetrievalContext() or isinstance(context, CacheableContext)

        if exclude_ids or top_k > self._max_cacheable_top_k or not cacheable_context:
            return await self._engine.search(
                query=query,
                top_k=top_k,
                include_metadata=include_metadata,
                include_content=include_content,
                context=context,
                exclude_ids=exclude_ids,
            )

        ctx_key = context.cache_key() if isinstance(context, CacheableContext) else ()
        key_hash = hashlib.sha256(repr((ctx_key, include_metadata, include_content)).encode()).hexdigest()[:16]
        namespace = f"{self._namespace}:{key_hash}"

        # Embed the query (needed for both cache lookup and store)
        query_embedding: list[float] | None = None
        try:
            t0 = _time_ms()
            query_embedding = await self._embedder.embed_query(query, context=context)
            if self._metrics:
                self._metrics.record_embed_time(_time_ms() - t0)
        except Exception:
            if self._metrics:
                self._metrics.record_error()
                self._metrics.record_miss()
            logger.warning(
                "Query engine cache embed failed, running full pipeline",
                exc_info=True,
            )

        # Check cache before rewriting
        if query_embedding is not None:
            try:
                t0 = _time_ms()
                match = await self._cache.get(query_embedding, namespace, top_k)
                if self._metrics:
                    self._metrics.record_lookup_time(_time_ms() - t0)

                if match:
                    entry, similarity = match
                    if self._metrics:
                        self._metrics.record_hit(similarity)
                    logger.info(
                        "Query engine cache hit",
                        namespace=namespace,
                        similarity=similarity,
                    )
                    return QueryEngineResult(
                        original_query=query,
                        search_query=entry.query,
                        results=entry.results[:top_k],
                    )

                if self._metrics:
                    self._metrics.record_miss()
            except Exception:
                if self._metrics:
                    self._metrics.record_error()
                    self._metrics.record_miss()
                logger.warning(
                    "Query engine cache lookup failed, running full pipeline",
                    exc_info=True,
                )

        # Cache miss - run full pipeline
        result = await self._engine.search(
            query=query,
            top_k=top_k,
            include_metadata=include_metadata,
            include_content=include_content,
            context=context,
        )

        # Store result in cache (only if non-empty results)
        if query_embedding is not None and len(result.results) > 0:
            try:
                entry = CacheEntry(
                    query=query,
                    query_embedding=query_embedding,
                    results=result.results,
                    namespace=namespace,
                    top_k=top_k,
                )
                await self._cache.put(entry)
                if self._metrics:
                    self._metrics.record_store()
            except Exception:
                if self._metrics:
                    self._metrics.record_error()
                logger.warning(
                    "Query engine cache store failed",
                    exc_info=True,
                )

        return result
