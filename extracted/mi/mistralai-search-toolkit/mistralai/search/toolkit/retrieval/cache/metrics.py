import time
from threading import Lock

from pydantic import BaseModel, Field
from structlog import get_logger

logger = get_logger(__name__)


class CacheMetricsSnapshot(BaseModel):
    """Immutable snapshot of cache metrics at a point in time."""

    hits: int = Field(description="Total cache hits")
    misses: int = Field(description="Total cache misses")
    errors: int = Field(description="Total cache errors (non-fatal)")
    total_queries: int = Field(description="Total queries processed")
    hit_rate: float = Field(description="Hit rate (0.0 to 1.0)")
    miss_rate: float = Field(description="Miss rate (0.0 to 1.0)")
    avg_hit_similarity: float = Field(description="Average similarity score on cache hits")
    total_embed_time_ms: float = Field(description="Total time spent on cache embeddings (ms)")
    total_lookup_time_ms: float = Field(description="Total time spent on cache lookups (ms)")
    avg_embed_time_ms: float = Field(description="Average embedding time per query (ms)")
    avg_lookup_time_ms: float = Field(description="Average cache lookup time per query (ms)")
    evictions: int = Field(description="Total entries evicted")
    stores: int = Field(description="Total entries stored")


class CacheMetrics:
    """Thread-safe cache metrics collector.

    Tracks hits, misses, errors, latency, and similarity scores.
    Use `snapshot()` to get an immutable view of the current metrics.

    Example::

        metrics = CacheMetrics()
        cached_retriever = CachedRetriever(
            retriever=retriever, cache=cache, embedder=embedder, metrics=metrics,
        )

        # After some queries...
        snap = metrics.snapshot()
        print(f"Hit rate: {snap.hit_rate:.1%}")
        print(f"Avg lookup: {snap.avg_lookup_time_ms:.1f}ms")
    """

    def __init__(self) -> None:
        self._lock = Lock()
        self._hits = 0
        self._misses = 0
        self._errors = 0
        self._evictions = 0
        self._stores = 0
        self._similarity_sum = 0.0
        self._embed_time_ms = 0.0
        self._lookup_time_ms = 0.0

    def record_hit(self, similarity: float) -> None:
        with self._lock:
            self._hits += 1
            self._similarity_sum += similarity

    def record_miss(self) -> None:
        with self._lock:
            self._misses += 1

    def record_error(self) -> None:
        with self._lock:
            self._errors += 1

    def record_eviction(self) -> None:
        with self._lock:
            self._evictions += 1

    def record_store(self) -> None:
        with self._lock:
            self._stores += 1

    def record_embed_time(self, duration_ms: float) -> None:
        with self._lock:
            self._embed_time_ms += duration_ms

    def record_lookup_time(self, duration_ms: float) -> None:
        with self._lock:
            self._lookup_time_ms += duration_ms

    def snapshot(self) -> CacheMetricsSnapshot:
        """Return an immutable snapshot of the current metrics."""
        with self._lock:
            total = self._hits + self._misses
            return CacheMetricsSnapshot(
                hits=self._hits,
                misses=self._misses,
                errors=self._errors,
                total_queries=total,
                hit_rate=self._hits / total if total > 0 else 0.0,
                miss_rate=self._misses / total if total > 0 else 0.0,
                avg_hit_similarity=(self._similarity_sum / self._hits if self._hits > 0 else 0.0),
                total_embed_time_ms=self._embed_time_ms,
                total_lookup_time_ms=self._lookup_time_ms,
                avg_embed_time_ms=(self._embed_time_ms / total if total > 0 else 0.0),
                avg_lookup_time_ms=(self._lookup_time_ms / total if total > 0 else 0.0),
                evictions=self._evictions,
                stores=self._stores,
            )

    def reset(self) -> None:
        """Reset all metrics to zero."""
        with self._lock:
            self._hits = 0
            self._misses = 0
            self._errors = 0
            self._evictions = 0
            self._stores = 0
            self._similarity_sum = 0.0
            self._embed_time_ms = 0.0
            self._lookup_time_ms = 0.0

    def log_summary(self) -> None:
        """Log a summary of the current metrics via structlog."""
        snap = self.snapshot()
        logger.info(
            "Cache metrics summary",
            hits=snap.hits,
            misses=snap.misses,
            hit_rate=f"{snap.hit_rate:.1%}",
            errors=snap.errors,
            avg_hit_similarity=f"{snap.avg_hit_similarity:.3f}",
            avg_embed_time_ms=f"{snap.avg_embed_time_ms:.1f}",
            avg_lookup_time_ms=f"{snap.avg_lookup_time_ms:.1f}",
            evictions=snap.evictions,
            stores=snap.stores,
        )


def _time_ms() -> float:
    """Return current time in milliseconds (monotonic)."""
    return time.monotonic() * 1000
