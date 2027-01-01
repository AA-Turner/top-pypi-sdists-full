import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from mistralai.search.toolkit.search import SearchResult


class CacheEntry(BaseModel):
    """A single cached query result."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    query: str
    query_embedding: list[float]
    results: list[SearchResult]
    namespace: str
    top_k: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_accessed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    hits: int = 0

    def is_expired(self, ttl_seconds: int) -> bool:
        """Check if this entry has expired based on TTL."""
        elapsed = (datetime.now(timezone.utc) - self.created_at).total_seconds()
        return elapsed > ttl_seconds

    def record_hit(self) -> None:
        """Record a cache hit, updating access time and hit count."""
        self.hits += 1
        self.last_accessed_at = datetime.now(timezone.utc)
