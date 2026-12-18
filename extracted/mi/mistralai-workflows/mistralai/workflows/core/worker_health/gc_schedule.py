"""Run the process's full garbage collections between workflow activations, never inside one.

A full collection walks every tracked object of the process while holding the GIL (Python 3.12 has no incremental
GC). With many workflow runs cached it can take a second or more, and Python starts it whenever its thresholds say
so, often in the middle of an activation, whose 2 s deadlock deadline (TMPRL1101) then counts the pause.

Python's automatic full collections are turned off (a huge third threshold); its young collections stay automatic. This
loop runs the full ones instead, when Python would have, once no activation is in flight (`slow_activations` counts one
from its handoff to the thread pool, when its 2 s deadline starts, not from when its thread starts) and none ended for
`QUIET_SECONDS`. Python runs a full collection when `GEN2_DUE_COUNT` young collections ran since the last one and the
long-lived objects grew by `GROWTH_RATIO`. Python doesn't expose that second count, so the heap's allocated blocks
(`sys.getallocatedblocks`) stand in for it. Two bounds: `MIN_INTERVAL_SECONDS` between two collections, and
`MAX_INTERVAL_SECONDS` after which a collection due by count runs even without growth. One override: at `PRESSURE_RATIO`
of the container's cgroup memory limit, a collection runs whatever those rules say, at most every
`PRESSURE_MIN_INTERVAL_SECONDS`, backing off when collections don't lower memory (`reason=pressure_backoff`): memory
held by Python's pools around a few live objects isn't garbage, and no collection gives it back.

The collection runs on the event loop, where temporalio hands activations off and starts their deadline, and holds the
GIL: no activation is handed off during it, and none was in flight when it started. The pause delays activations
instead of failing them.

Safety:
- A due collection that finds no quiet moment for `FORCE_AFTER_SECONDS` runs anyway, so memory stays bounded.
- If the loop ends for any reason, Python's own thresholds are back at once.
- If no worker hands its activations to an `ActivationExecutor` (`slow_activations`), nothing changes.
- On a Python whose collector is incremental (the first 3.14 releases), nothing changes.
- One schedule per process: a second worker that asks for it waits, and takes it over when the first one ends.
"""

from __future__ import annotations

import asyncio
import gc
import sys
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

from mistralai.workflows.core._logger import get_logger
from mistralai.workflows.core.worker_health.slow_activations import Activations

logger = get_logger(__name__)

GEN2_DUE_COUNT = 10
"""Python's own third threshold: a full collection is due after this many gen-1 collections."""
GROWTH_RATIO = 0.25
"""Python's own long-lived rule: a full collection waits until the long-lived objects grew by a quarter since the last
one. Here, the heap's allocated blocks since the last full collection."""
MIN_INTERVAL_SECONDS = 60.0
MAX_INTERVAL_SECONDS = 900.0
BLOCKS_EVERY_SECONDS = 1.0
"""Read the allocated blocks at most this often: one read walks every memory pool, ~1 ms on a 3 GB heap."""
QUIET_SECONDS = 0.25
"""No activation ended for this long either: a workflow often gets its next activation right after one ends."""
FORCE_AFTER_SECONDS = 300.0
"""A due collection that found no quiet moment for this long runs anyway: memory stays bounded. With
`MAX_INTERVAL_SECONDS`, a busy worker may go 20 min between two full collections, unless its memory is tight."""
PRESSURE_RATIO = 0.85
"""At this share of the container's memory limit (its cgroup's), a full collection runs whatever Python's rules say:
the growth rule counts blocks, not bytes, so garbage made of big objects can stay under it until the OOM killer
comes."""
PRESSURE_MIN_INTERVAL_SECONDS = 30.0
"""Under pressure, at least this long between two collections: live data alone above the ratio must not keep the
worker collecting."""
PRESSURE_FORCE_RATIO = 0.95
"""At or above this share of the container's memory limit, a pressure collection forces mid-activation after
`PRESSURE_FORCE_AFTER_SECONDS`; below it, a pressure collection waits up to `FORCE_AFTER_SECONDS` for a quiet moment
between activations."""
PRESSURE_FORCE_AFTER_SECONDS = 10.0
"""At or above `PRESSURE_FORCE_RATIO`, a pressure collection waits this long at most for a quiet moment: a pause inside
an activation is better than an OOM kill of every cached run."""
PRESSURE_RELIEF_RATIO = 0.05
"""A pressure collection that lowered the container's memory by less than this share relieved nothing."""
PRESSURE_BACKOFF_SECONDS = 300.0
"""After a pressure collection that relieved nothing, the next one waits at least this long; each further one doubles
it, up to `PRESSURE_MAX_INTERVAL_SECONDS`. The growth rule still collects the garbage the work makes meanwhile."""
PRESSURE_MAX_INTERVAL_SECONDS = 600.0
"""The longest spacing between pressure collections that relieve nothing. Back to `PRESSURE_MIN_INTERVAL_SECONDS` once
a collection relieves the container, or its memory falls under the line."""
MEMORY_EVERY_SECONDS = 1.0
"""Read the cgroup's memory files at most this often."""
_CGROUP = Path("/sys/fs/cgroup")
POLL_SECONDS = 0.1
_NO_AUTOMATIC_FULL_COLLECTION = 1_000_000_000
_scheduling = [False]
"""One schedule per process: it owns Python's thresholds, and a second would save the one the first turned off."""


def _incremental_collector(
    version: tuple[int, ...] | None = None, thresholds: tuple[int, int, int] | None = None
) -> bool:
    """The first Python 3.14 releases collect the old generation in increments and have no full-collection threshold
    to turn off (it reads 0); later 3.14 releases went back to the generations of Python 3.12."""
    version = version if version is not None else sys.version_info[:3]
    thresholds = thresholds if thresholds is not None else gc.get_threshold()
    return version >= (3, 14) and thresholds[2] == 0


async def keep_full_collections_out_of_activations(
    *,
    activations: Callable[[], Activations],
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    clock: Callable[[], float] = time.monotonic,
    counts: Callable[[], tuple[int, int, int]] = gc.get_count,
    collect: Callable[[], int] = gc.collect,
    blocks: Callable[[], int] = sys.getallocatedblocks,
    memory: Callable[[], tuple[int, int] | None] | None = None,
) -> None:
    """Run the process's full collections between activations, until cancelled. Python's own thresholds are back
    as soon as this ends, whatever ends it."""
    memory = memory if memory is not None else cgroup_memory
    if _incremental_collector():
        logger.info("Full garbage collections stay Python's: its collector is incremental")
        return
    if not activations().observed:
        logger.warning("Full garbage collections stay Python's: workflow activations are not observed")
        return
    if _scheduling[0]:
        logger.info("Full garbage collections are already scheduled in this process: this schedule waits to take over")
        while _scheduling[0]:
            await sleep(POLL_SECONDS)
    _scheduling[0] = True
    thresholds = gc.get_threshold()
    gc.set_threshold(thresholds[0], thresholds[1], _NO_AUTOMATIC_FULL_COLLECTION)
    try:
        await _run(
            activations=activations,
            sleep=sleep,
            clock=clock,
            counts=counts,
            collect=collect,
            blocks=blocks,
            memory=memory,
        )
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("Full garbage collections are Python's again: their schedule failed")
    finally:
        gc.set_threshold(*thresholds)
        _scheduling[0] = False


def cgroup_memory(root: Path = _CGROUP) -> tuple[int, int] | None:
    """The container's memory in use and its limit, as its cgroup (v2) counts them, or None without a limit or the
    files."""
    try:
        current = int((root / "memory.current").read_text())
        limit = (root / "memory.max").read_text().strip()
    except (OSError, ValueError):
        return None
    if not limit.isdigit():
        return None  # "max": no limit
    return current, int(limit)


@dataclass
class _Heap:
    """The heap's allocated blocks right after the last full collection, its latest reading, and the container's
    memory."""

    after_last: int | None = None
    """None until the schedule's first full collection: as with Python, the first one needs no growth."""
    now: int = 0
    read_at: float | None = None
    memory: tuple[int, int] | None = None
    """The container's memory in use and its limit at the last reading (`cgroup_memory`), or None."""
    memory_read_at: float | None = None
    pressure_interval: float = PRESSURE_MIN_INTERVAL_SECONDS
    """The spacing between pressure collections now: it doubles after each one that relieved nothing."""


async def _run(
    *,
    activations: Callable[[], Activations],
    sleep: Callable[[float], Awaitable[None]],
    clock: Callable[[], float],
    counts: Callable[[], tuple[int, int, int]],
    collect: Callable[[], int],
    blocks: Callable[[], int],
    memory: Callable[[], tuple[int, int] | None],
) -> None:
    # When this schedule's last full collection ran: none yet, so the first due one needs no interval.
    last: float | None = None
    due_since: float | None = None
    heap = _Heap()
    while True:
        await sleep(POLL_SECONDS)
        now = clock()
        reason = _due(now=now, last=last, counts=counts, heap=heap, blocks=blocks, memory=memory)
        if reason is None:
            due_since = None
            continue
        due_since = due_since if due_since is not None else now
        snapshot = activations()
        quiet = snapshot.running == 0 and snapshot.idle_seconds >= QUIET_SECONDS
        force_after = _force_after(reason, heap)
        if not quiet and now - due_since < force_after:
            continue
        before = blocks()  # Once per collection, for its log line.
        seen = heap.memory  # The reading the line logs: a pressure collection's `_relieve` replaces it.
        started = time.perf_counter()
        collected = collect()
        duration_ms = round((time.perf_counter() - started) * 1000)
        heap.after_last = heap.now = blocks()
        relief = _relieve(heap, memory=memory) if reason == "pressure" else {}
        heap.read_at = last = clock()
        due_since_ms = round((now - due_since) * 1000)
        due_since = None
        logger.info(
            "Full garbage collection",
            **relief,
            duration_ms=duration_ms,
            collected=collected,
            waited_ms=due_since_ms,
            forced=not quiet,
            activations_running=snapshot.running,
            reason="pressure_backoff" if relief.get("backed_off") else reason,
            blocks_before=before,
            blocks_after=heap.after_last,
            memory_bytes=seen[0] if seen else None,
            memory_limit_bytes=seen[1] if seen else None,
        )


def _force_after(reason: str, heap: _Heap) -> float:
    if reason == "pressure" and heap.memory is not None:
        current, limit = heap.memory
        if current >= PRESSURE_FORCE_RATIO * limit:
            return PRESSURE_FORCE_AFTER_SECONDS
    return FORCE_AFTER_SECONDS


def _due(
    *,
    now: float,
    last: float | None,
    counts: Callable[[], tuple[int, int, int]],
    heap: _Heap,
    blocks: Callable[[], int],
    memory: Callable[[], tuple[int, int] | None],
) -> str | None:
    """Why a full collection is due now (`pressure`, `first`, `grew` or `max_interval`), or None."""
    if _under_pressure(now=now, last=last, heap=heap, memory=memory):
        return "pressure"
    if counts()[2] < GEN2_DUE_COUNT:
        return None
    if last is None or heap.after_last is None:
        return "first"  # No reading: it needs no growth, and a busy worker may wait minutes for a quiet moment.
    since = now - last
    if since < MIN_INTERVAL_SECONDS:
        return None
    if heap.read_at is None or now - heap.read_at >= BLOCKS_EVERY_SECONDS:
        heap.now = blocks()
        heap.read_at = now
    if heap.now - heap.after_last >= GROWTH_RATIO * heap.after_last:
        return "grew"
    if since >= MAX_INTERVAL_SECONDS:
        return "max_interval"
    return None


def _under_pressure(
    *, now: float, last: float | None, heap: _Heap, memory: Callable[[], tuple[int, int] | None]
) -> bool:
    """The container uses `PRESSURE_RATIO` of its memory limit or more, and no collection ran in the last
    `heap.pressure_interval`. Without a limit or the cgroup files, never. Under the line, the spacing is reset."""
    if last is not None and now - last < heap.pressure_interval:
        return False
    if heap.memory_read_at is None or now - heap.memory_read_at >= MEMORY_EVERY_SECONDS:
        heap.memory = memory()
        heap.memory_read_at = now
    if heap.memory is None:
        return False
    current, limit = heap.memory
    if current < PRESSURE_RATIO * limit:
        heap.pressure_interval = PRESSURE_MIN_INTERVAL_SECONDS
        return False
    return True


def _relieve(heap: _Heap, *, memory: Callable[[], tuple[int, int] | None]) -> dict[str, object]:
    """After a pressure collection: measure what the container's memory fell to, and set the next pressure spacing.
    Fields for the collection's log line."""
    before = heap.memory[0] if heap.memory else None
    after = memory()
    if before is None or after is None:
        # A read that failed (`cgroup_memory` on a transient OSError) says nothing about the collection: the spacing
        # stays as it is, and the line stays `reason=pressure`.
        return {"backed_off": False, "memory_after_bytes": None, "next_pressure_interval_s": heap.pressure_interval}
    relieved = after[0] <= before * (1 - PRESSURE_RELIEF_RATIO)
    heap.pressure_interval = (
        PRESSURE_MIN_INTERVAL_SECONDS
        if relieved
        else min(max(PRESSURE_BACKOFF_SECONDS, heap.pressure_interval * 2), PRESSURE_MAX_INTERVAL_SECONDS)
    )
    heap.memory = after
    return {
        "backed_off": not relieved,
        "memory_after_bytes": after[0],
        "next_pressure_interval_s": heap.pressure_interval,
    }
