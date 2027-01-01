"""Key-value storage the client keeps its session in."""

from __future__ import annotations

from typing import Protocol


class OvokStorage(Protocol):
    """String storage for the session; implement it to persist sign-ins across restarts."""

    def get_item(self, key: str) -> str | None:
        """Return the value stored under `key`, or None when there is none."""
        ...

    def set_item(self, key: str, value: str) -> None:
        """Store `value` under `key`, replacing any earlier value."""
        ...

    def remove_item(self, key: str) -> None:
        """Delete `key`; a missing key is not an error."""
        ...


class MemoryStorage:
    """In-process `OvokStorage`; the default, so sessions end with the process."""

    def __init__(self) -> None:
        self._items: dict[str, str] = {}

    def get_item(self, key: str) -> str | None:
        """Return the value stored under `key`, or None when there is none."""
        return self._items.get(key)

    def set_item(self, key: str, value: str) -> None:
        """Store `value` under `key`, replacing any earlier value."""
        self._items[key] = value

    def remove_item(self, key: str) -> None:
        """Delete `key`; a missing key is not an error."""
        self._items.pop(key, None)
