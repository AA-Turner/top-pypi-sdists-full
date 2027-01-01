import threading
from collections import OrderedDict

import numpy as np
from numpy.typing import NDArray

from mistralai.search.toolkit.retrieval.cache.core import CacheBackend, EvictionPolicy
from mistralai.search.toolkit.retrieval.cache.models import CacheEntry


class LSHIndex:
    """Locality-Sensitive Hashing index using random hyperplane projections.

    For each of the *num_tables* hash tables, a random projection matrix of
    shape ``(num_bits, dim)`` is sampled from N(0, 1).  Hashing a vector
    projects it onto the hyperplanes and takes the sign bits, producing a
    *num_bits*-bit integer key.
    """

    def __init__(
        self,
        dim: int,
        num_bits: int = 10,
        num_tables: int = 5,
        seed: int | None = None,
    ) -> None:
        self.dim = dim
        self.num_bits = num_bits
        self.num_tables = num_tables
        rng = np.random.default_rng(seed)
        self._projections: list[NDArray[np.float64]] = [rng.standard_normal((num_bits, dim)) for _ in range(num_tables)]
        # Pre-compute powers of 2 for vectorized bit-packing
        self._bit_powers: NDArray[np.int64] = 1 << np.arange(num_bits - 1, -1, -1, dtype=np.int64)

    def hash(self, embedding: NDArray[np.float64], table_idx: int) -> int:
        proj = self._projections[table_idx]
        bits = (proj @ embedding) >= 0
        return int(bits @ self._bit_powers)

    def bucket_keys(self, embedding: NDArray[np.float64]) -> list[tuple[int, int]]:
        """Return (table_idx, hash_value) for each table."""
        return [(i, self.hash(embedding, i)) for i in range(self.num_tables)]


def _normalize(v: NDArray[np.float64]) -> NDArray[np.float64]:
    norm = np.linalg.norm(v)
    if norm == 0.0:
        return v
    return v / norm


class InMemoryCacheBackend(CacheBackend):
    """In-memory cache backend using LSH for sub-linear similarity search.

    Entries are stored in an :class:`OrderedDict` and indexed across
    multiple LSH hash tables.  No external dependencies beyond numpy.

    Embeddings are stored separately as pre-normalized numpy arrays to
    avoid repeated conversion from ``list[float]`` and to make cosine
    similarity a single dot product.

    Eviction and TTL are handled internally:

    - **Capacity eviction** happens inside :meth:`store` — when the cache
      is full, entries are evicted according to *eviction_policy* and
      reported via :attr:`on_evict`.
    - **TTL filtering** happens inside :meth:`search` — expired entries
      are silently removed and never returned as candidates.
    """

    def __init__(
        self,
        dim: int,
        max_entries: int = 1000,
        ttl_seconds: int | None = None,
        eviction_policy: EvictionPolicy = EvictionPolicy.LRU,
        num_bits: int = 10,
        num_tables: int = 5,
        seed: int | None = None,
    ) -> None:
        self._dim = dim
        self._max_entries = max_entries
        self._ttl_seconds = ttl_seconds
        self._eviction_policy = eviction_policy
        self._lsh = LSHIndex(dim=dim, num_bits=num_bits, num_tables=num_tables, seed=seed)
        self._entries: OrderedDict[str, CacheEntry] = OrderedDict()
        # Pre-normalized numpy embeddings keyed by entry ID
        self._embeddings: dict[str, NDArray[np.float64]] = {}
        # (table_idx, hash_value) -> set of entry IDs
        self._buckets: dict[tuple[int, int], set[str]] = {}
        # Namespace -> entry count for O(1) count-by-namespace
        self._ns_counts: dict[str, int] = {}
        self._lock = threading.Lock()

    @property
    def max_entries(self) -> int:
        return self._max_entries

    async def search(
        self,
        query_embedding: list[float],
        namespace: str,
        n_results: int,
    ) -> list[tuple[CacheEntry, float]]:
        query_vec = _normalize(np.asarray(query_embedding, dtype=np.float64))

        expired_ids: list[str] = []

        # Collect candidates under the lock (fast — set lookups only)
        with self._lock:
            if not self._entries:
                return []

            bucket_keys = self._lsh.bucket_keys(query_vec)
            candidate_ids: set[str] = set()
            for bk in bucket_keys:
                candidate_ids.update(self._buckets.get(bk, set()))

            candidates: list[tuple[CacheEntry, NDArray[np.float64]]] = []
            for entry_id in candidate_ids:
                entry = self._entries.get(entry_id)
                if entry is None or entry.namespace != namespace:
                    continue
                if self._ttl_seconds is not None and entry.is_expired(self._ttl_seconds):
                    expired_ids.append(entry_id)
                    continue
                candidates.append((entry, self._embeddings[entry_id]))

        # Clean up expired entries outside the candidate-collection lock
        if expired_ids:
            with self._lock:
                for eid in expired_ids:
                    self._remove_entry_unlocked(eid)

        # Compute cosine similarity outside the lock (pre-normalized → dot product)
        scored: list[tuple[CacheEntry, float]] = []
        for entry, emb in candidates:
            sim = float(np.dot(query_vec, emb))
            scored.append((entry, sim))

        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:n_results]

    async def store(self, entry: CacheEntry) -> None:
        raw = np.asarray(entry.query_embedding, dtype=np.float64)
        normalized = _normalize(raw)

        # Store a lightweight copy: the numpy array in self._embeddings is the
        # source of truth, so we drop the Python list[float] (~32 KB per entry
        # for dim=1024) to avoid duplication.
        stored = entry.model_copy(update={"query_embedding": []})
        evicted: list[CacheEntry] = []

        with self._lock:
            # Upsert: remove existing entry with same ID
            if entry.id in self._entries:
                self._remove_entry_unlocked(entry.id)

            # Evict until there's room
            while len(self._entries) + 1 > self._max_entries:
                victim_id = self._pick_eviction_candidate_unlocked()
                if victim_id is None:
                    break
                victim = self._entries.get(victim_id)
                self._remove_entry_unlocked(victim_id)
                if victim is not None:
                    evicted.append(victim)

            self._entries[entry.id] = stored
            self._embeddings[entry.id] = normalized
            self._ns_counts[entry.namespace] = self._ns_counts.get(entry.namespace, 0) + 1
            for bk in self._lsh.bucket_keys(normalized):
                self._buckets.setdefault(bk, set()).add(entry.id)

        # Notify outside the lock so callbacks can safely interact with the cache
        if self.on_evict is not None:
            for victim in evicted:
                self.on_evict(victim)

    async def delete(self, entry_id: str) -> None:
        with self._lock:
            self._remove_entry_unlocked(entry_id)

    async def get_all(self, namespace: str | None = None) -> list[CacheEntry]:
        with self._lock:
            if namespace is None:
                return list(self._entries.values())
            return [e for e in self._entries.values() if e.namespace == namespace]

    async def count(self, namespace: str | None = None) -> int:
        with self._lock:
            if namespace is None:
                return len(self._entries)
            return self._ns_counts.get(namespace, 0)

    async def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._embeddings.clear()
            self._buckets.clear()
            self._ns_counts.clear()

    async def update_hit(self, entry: CacheEntry) -> None:
        with self._lock:
            if entry.id in self._entries:
                self._entries.move_to_end(entry.id)

    def _pick_eviction_candidate_unlocked(self) -> str | None:
        """Select the entry ID to evict based on the eviction policy.

        Caller must hold the lock.
        """
        if not self._entries:
            return None
        if self._eviction_policy == EvictionPolicy.LRU:
            # OrderedDict is ordered by access time (move_to_end on hit),
            # so the first entry is the least recently used.
            return next(iter(self._entries))
        elif self._eviction_policy == EvictionPolicy.LFU:
            return min(self._entries, key=lambda eid: self._entries[eid].hits)
        else:  # FIFO
            return min(self._entries, key=lambda eid: self._entries[eid].created_at)

    def _remove_entry_unlocked(self, entry_id: str) -> None:
        """Remove an entry and its index references. Caller must hold lock."""
        entry = self._entries.pop(entry_id, None)
        if entry is None:
            return
        # Clean up embedding cache
        emb = self._embeddings.pop(entry_id, None)
        # Decrement namespace counter
        ns = entry.namespace
        ns_count = self._ns_counts.get(ns, 0) - 1
        if ns_count <= 0:
            self._ns_counts.pop(ns, None)
        else:
            self._ns_counts[ns] = ns_count
        # Clean up bucket references
        if emb is not None:
            for bk in self._lsh.bucket_keys(emb):
                bucket = self._buckets.get(bk)
                if bucket is not None:
                    bucket.discard(entry_id)
                    if not bucket:
                        del self._buckets[bk]
