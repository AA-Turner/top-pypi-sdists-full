from abc import ABC, abstractmethod
from collections.abc import Callable
from enum import StrEnum

from structlog import get_logger

from mistralai.search.toolkit.retrieval.cache.models import CacheEntry


class EvictionPolicy(StrEnum):
    """Cache eviction policies."""

    LRU = "lru"  # Least Recently Used
    LFU = "lfu"  # Least Frequently Used
    FIFO = "fifo"  # First In First Out


logger = get_logger(__name__)


class CacheBackend(ABC):
    """Storage and similarity-search backend for :class:`SemanticCache`.

    Implementations handle *where* entries live (memory, Chroma, Redis, ...),
    *how* similarity candidates are retrieved, and *when* entries are evicted
    (capacity limits, TTL).

    Backends that perform capacity eviction inside :meth:`store` should call
    :attr:`on_evict` for each evicted entry so that the owning
    :class:`SemanticCache` can forward the notification to metrics / callbacks.
    """

    on_evict: Callable[[CacheEntry], None] | None = None

    @property
    @abstractmethod
    def max_entries(self) -> int:
        """Maximum number of entries the backend will hold."""

    @abstractmethod
    async def search(
        self,
        query_embedding: list[float],
        namespace: str,
        n_results: int,
    ) -> list[tuple[CacheEntry, float]]:
        """Return up to *n_results* candidate entries with their similarity scores.

        Results are ordered by descending similarity.  Expired entries (if the
        backend supports TTL) must be filtered out before returning.
        """

    @abstractmethod
    async def store(self, entry: CacheEntry) -> None:
        """Persist a single cache entry."""

    @abstractmethod
    async def delete(self, entry_id: str) -> None:
        """Remove an entry by its ID."""

    @abstractmethod
    async def get_all(self, namespace: str | None = None) -> list[CacheEntry]:
        """Return all entries, optionally filtered by *namespace*."""

    @abstractmethod
    async def count(self, namespace: str | None = None) -> int:
        """Return the number of stored entries."""

    @abstractmethod
    async def clear(self) -> None:
        """Remove every entry."""

    @abstractmethod
    async def update_hit(self, entry: CacheEntry) -> None:
        """Persist the hit-count / last-accessed-at update after a cache hit."""


class SemanticCache:
    """Semantic cache that finds entries by embedding similarity.

    Orchestrates a :class:`CacheBackend` (storage, eviction, TTL) with
    a similarity threshold for match decisions.
    """

    def __init__(
        self,
        backend: CacheBackend,
        similarity_threshold: float = 0.95,
        on_evict: Callable[[CacheEntry], None] | None = None,
    ) -> None:
        self.backend = backend
        self.similarity_threshold = similarity_threshold
        self._on_evict_callbacks: list[Callable[[CacheEntry], None]] = []
        if on_evict is not None:
            self._on_evict_callbacks.append(on_evict)
        self.backend.on_evict = self._notify_eviction

    def add_eviction_callback(self, on_evict: Callable[[CacheEntry], None]) -> None:
        """Register a callback invoked after automatic cache evictions.

        Multiple callbacks can be registered; each is called in order.
        """
        self._on_evict_callbacks.append(on_evict)

    def _notify_eviction(self, entry: CacheEntry) -> None:
        for cb in self._on_evict_callbacks:
            try:
                cb(entry)
            except Exception:
                logger.warning("Eviction callback failed", entry_id=entry.id, exc_info=True)

    async def get(
        self,
        query_embedding: list[float],
        namespace: str,
        top_k: int,
    ) -> tuple[CacheEntry, float] | None:
        """Find the best matching entry above the similarity threshold."""
        candidates = await self.backend.search(query_embedding, namespace, n_results=self.backend.max_entries)

        best_entry: CacheEntry | None = None
        best_sim = -1.0

        for entry, similarity in candidates:
            if similarity >= self.similarity_threshold and entry.top_k >= top_k and similarity > best_sim:
                best_sim = similarity
                best_entry = entry

        if best_entry is not None:
            best_entry.record_hit()
            await self.backend.update_hit(best_entry)
            return best_entry, best_sim

        return None

    async def put(self, entry: CacheEntry) -> None:
        """Store an entry, evicting if the cache is full.

        After storing, any existing entry in the same namespace that is
        semantically equivalent but has a lower ``top_k`` is removed so
        that only the most complete version is kept.
        """
        await self.backend.store(entry)

        # Remove entries superseded by a higher top_k
        candidates = await self.backend.search(
            entry.query_embedding, entry.namespace, n_results=self.backend.max_entries
        )
        for candidate, similarity in candidates:
            if candidate.id != entry.id and similarity >= self.similarity_threshold and candidate.top_k < entry.top_k:
                await self.backend.delete(candidate.id)
                self._notify_eviction(candidate)

    async def invalidate(self, namespace: str | None = None) -> int:
        """Remove entries in *namespace* (or all if ``None``)."""
        entries = await self.backend.get_all(namespace)
        for entry in entries:
            await self.backend.delete(entry.id)
        return len(entries)

    async def clear(self) -> None:
        """Remove all entries."""
        await self.backend.clear()

    async def size(self, namespace: str | None = None) -> int:
        """Return the number of cached entries."""
        return await self.backend.count(namespace)
