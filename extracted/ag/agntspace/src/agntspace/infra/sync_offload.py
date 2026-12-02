"""Offload SYNC vault-writing service methods from async callers.

The warm tier of the sync-write-on-loop fix (2026-07-13): service classes
like JournalService / TaskService / CoachService / ProjectService and the
kb CRUD methods are synchronous — they are also called from sync contexts
(agent tool executors run them in worker threads), so they cannot simply
become ``async def``. When an *async route handler* calls one bare, the whole
method's disk I/O + mirror hooks run ON the event loop.

``run_sync_service`` moves the call to a worker thread — with one deliberate
extra: a **per-event-loop lock** that preserves the implicit mutual exclusion
those methods used to get for free. A sync method invoked on the
single-threaded loop runs start-to-finish with no interleaving, so two
concurrent requests' service calls were fully serialized; a bare
``asyncio.to_thread`` would introduce TRUE cross-request concurrency into
read-modify-write sequences (read file → modify → write) that were previously
atomic-by-scheduling. The lock reproduces today's ordering exactly — the only
change is that the loop stays free while the work runs.

``asyncio.to_thread`` copies contextvars, so the correlation scope, the
VaultWriter authorization guard, and the ScopeMutations counter behave
identically off-loop (same guarantee as ``VaultWriter.awrite``).

Usage (async route handlers only — sync callers keep calling directly):

    from agntspace.infra.sync_offload import run_sync_service
    result = await run_sync_service(journal.write_note, text, section=section)
"""

from __future__ import annotations

import asyncio
import weakref
from collections.abc import Callable
from typing import Any, TypeVar

T = TypeVar("T")

# One lock per event loop: asyncio.Lock binds to the loop it is first awaited
# on (RuntimeError across loops — every test creates its own loop), and the
# serialization we are preserving was per-loop anyway (one process, one loop).
_locks: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def _get_lock() -> asyncio.Lock:
    loop = asyncio.get_running_loop()
    lock = _locks.get(loop)
    if lock is None:
        lock = asyncio.Lock()
        _locks[loop] = lock
    return lock


async def run_sync_service(
    fn: Callable[..., T], /, *args: Any, **kwargs: Any,
) -> T:
    """Run a sync vault-writing service method off the event loop while
    preserving the pre-fix cross-request serialization (see module doc)."""
    async with _get_lock():
        return await asyncio.to_thread(fn, *args, **kwargs)
