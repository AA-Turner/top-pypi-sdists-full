"""A drain's record of what a server answer said (ignored points, kept coordinates): one JSON object file in the
journal, which the drain, the training process and a `probe artifact add` all write, each in its own process."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

from ...foundation.durable.durable import SYNC_NONE, file_lock, write_text_atomic

#: How long a writer waits for another process's load and write (each takes milliseconds). Past it the record is
#: skipped: a missed warning in the training process, never a stalled write.
_LOCK_TIMEOUT_SECONDS = 1.0


def to_answer(response: object) -> object:
    """A parsed body from a response (`content` + `json()`), or the value itself when it is one already."""
    if isinstance(response, dict) or response is None:
        return response
    try:
        return response.json() if getattr(response, "content", None) else None
    except Exception:  # noqa: BLE001 -- a body that is not JSON says nothing
        return None


def load_records(file: Path) -> dict[str, dict]:
    """The record file's entries by key; empty when it is missing or unreadable."""
    try:
        recorded = json.loads(file.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(recorded, dict):
        return {}
    return {k: v for k, v in recorded.items() if isinstance(v, dict)}


def update_records(file: Path, change: Callable[[dict[str, dict]], None]) -> None:
    """Load ``file``, let ``change`` edit its entries in place, and write it back, under a file lock beside it, so
    two processes recording at once never lose each other's entry (review L2 of #7053's fix round 1). Raises
    `AppendLockBusy` when another holder keeps the lock past `_LOCK_TIMEOUT_SECONDS`."""
    with file_lock(file.with_name(f".{file.name}.lock"), timeout=_LOCK_TIMEOUT_SECONDS):
        recorded = load_records(file)
        change(recorded)
        write_text_atomic(file, json.dumps(recorded, separators=(",", ":")) + "\n", mode=0o600, sync=SYNC_NONE)
