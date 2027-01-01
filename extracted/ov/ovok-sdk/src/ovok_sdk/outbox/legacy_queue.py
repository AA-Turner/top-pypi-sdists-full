"""Moves the readings of the old single-key offline queue into the outbox."""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from typing import Any

from ovok_sdk.outbox.drafts import measurement_item_id, recorded_at_of
from ovok_sdk.outbox.models import OutboxFailure, OutboxItem, OutboxItemSummary, OutboxState
from ovok_sdk.outbox.store import MemoryOutboxStore, OutboxStore
from ovok_sdk.resources.measurement_services import parse_date
from ovok_sdk.storage import OvokStorage


class LegacyQueueImport:
    """The single-key queue of older SDK versions in `storage`.

    Its readings move into the outbox at start, those out of retries as rejected. A memory store
    loses them at a restart, so behind one the key keeps each reading until its item leaves the
    store; behind any other store the key goes once they moved. An unreadable queue is left where
    it is.

    Args:
        storage: Where the old queue is kept.
        key: The old queue's storage key.
    """

    def __init__(self, storage: OvokStorage, key: str) -> None:
        self._storage = storage
        self._key = key
        self._waiting_readings: list[dict[str, Any]] = []
        self._writes = threading.Lock()

    def move_into(self, store: OutboxStore, now: int) -> None:
        """Copy the queue's readings into `store`, then delete the key unless `store` keeps them only in memory.

        Args:
            store: The outbox store, without `track_removals`.
            now: The current time, in epoch milliseconds.
        """
        queue = _parse_queue(self._storage.get_item(self._key))
        if queue is None:
            return
        for legacy in queue:
            store.put(_item_of(legacy, now))
        if isinstance(store, MemoryOutboxStore):
            self._waiting_readings = queue
        else:
            self._storage.remove_item(self._key)

    def track_removals(self, store: OutboxStore) -> OutboxStore:
        """Return `store`, whose removals also drop the removed item's readings from the key.

        Args:
            store: The outbox store.

        Returns:
            The store to use in its place.
        """
        return _RemovalTrackingStore(store, self._forget)

    def _forget(self, item_id: str) -> None:
        with self._writes:
            still_waiting = [legacy for legacy in self._waiting_readings if _item_id_of(legacy) != item_id]
            if len(still_waiting) == len(self._waiting_readings):
                return
            self._waiting_readings = still_waiting
            self._save()

    def _save(self) -> None:
        if self._waiting_readings:
            self._storage.set_item(self._key, json.dumps(self._waiting_readings))
        else:
            self._storage.remove_item(self._key)


class _RemovalTrackingStore:
    """An outbox store that reports each removal once it is done."""

    def __init__(self, store: OutboxStore, removed: Callable[[str], None]) -> None:
        self._store = store
        self._removed = removed

    def put(self, item: OutboxItem) -> None:
        self._store.put(item)

    def get(self, item_id: str) -> OutboxItem | None:
        return self._store.get(item_id)

    def remove(self, item_id: str) -> None:
        self._store.remove(item_id)
        self._removed(item_id)

    def due(self, owner_key: str, now: int, limit: int) -> list[OutboxItem]:
        return self._store.due(owner_key, now, limit)

    def summaries(self, owner_key: str) -> list[OutboxItemSummary]:
        return self._store.summaries(owner_key)

    def count(self, owner_key: str, state: OutboxState) -> int:
        return self._store.count(owner_key, state)


def _parse_queue(serialized: str | None) -> list[dict[str, Any]] | None:
    try:
        queue = json.loads(serialized or "null")
    except ValueError:
        return None
    if not isinstance(queue, list):
        return None
    return [item for item in queue if _is_legacy_measurement(item)]


def _is_legacy_measurement(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("ownerKey"), str)
        and isinstance(value.get("entries"), list)
    )


def _item_id_of(legacy: dict[str, Any]) -> str:
    return measurement_item_id(legacy["ownerKey"], legacy["entries"])


def _item_of(legacy: dict[str, Any], now: int) -> OutboxItem:
    queued_at = parse_date(legacy.get("queuedAt"))
    created_at = now if queued_at is None else int(queued_at.timestamp() * 1000)
    entries = legacy["entries"]
    first = entries[0].get("resource") if entries else None
    failure = legacy.get("lastFailure")
    return OutboxItem(
        id=_item_id_of(legacy),
        owner_key=legacy["ownerKey"],
        kind="measurement",
        entries=entries,
        state="rejected" if legacy.get("exhausted") else "pending",
        attempts=0,
        next_attempt_at=0,
        created_at=created_at,
        recorded_at=recorded_at_of(first if isinstance(first, dict) else None, created_at),
        last_failure=_failure_of(failure) if isinstance(failure, dict) else None,
    )


def _failure_of(failure: dict[str, Any]) -> OutboxFailure:
    return OutboxFailure(
        name=str(failure.get("name") or "Error"),
        code=failure.get("code"),
        status=failure.get("status"),
    )
