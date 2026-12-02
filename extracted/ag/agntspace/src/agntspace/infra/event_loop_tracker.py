"""Event-loop block detector — Tier-1 perf telemetry (2026-05-06).

Background asyncio task that polls the loop every ``poll_interval_seconds``
(default 50ms). Whenever the actual wall-clock gap between two polls
exceeds ``threshold_seconds`` (default 200ms), the loop was held by some
sync work or a non-yielding ``await``. The tracker records the event with
a stack snapshot of every running task at wake-up time so the offending
coroutine names itself in the dashboard.

Why this is the right primitive for THIS app:

* The canonical bug class observed three times in 48 hours is "API blocks
  for 30-90 seconds because some background task did sync IO on the
  event loop." Tier 2/3 (per-route, phase timing) wouldn't catch it
  because the block isn't on a specific route — it's on the loop itself.
* The detector adds <1% CPU overhead (one short timer + one sleep per
  50ms tick — both microsecond-level work).
* Local-only by design. Ring buffer in memory + optional SQLite flush.
  Never phones home. Mirrors the cost_tracker / error_logger / decisions
  shape — the patterns AgntSpace already uses for local telemetry.
* Closes the regression-test gap: ``tests/perf/`` can assert that
  ``loop_tracker.summary()["blocks_over_500ms_last_minute"] == 0`` after
  exercising the full stack. A future PR that re-introduces a sync IO
  block on the loop fails the test by construction.

Lifecycle:
    tracker = EventLoopTracker()
    await tracker.start()      # spawns background task
    ...
    await tracker.stop()       # cancels; safe to call multiple times

Read surfaces (sync, never raise, safe from request handlers):
    tracker.recent_blocks(limit=50) -> list[BlockEvent dicts]
    tracker.summary() -> dict with rollup stats

Module is total — every method has a try/except guard so a broken
tracker can never break the server. Telemetry must be invisible
when working and informative when not.
"""

from __future__ import annotations

import asyncio
import logging
import time
import traceback
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC
from typing import Any

log = logging.getLogger(__name__)


# Defaults tuned for AgntSpace's observed bug class. The loop is "blocked"
# at any duration > 200ms because that's the threshold below which a
# request feels instant. Above 500ms the user perceives lag. Above 5s
# they think the app crashed. We log everything > 200ms; the dashboard
# foregrounds anything > 500ms.
#
# arch:deterministic — block-detection thresholds. Tuning these in YAML
# would just hide a hot path; the values are infrastructure invariants.
_DEFAULT_THRESHOLD_SECONDS: float = 0.20  # arch:deterministic — block-detection floor; structural infrastructure
_DEFAULT_POLL_INTERVAL_SECONDS: float = 0.05  # arch:deterministic — watchdog poll cadence
_DEFAULT_BUFFER_SIZE: int = 200  # arch:deterministic — ring buffer cap; bounded memory primitive
# Stack snapshot is best-effort. By the time the detector wakes up, the
# offending coroutine may have moved past its blocking call. We capture
# the top N frames of every RUNNING task at wake time — the offender
# usually still has its stack visible.
_STACK_FRAMES_PER_TASK: int = 6  # arch:deterministic — frame depth per task in snapshot
_MAX_TASKS_IN_SNAPSHOT: int = 12  # arch:deterministic — task cap in snapshot
# Thread-stack capture — added after Tier-1 telemetry showed every
# captured task at an `await` point during multi-second blocks. The
# real blocker is sync work running in a thread (asyncio.to_thread
# executor, MCP subprocess listener, uvicorn worker, etc.) that holds
# the GIL. Capturing thread stacks names that work directly.
_STACK_FRAMES_PER_THREAD: int = 8  # arch:deterministic — frame depth per thread in snapshot (deeper than tasks; sync stacks are typically nested)
_MAX_THREADS_IN_SNAPSHOT: int = 16  # arch:deterministic — thread cap in snapshot (executor pools + uvicorn + tracker + MCP subprocesses)


_WAITING_CPU_SHARE = 0.2  # arch:deterministic — below this share of a block the process was not computing


def block_kind(duration_ms: float, cpu_ms: float) -> str:
    """``"waiting"`` when the process barely used CPU during a block, else ``"computing"``.

    Waiting means the cause is outside the Python code that was running:
    memory paged out, a low I/O priority, a blocking system call. Computing
    means some thread held the interpreter doing work.
    """
    if duration_ms <= 0:
        return "computing"
    return "waiting" if cpu_ms < duration_ms * _WAITING_CPU_SHARE else "computing"


@dataclass
class BlockEvent:
    """One recorded event-loop block."""

    timestamp_iso: str
    duration_ms: float
    expected_ms: float
    overshoot_ms: float
    task_count: int  # asyncio tasks running at wake-up time
    task_stacks: list[dict[str, Any]] = field(default_factory=list)
    # Thread stacks captured alongside task stacks. Useful for blocks > ~1s
    # where a worker thread is holding the GIL with CPU work — the asyncio
    # task that scheduled the to_thread call shows as `await` in
    # task_stacks, but the THREAD doing the actual work shows its current
    # execution point here.
    thread_count: int = 0
    thread_stacks: list[dict[str, Any]] = field(default_factory=list)
    # Process CPU (all threads) consumed while the loop was held. Close to
    # the block's length: some thread was computing. Close to zero: the
    # process was WAITING (paged out, low I/O priority, a blocking call).
    # On 2026-11-13 this number was 7 s for 219 s of stalls, and it was the
    # one reading that pointed at the cause: Task Scheduler had started the
    # platform at background priority and Windows had paged it out.
    cpu_ms: float = 0.0


class EventLoopTracker:
    """Watchdog that records gaps between expected and actual loop ticks.

    The tracker IS the source of truth for "is the event loop healthy
    right now?" Every read surface (``recent_blocks``, ``summary``,
    ``health``) is sync + never raises. Mutations (``start``, ``stop``)
    are idempotent so callers don't need to track state.
    """

    def __init__(
        self,
        *,
        threshold_seconds: float = _DEFAULT_THRESHOLD_SECONDS,
        poll_interval_seconds: float = _DEFAULT_POLL_INTERVAL_SECONDS,
        buffer_size: int = _DEFAULT_BUFFER_SIZE,
    ) -> None:
        self._threshold = max(0.05, float(threshold_seconds))
        self._poll = max(0.01, float(poll_interval_seconds))
        self._buffer: deque[BlockEvent] = deque(maxlen=int(buffer_size))
        self._task: asyncio.Task[None] | None = None
        self._started_monotonic: float | None = None
        # Lifetime counters — never wraps; cheap.
        self._total_blocks = 0
        self._total_block_seconds = 0.0
        self._max_block_seconds = 0.0
        self._max_block_iso = ""

    # ── Lifecycle ────────────────────────────────────────────────────────

    async def start(self) -> None:
        """Spawn the background watchdog task. Idempotent."""
        if self._task is not None and not self._task.done():
            return
        self._started_monotonic = time.monotonic()
        loop = asyncio.get_running_loop()
        self._task = loop.create_task(self._watchdog_loop(), name="event_loop_tracker")
        log.debug(
            "EventLoopTracker started — threshold=%.0fms, poll=%.0fms",
            self._threshold * 1000,
            self._poll * 1000,
        )

    async def stop(self) -> None:
        """Cancel the watchdog task. Idempotent + safe on shutdown."""
        if self._task is None:
            return
        if not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
        self._task = None

    # ── Read surfaces ────────────────────────────────────────────────────

    def recent_blocks(self, limit: int = 50) -> list[dict[str, Any]]:
        """Newest-first list of recent block events as plain dicts.

        Pure read, no IO, never raises. Safe to call from request handlers.
        ``limit`` is clamped to the ring-buffer size.
        """
        try:
            n = max(1, min(int(limit), self._buffer.maxlen or 200))
            # Newest first — buffer appends so reverse the slice.
            items = list(self._buffer)[-n:]
            items.reverse()
            return [
                {
                    "timestamp": e.timestamp_iso,
                    "duration_ms": round(e.duration_ms, 2),
                    "cpu_ms": round(e.cpu_ms, 2),
                    "kind": block_kind(e.duration_ms, e.cpu_ms),
                    "expected_ms": round(e.expected_ms, 2),
                    "overshoot_ms": round(e.overshoot_ms, 2),
                    "task_count": e.task_count,
                    "task_stacks": e.task_stacks,
                    "thread_count": e.thread_count,
                    "thread_stacks": e.thread_stacks,
                }
                for e in items
            ]
        except Exception:  # noqa: BLE001 — never fail a read
            log.debug("EventLoopTracker.recent_blocks() failed", exc_info=True)
            return []

    def summary(self) -> dict[str, Any]:
        """Rollup stats. Pure read, no IO, never raises.

        Shape::

            {
              "running": bool,
              "threshold_ms": float,
              "poll_interval_ms": float,
              "uptime_seconds": float | None,
              "total_blocks": int,
              "total_block_seconds": float,
              "max_block_ms": float,
              "max_block_at": str (ISO),
              "blocks_last_minute": int,
              "blocks_over_500ms_last_minute": int,
              "blocks_over_5s_last_minute": int,
            }
        """
        try:
            running = self._task is not None and not self._task.done()
            uptime = (
                time.monotonic() - self._started_monotonic
                if self._started_monotonic is not None
                else None
            )
            blocks_last_minute = 0
            blocks_over_500 = 0
            blocks_over_5s = 0
            for e in self._buffer:
                # We compare via parsed timestamps if needed, but a simpler
                # filter: events_in_buffer carry their wall-clock ISO; we
                # don't keep monotonic alongside, so use the in-memory order
                # + timestamp parse. Skip if older than 60s.
                # (The buffer caps at ~200 events anyway, so a full scan
                # is microseconds.)
                try:
                    from datetime import datetime
                    ts = datetime.fromisoformat(e.timestamp_iso.replace("Z", "+00:00"))
                    age_s = (datetime.now(UTC) - ts).total_seconds()
                except Exception:
                    age_s = 0.0
                if age_s > 60:
                    continue
                blocks_last_minute += 1
                if e.duration_ms >= 500:
                    blocks_over_500 += 1
                if e.duration_ms >= 5000:
                    blocks_over_5s += 1
            return {
                "running": running,
                "threshold_ms": round(self._threshold * 1000, 1),
                "poll_interval_ms": round(self._poll * 1000, 1),
                "uptime_seconds": round(uptime, 1) if uptime is not None else None,
                "total_blocks": self._total_blocks,
                "total_block_seconds": round(self._total_block_seconds, 2),
                "max_block_ms": round(self._max_block_seconds * 1000, 1),
                "max_block_at": self._max_block_iso,
                "blocks_last_minute": blocks_last_minute,
                "blocks_over_500ms_last_minute": blocks_over_500,
                "blocks_over_5s_last_minute": blocks_over_5s,
            }
        except Exception:  # noqa: BLE001 — never fail a read
            log.debug("EventLoopTracker.summary() failed", exc_info=True)
            return {"running": False, "error": "summary_failed"}

    def health(self) -> dict[str, Any]:
        """Traffic-light view: green / amber / red based on recent blocks.

        Returns ``{"state": "green"|"amber"|"red", "reason": str}``.
        Maps the summary's ``blocks_over_500ms_last_minute`` +
        ``blocks_over_5s_last_minute`` into a single signal the dashboard
        can render with no parsing logic of its own.
        """
        s = self.summary()
        try:
            if s.get("blocks_over_5s_last_minute", 0) > 0:
                return {"state": "red", "reason": f"{s['blocks_over_5s_last_minute']} block(s) > 5s in the last minute"}
            if s.get("blocks_over_500ms_last_minute", 0) > 2:
                return {"state": "amber", "reason": f"{s['blocks_over_500ms_last_minute']} block(s) > 500ms in the last minute"}
            if s.get("total_blocks", 0) == 0:
                return {"state": "green", "reason": "no blocks recorded"}
            return {"state": "green", "reason": "loop is responsive"}
        except Exception:
            return {"state": "green", "reason": "health probe degraded"}

    # ── Internal ─────────────────────────────────────────────────────────

    async def _watchdog_loop(self) -> None:
        """The actual block detector. Runs forever until cancelled.

        Schedules ``asyncio.sleep(poll)`` on every tick. If the wall-clock
        gap is significantly longer than ``poll`` + ``threshold``, the
        loop was held by something else.

        Best-effort stack capture: at wake-up time we walk ``all_tasks()``
        and grab the top frame of each. The blocking task usually still
        has its current stack visible — it just yielded back to the loop
        a microsecond ago.
        """
        try:
            while True:
                t0 = time.monotonic()
                cpu0 = time.process_time()
                try:
                    await asyncio.sleep(self._poll)
                except asyncio.CancelledError:
                    raise
                elapsed = time.monotonic() - t0
                # Total elapsed = poll + extra-time-loop-wasn't-yielding
                # We only count the EXTRA time as a "block" (anything
                # below ``threshold`` is normal scheduling jitter).
                overshoot = elapsed - self._poll
                if overshoot >= self._threshold:
                    self._record_block(elapsed=elapsed, overshoot=overshoot, cpu=time.process_time() - cpu0)
        except asyncio.CancelledError:
            log.debug("EventLoopTracker watchdog cancelled")
            raise
        except Exception:  # noqa: BLE001 — never break a server
            log.exception("EventLoopTracker watchdog crashed; tracker is now blind")

    def _record_block(self, *, elapsed: float, overshoot: float, cpu: float = 0.0) -> None:
        """Append one block event to the ring buffer + bump counters."""
        try:
            from datetime import datetime
            iso = datetime.now(UTC).isoformat()
            duration_ms = elapsed * 1000
            stacks = self._snapshot_running_tasks()
            thread_stacks = self._snapshot_running_threads()
            ev = BlockEvent(
                timestamp_iso=iso,
                duration_ms=duration_ms,
                expected_ms=self._poll * 1000,
                overshoot_ms=overshoot * 1000,
                task_count=len(stacks),
                task_stacks=stacks,
                thread_count=len(thread_stacks),
                thread_stacks=thread_stacks,
                cpu_ms=max(0.0, cpu) * 1000,
            )
            self._buffer.append(ev)
            self._total_blocks += 1
            self._total_block_seconds += elapsed
            if elapsed > self._max_block_seconds:
                self._max_block_seconds = elapsed
                self._max_block_iso = iso
            # Logging: medium-loud at >500ms, loud at >5s. Below 500ms we
            # don't spam the log — they show in the buffer + dashboard.
            # No task is named here. The snapshot is taken after the block
            # has ended, so its first entry is whichever task happens to be
            # listed first, not the one that held the loop. Naming it sent
            # two investigations after an idle maintenance task.
            if elapsed >= 5.0:
                log.warning(
                    "EventLoopTracker: loop blocked for %.0fms; the process used %.0fms of CPU in that time (%s)",
                    duration_ms,
                    ev.cpu_ms,
                    block_kind(duration_ms, ev.cpu_ms),
                )
            elif elapsed >= 0.5:
                log.info(
                    "EventLoopTracker: loop blocked for %.0fms; process CPU %.0fms",
                    duration_ms,
                    ev.cpu_ms,
                )
        except Exception:  # noqa: BLE001 — never fail a record
            log.debug("EventLoopTracker._record_block failed", exc_info=True)

    def _snapshot_running_tasks(self) -> list[dict[str, Any]]:
        """Best-effort: grab top frames of every running task at wake-up.

        Returns a list of ``{name, top_frames}`` dicts where ``top_frames``
        is a list of ``"file:line in func"`` strings. Capped at
        ``_MAX_TASKS_IN_SNAPSHOT`` tasks × ``_STACK_FRAMES_PER_TASK``
        frames so the buffer doesn't explode.
        """
        out: list[dict[str, Any]] = []
        try:
            tasks = list(asyncio.all_tasks())
        except Exception:
            return out
        # Filter ourselves out — the watchdog's stack is "asyncio.sleep" + uninteresting.
        self_task = self._task
        for t in tasks:
            if t is self_task:
                continue
            if len(out) >= _MAX_TASKS_IN_SNAPSHOT:
                break
            try:
                stack = t.get_stack(limit=_STACK_FRAMES_PER_TASK)
                # Format frames newest-last (innermost call). For each, give
                # ``file:line in func``. Trim repo path so output is readable.
                frames: list[str] = []
                for frame in stack:
                    co = frame.f_code
                    fname = co.co_filename.replace("\\", "/")
                    # Strip repo prefix when present
                    for needle in ("/server/src/agntspace/", "/agntspace/"):
                        idx = fname.find(needle)
                        if idx >= 0:
                            fname = "agntspace/" + fname[idx + len(needle):]
                            break
                    # Drop site-packages prefix for stdlib + deps
                    sp_idx = fname.find("site-packages/")
                    if sp_idx >= 0:
                        fname = fname[sp_idx + len("site-packages/"):]
                    frames.append(f"{fname}:{frame.f_lineno} in {co.co_name}")
                out.append({"name": t.get_name() or "<unnamed>", "top_frames": frames})
            except Exception:
                continue
        return out

    def _snapshot_running_threads(self) -> list[dict[str, Any]]:
        """Best-effort capture of non-loop thread stacks at wake-up time.

        Why this exists: when the event loop is blocked, every asyncio
        task in ``_snapshot_running_tasks`` shows as ``await`` (correctly,
        because they're suspended waiting for the loop). The actual
        blocker is usually a sync function running in a thread —
        ``asyncio.to_thread`` executor pool, MCP subprocess listener,
        uvicorn worker, etc. — that's holding the GIL with CPU work.
        ``sys._current_frames()`` gives us the current execution point
        for every thread, including those running in the executor pool.

        Caveats:
        - The loop's own thread is excluded (it's running THIS code now).
        - For SHORT blocks (200-500ms), the GIL has rotated multiple
          times during the block; thread snapshot shows the LAST point
          each thread reached, not necessarily the cause.
        - For LONG blocks (>1s), the offending thread is doing extended
          CPU work and its leaf frame is meaningful. This is the case
          we care about most in practice.

        Returns a list of ``{name, top_frames, is_daemon}`` dicts.
        Capped at ``_MAX_THREADS_IN_SNAPSHOT`` × ``_STACK_FRAMES_PER_THREAD``.
        """
        out: list[dict[str, Any]] = []
        try:
            import sys
            import threading
        except Exception:  # noqa: BLE001 — never fail a read
            return out

        try:
            # Map thread id → Thread object so we can attach friendly names.
            threads_by_id = {
                t.ident: t for t in threading.enumerate() if t.ident is not None
            }
            # The loop runs THIS code; its thread is not interesting.
            loop_thread_id = threading.get_ident()
            # Snapshot of leaf frames — one per thread.
            all_frames = sys._current_frames()  # type: ignore[attr-defined]
        except Exception:
            return out

        for tid, leaf_frame in all_frames.items():
            if len(out) >= _MAX_THREADS_IN_SNAPSHOT:
                break
            if tid == loop_thread_id:
                continue  # capturing ourselves is meaningless
            if leaf_frame is None:
                continue
            try:
                t = threads_by_id.get(tid)
                name = (t.name if t is not None else f"thread-{tid}") or "<unnamed>"
                is_daemon = bool(t.daemon) if t is not None else False

                # Walk f_back from leaf to root, capping at depth.
                # Convention: list elements ordered outer-first, leaf-last
                # (matching the asyncio task snapshot above).
                walked: list[Any] = []
                current = leaf_frame
                depth = 0
                while current is not None and depth < _STACK_FRAMES_PER_THREAD:
                    walked.append(current)
                    current = current.f_back
                    depth += 1
                walked.reverse()  # outer-first

                frames: list[str] = []
                for frame in walked:
                    co = frame.f_code
                    fname = co.co_filename.replace("\\", "/")
                    for needle in ("/server/src/agntspace/", "/agntspace/"):
                        idx = fname.find(needle)
                        if idx >= 0:
                            fname = "agntspace/" + fname[idx + len(needle):]
                            break
                    sp_idx = fname.find("site-packages/")
                    if sp_idx >= 0:
                        fname = fname[sp_idx + len("site-packages/"):]
                    frames.append(f"{fname}:{frame.f_lineno} in {co.co_name}")

                out.append({
                    "name": name,
                    "top_frames": frames,
                    "is_daemon": is_daemon,
                })
            except Exception:
                continue
        return out


_GLOBAL_TRACKER: EventLoopTracker | None = None


def get_tracker() -> EventLoopTracker:
    """Return the process-singleton tracker, creating it if needed.

    Lazy construction so importing the module doesn't spawn anything;
    only ``start()`` does. Useful for tests that build their own.
    """
    global _GLOBAL_TRACKER
    if _GLOBAL_TRACKER is None:
        _GLOBAL_TRACKER = EventLoopTracker()
    return _GLOBAL_TRACKER


def reset_tracker_for_tests() -> None:
    """Drop the global tracker so a fresh one constructs on next get_tracker().

    Used by the perf regression tests so they don't see lifetime counters
    from a previous test in the same process.
    """
    global _GLOBAL_TRACKER
    _GLOBAL_TRACKER = None


def format_traceback_top(exc: BaseException, *, limit: int = 5) -> list[str]:
    """Helper for callers that want to capture an exception alongside a
    block event (e.g. recording WHICH coroutine raised after holding
    the loop). Used by tests + callers that integrate the tracker into
    their own decision logging."""
    try:
        return traceback.format_tb(exc.__traceback__, limit=limit)
    except Exception:
        return []
