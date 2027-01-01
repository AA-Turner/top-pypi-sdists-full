"""Where the outbox keeps its items."""

from __future__ import annotations

import threading
from typing import Protocol

from ovok_sdk.outbox.models import (
    OutboxItem,
    OutboxItemSummary,
    OutboxState,
    is_due_for,
    newest_first,
    summary_of,
)


class OutboxStore(Protocol):
    """Keeps outbox items so they survive a restart; pass one to `Ovok` as `outbox_store`.

    Every method must be atomic, so a crash leaves an item either stored or not, and safe to
    call from several threads. Run the `outbox_store_contract` checks against an adapter.
    """

    def put(self, item: OutboxItem) -> None:
        """Store an item, replacing the one with the same ID."""
        ...

    def get(self, item_id: str) -> OutboxItem | None:
        """Return an item, or None when there is none."""
        ...

    def remove(self, item_id: str) -> None:
        """Delete an item; deleting an unknown ID is not an error."""
        ...

    def due(self, owner_key: str, now: int, limit: int) -> list[OutboxItem]:
        """Return at most `limit` pending items of the owner due by `now`, newest `recorded_at` first."""
        ...

    def summaries(self, owner_key: str) -> list[OutboxItemSummary]:
        """Return every item of the owner, in any state, without its entries."""
        ...

    def count(self, owner_key: str, state: OutboxState) -> int:
        """Count the owner's items in a state."""
        ...


class MemoryOutboxStore:
    """An `OutboxStore` that keeps items in memory and loses them when the process ends; the default."""

    def __init__(self) -> None:
        self._items: dict[str, OutboxItem] = {}
        self._lock = threading.Lock()

    def put(self, item: OutboxItem) -> None:
        """Store an item, replacing the one with the same ID."""
        with self._lock:
            self._items[item.id] = item

    def get(self, item_id: str) -> OutboxItem | None:
        """Return an item, or None when there is none."""
        with self._lock:
            return self._items.get(item_id)

    def remove(self, item_id: str) -> None:
        """Delete an item; deleting an unknown ID is not an error."""
        with self._lock:
            self._items.pop(item_id, None)

    def due(self, owner_key: str, now: int, limit: int) -> list[OutboxItem]:
        """Return at most `limit` pending items of the owner due by `now`, newest `recorded_at` first."""
        with self._lock:
            due = [item for item in self._items.values() if is_due_for(item, owner_key, now)]
        return sorted(due, key=newest_first)[:limit]

    def summaries(self, owner_key: str) -> list[OutboxItemSummary]:
        """Return every item of the owner, in any state, without its entries."""
        with self._lock:
            owned = [item for item in self._items.values() if item.owner_key == owner_key]
        return [summary_of(item) for item in owned]

    def count(self, owner_key: str, state: OutboxState) -> int:
        """Count the owner's items in a state."""
        return sum(1 for summary in self.summaries(owner_key) if summary.state == state)
