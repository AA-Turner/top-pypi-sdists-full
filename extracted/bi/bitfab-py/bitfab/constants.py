"""Constants for the Bitfab SDK."""

from __future__ import annotations

import contextlib
import threading
from collections.abc import Iterator, Sequence
from contextvars import ContextVar
from importlib.metadata import PackageNotFoundError, version
from typing import Any

# Default service URL for Bitfab API
DEFAULT_SERVICE_URL = "https://bitfab.ai"

REPLAY_API_KEY_ENV = "BITFAB_REPLAY_BITFAB_API_KEY"

# Get SDK version from installed package metadata
try:
    __version__ = version("bitfab-py")
except PackageNotFoundError:
    __version__ = "unknown"

STREAM_RESULT_KEY = "stream_result"
INTEGRATION_FIXTURES_KEY = "integration_fixtures"

_replay_context: ContextVar[dict[str, Any] | None] = ContextVar(
    "bitfab_replay_context", default=None
)
_running_replay_items: list[tuple[tuple[Any, ...], Any, bool]] = []
_replays_started = [0]
_replay_items_lock = threading.Lock()


@contextlib.contextmanager
def replay_item_running(
    sandboxes: Sequence[Any] | None = None, client: Any = None, seed: bool = False
) -> Iterator[None]:
    item = (tuple(sandboxes or ()), client, seed)
    with _replay_items_lock:
        if not _running_replay_items:
            _replays_started[0] += 1
        _running_replay_items.append(item)
    try:
        yield
    finally:
        with _replay_items_lock:
            _running_replay_items[:] = [
                running for running in _running_replay_items if running is not item
            ]


def replay_item_is_running() -> bool:
    return any(not seed for _sandboxes, _client, seed in _running_replay_items)


def running_sandboxes() -> list[tuple[Any, bool]]:
    with _replay_items_lock:
        return [
            (sandbox, seed)
            for sandboxes, _client, seed in _running_replay_items
            for sandbox in sandboxes
        ]


def sandboxed_run_is_running() -> bool:
    return bool(_running_replay_items)


def running_replay_sandboxes() -> tuple[int, tuple[Any, ...], Any] | None:
    with _replay_items_lock:
        if not _running_replay_items:
            return None
        by_name: dict[Any, Any] = {}
        for sandboxes, _client, _seed in _running_replay_items:
            for sandbox in sandboxes:
                by_name.setdefault(getattr(sandbox, "name", id(sandbox)), sandbox)
        client = _running_replay_items[0][1]
        return _replays_started[0], tuple(by_name.values()), client


# Set by ``Bitfab.seed_trace`` for the duration of the one call it records:
# carries the trace id the call's root span adopts, and tells the span
# decorators to record even when capture is off.
_seed_context: ContextVar[dict[str, Any] | None] = ContextVar(
    "bitfab_seed_context", default=None
)

# Set by thread_propagation's dispatch wrapper for the duration of a carried
# callable: identifies the thread that called submit()/start(), so spans
# created on the worker can record where the work was handed off.
_submit_origin: ContextVar[dict[str, Any] | None] = ContextVar(
    "bitfab_submit_origin", default=None
)
