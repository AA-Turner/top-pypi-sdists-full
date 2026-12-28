"""Persistent Work Queue — guarantees every LLM-dependent job completes.

SQLite-backed queue that survives server restarts. When an LLM call fails
(model offline, API down, rate limit), the work is queued and retried with
exponential backoff until it succeeds. The system ALWAYS accomplishes the job.

Architecture principle: **No silent failures, no lost work.**
- Every LLM-dependent operation that fails is queued for retry.
- The queue processor checks LLM health before attempting work.
- When the LLM becomes available, all pending work is drained.
- Users are informed of queued work via heartbeat + API.

Job types map to service methods:
  ingest         → kb_service.ingest(slug)
  compile        → kb_service.compile_wiki(slug)
  reflect        → kb_service.reflect(slug)
  research       → kb_service.research(topic, query)
  lint           → kb_service.lint(slug)
  synthesize     → kb_service.synthesize(slug)
  consolidate    → kb_service.consolidate(slug)
  memory_daily   → memory_engine.generate_daily_memory()
  memory_compact → memory_engine.compact(layer)
  wiki_job       → kb_service full pipeline (ingest+compile+reflect+lint)
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

import aiosqlite

if TYPE_CHECKING:
    from agntspace.automation.heartbeat import Heartbeat

log = logging.getLogger(__name__)

# Retry delays: exponential backoff capped at 5 minutes, then repeat forever
_RETRY_DELAYS = [10, 30, 60, 120, 300]  # seconds

# Max attempts before marking as dead_letter (0 = infinite)
_MAX_ATTEMPTS = 0  # Never give up by default

# How often the queue processor checks for work (seconds)
_POLL_INTERVAL = 30

# When LLM is unhealthy and there are pending jobs, re-probe every N seconds
# instead of waiting for the 15-minute heartbeat cycle.
_REPROBE_INTERVAL = 60

# arch:deterministic — how often ``await_job`` re-reads the shared table while
# waiting. NOT strategy: it is an I/O latency-vs-load tradeoff with no
# user-visible policy content, so it does not belong in a skill YAML (Rule 12).
#
# This is the fallback path only — the in-process Event still resolves
# instantly — so it costs one indexed single-row SELECT per second per waiting
# caller, and waiting callers are bounded by concurrent long-running HTTP
# requests. Raising it delays cross-process completion detection by up to that
# many seconds; lowering it buys latency the Event already provides in the
# common case.
_AWAIT_JOB_POLL_SECONDS: float = 1.0

# Phase 2 (2026-04-30) — zombie detection threshold. A row in state='running'
# whose ``last_heartbeat_at`` is older than this many seconds is treated as
# a zombie (worker died without releasing the row). Workers ping every
# ``_HEARTBEAT_INTERVAL_SECONDS`` (default 30) so a stale heartbeat with
# this 180s threshold means the worker missed 6 consecutive pings — solid
# evidence the worker is dead, not just slow.
# arch:deterministic — engine substrate, tunable via ``WorkQueue`` constructor.
_DEFAULT_HEARTBEAT_INTERVAL_SECONDS: int = 30
_DEFAULT_ZOMBIE_STALE_THRESHOLD_SECONDS: int = 180  # arch:deterministic — 6× heartbeat interval, engine threshold

# Phase 7a (2026-04-30) — per-job hard wall-clock at the queue level.
# Defense in depth against hostage queues: even if a handler doesn't honor
# its OWN timeout (e.g. C extension blocking the GIL, awaitable that never
# yields, recursive deadlock on a contended lock), the queue itself
# force-cancels the task after this duration so the next pending job can
# run. Set generously (15 minutes) — a legit dispatch shouldn't hit it,
# but a wedged dispatch shouldn't hold the queue indefinitely.
#
# The dispatcher's own timeout (600s default in agent_dispatch.py) fires
# FIRST under healthy operation. This 900s wall clock fires only when the
# inner timeout was bypassed (a real bug or a non-cooperative await).
# arch:deterministic — engine substrate, tunable via ``WorkQueue`` constructor.
_DEFAULT_HANDLER_WALL_CLOCK_SECONDS: int = 900

# P2 Phase 1 sub-piece 2 (2026-05-05) — explicit lease semantics on top
# of the Phase 2 heartbeat-based zombie reclaim. The lease columns
# (``worker_id`` + ``lease_until``) align with the new ``ProcessRegistry``
# identity model: ``worker_id`` is the composite ``f"{pid}-{started_at}"``
# (PID-reuse safe), ``lease_until`` is the wall-clock time after which
# the lease expires and the row becomes available again.
#
# Default lease duration = 3× heartbeat interval (90s). Heartbeats
# extend the lease, so a healthy worker keeps the lease far in the
# future. A worker that misses 2 heartbeats has a stale heartbeat AND
# an expired lease — both signals point the same direction.
#
# Why both columns and not replace the legacy ones:
# - Backward compat: pre-migration rows have NULL ``worker_id`` /
#   ``lease_until``; ``reclaim_zombies`` falls back to legacy heartbeat
#   logic for those rows, so no row is left in limbo across the migration.
# - Identity safety: ``worker_pid`` (raw int) can't distinguish "PID
#   1234 from this morning's instance" from "PID 1234 belonging to a
#   recycled process." ``worker_id`` includes started_at, so identity
#   is unique across PID reuse.
# - Forward-compat for Phase 2 (extract worker process): ``worker_id``
#   maps 1:1 onto ``ProcessRegistry.process_id``; web/worker/scheduler
#   in the future split share the same identity space.
#
# arch:deterministic — engine substrate, tunable via ``WorkQueue`` constructor.
_DEFAULT_LEASE_DURATION_SECONDS: int = 90


class JobFailed(Exception):
    """A handler's way to say: this ran to its end, and the work did not succeed.

    Returning normally marks a job ``completed``, and raising anything else
    schedules an automatic retry. Neither fits a job whose failure is a result
    (a team that stopped, a run that produced nothing): repeating it by itself
    would spend the same money for the same answer, and "completed" hid it and
    made Retry refuse it. This parks the row as ``dead_letter`` after one
    attempt, with the reason on it, where a person can run it again.

    ``reason`` is a stable code the failure catalog explains; ``report`` is the
    handler's own record, kept as the row's result.
    """

    def __init__(self, reason: str, detail: str = "", *, report: dict | None = None) -> None:
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.report = {**(report or {}), "ok": False, "reason": reason, "detail": detail}


def _await_job_response(
    job_id: int,
    terminal: tuple[str, str | None, str | None],
) -> dict:
    """Shape the return value for :meth:`WorkQueue.await_job`.

    Pure function (no I/O, no class state) so unit tests can lock the
    response shape in isolation. ``result`` is JSON-decoded when
    non-empty; preserves None when the handler returned None on a
    successful job. ``error`` is preserved as a raw string (it's the
    last failure message, not structured data).
    """

    status, result_raw, error = terminal
    if result_raw:
        try:
            result = json.loads(result_raw)
        except Exception:  # noqa: BLE001 — defensive against corrupt rows
            # Pre-Phase-2 rows may have written non-JSON strings into
            # ``result``. Return the raw string rather than crashing
            # the caller; they can decide how to handle it.
            result = result_raw
    else:
        result = None
    return {
        "job_id": job_id,
        "status": status,
        "result": result,
        "error": error,
    }


@dataclass
class _Lane:
    """A loop of its own for some job types (see ``WorkQueue.add_lane``)."""

    name: str
    job_types: frozenset[str]
    poll_seconds: float
    event: asyncio.Event = field(default_factory=asyncio.Event)
    task: asyncio.Task | None = None  # type: ignore[type-arg]


class WorkQueue:
    """Persistent SQLite-backed work queue with guaranteed completion."""

    def __init__(
        self,
        db: aiosqlite.Connection,
        heartbeat: Heartbeat | None = None,
        *,
        heartbeat_interval_seconds: int | None = None,
        zombie_stale_threshold_seconds: int | None = None,
        handler_wall_clock_seconds: int | None = None,
        lease_duration_seconds: int | None = None,
        db_read: aiosqlite.Connection | None = None,
    ) -> None:
        self._db = db
        # P2.2 wave 2: read-replica connection for get_status / get_history.
        # /api/work-queue was the night-3 diagnostic's most visible victim
        # (>30s timeouts during heavy KB ingest). Reads now bypass the queue's
        # own per-job state-transition writes.
        self._db_read = db_read if db_read is not None else db
        self._heartbeat = heartbeat
        self._handlers: dict[str, Any] = {}  # job_type → async callable
        # Job types whose work does NOT require the LLM. By default a job
        # type IS LLM-dependent (the queue's original purpose), so it defers
        # in ``_process_batch`` when the LLM is unhealthy. Register with
        # ``needs_llm=False`` for pure-I/O jobs (e.g. the Outlook import lands
        # emails in the durable inbox buffer; the LLM-dependent KB ingest
        # defers separately downstream) so their output is captured even
        # during an LLM outage.
        self._llm_independent: set[str] = set()
        # Per-job-type wall-clock overrides (2026-08-12, media_transcribe).
        # The queue-wide default (900s) is a hostage-taking bound sized for
        # LLM pipeline jobs; a job type whose honest worst case is longer
        # (downloading + whisper-transcribing a 4h video) declares its own
        # ceiling at registration instead of weakening the bound for
        # every other type.
        self._handler_wall_clocks: dict[str, int] = {}
        self._task: asyncio.Task | None = None  # type: ignore[type-arg]
        self._running = False
        # B6 (2026-09-07): jobs executing right now — the worker's keep-awake source.
        self.in_flight = 0
        self._llm_healthy = True
        self._active_model: str = ""
        # H2 — per-provider health map ({provider_key: healthy}), published by
        # the heartbeat from ProviderRegistry.health(). A job whose payload
        # carries a "provider" tag drains when THAT provider recovers; jobs
        # without a tag use the global _llm_healthy flag (today's behavior).
        self._provider_health: dict[str, bool] = {}
        self._drain_event = asyncio.Event()  # Signal to wake processor immediately
        # Phase 2 of the process split (2026-05-12): per-job
        # terminal-state events let HTTP routes block on a specific
        # job's completion. Used by ``await_job()`` for the
        # ``?wait=true`` legacy-compat path in route conversions —
        # the new shape is ``return {"job_id": id}`` + the client
        # polls, but old callers can opt into inline waiting.
        # Entries are created on demand inside ``await_job`` and
        # cleared in ``_signal_job_terminal`` after firing.
        self._job_done_events: dict[int, asyncio.Event] = {}
        self._clock: callable | None = None  # Override for testing: returns datetime
        # Optional callback fired when LLM transitions from unhealthy → healthy.
        # Used to auto-restore quarantined watcher files.
        self._restore_quarantine_cb: callable | None = None
        # Optional LLM provider for self-healing health probes.
        # When set, the work queue re-probes the LLM every _REPROBE_INTERVAL
        # seconds instead of waiting up to 15 min for the heartbeat.
        self._llm: object | None = None
        self._last_reprobe: float = 0.0  # monotonic timestamp of last probe
        # Phase 2 (2026-04-30) — zombie detection.
        # ``_heartbeat_interval_seconds`` is how often a running job updates
        # its row's ``last_heartbeat_at`` column.
        # ``_zombie_stale_threshold_seconds`` is the cutoff after which a
        # row in state='running' with a stale heartbeat is reclaimed (flipped
        # back to 'pending' OR moved to dead-letter if max attempts hit).
        self._heartbeat_interval_seconds = (
            heartbeat_interval_seconds
            if heartbeat_interval_seconds is not None
            else _DEFAULT_HEARTBEAT_INTERVAL_SECONDS
        )
        self._zombie_stale_threshold_seconds = (
            zombie_stale_threshold_seconds
            if zombie_stale_threshold_seconds is not None
            else _DEFAULT_ZOMBIE_STALE_THRESHOLD_SECONDS
        )
        # Phase 7a (2026-04-30) — per-job hard wall clock. See constant docstring.
        self._handler_wall_clock_seconds = (
            handler_wall_clock_seconds
            if handler_wall_clock_seconds is not None
            else _DEFAULT_HANDLER_WALL_CLOCK_SECONDS
        )
        # PID of the process running this queue — used to distinguish "rows
        # owned by the current process" from "rows leaked by a prior PID."
        # Captured eagerly so reclaim is correct even if os.getpid() changes
        # later (it doesn't, but defensive).
        import os
        self._worker_pid: int = os.getpid()

        # P2 Phase 1 sub-piece 2 (2026-05-05) — lease columns.
        # ``_lease_duration_seconds`` controls how far in the future
        # ``lease_until`` is set when claiming a job and on every heartbeat.
        # Default 90s = 3× heartbeat interval, so 2 missed heartbeats = stale.
        self._lease_duration_seconds = (
            lease_duration_seconds
            if lease_duration_seconds is not None
            else _DEFAULT_LEASE_DURATION_SECONDS
        )
        # ``_worker_id`` is the composite identity matching
        # ``ProcessRegistry.process_id`` — ``f"{pid}-{started_at}"``.
        # Set by main.py via ``set_worker_id`` AFTER ProcessRegistry has
        # registered so the worker_id values stamped on work_queue rows
        # match the rows in process_registry. Fallback (when not set):
        # ``f"{pid}-startup"`` — sufficient for legacy single-process mode
        # where PID-reuse-during-vault-lifetime is vanishingly rare.
        self._worker_id: str = f"{self._worker_pid}-startup"
        # WFL1-02 (2026-12-27): lanes. A lane claims only its own job types
        # and looks for work every ``poll_seconds``; the main loop leaves
        # those types alone. A person's workflow run would otherwise wait
        # behind every ingest already in line, before each of its steps.
        # Claiming is a compare-and-swap, so several loops are safe
        # (test_work_queue_cas.py).
        self._lanes: dict[str, _Lane] = {}

    def add_lane(self, name: str, job_types: set[str] | frozenset[str], *, poll_seconds: float) -> None:
        """Give ``job_types`` a loop of their own. Call before :meth:`start`."""
        types = frozenset(job_types)
        taken = self._lane_types() - self._lanes.get(name, _Lane(name, frozenset(), 0)).job_types
        if types & taken:
            raise ValueError(f"lane {name!r}: {sorted(types & taken)} already belong to another lane")
        self._lanes[name] = _Lane(name=name, job_types=types, poll_seconds=float(poll_seconds))

    def _lane_types(self) -> frozenset[str]:
        out: frozenset[str] = frozenset()
        for lane in self._lanes.values():
            out |= lane.job_types
        return out

    def _wake_lanes(self, job_type: str | None = None) -> None:
        for lane in self._lanes.values():
            if job_type is None or job_type in lane.job_types:
                lane.event.set()

    async def has_live_job(self, job_type: str, payload: dict) -> bool:
        """Whether a job with exactly this payload is waiting, retrying or running."""
        async with self._db.execute(
            "SELECT 1 FROM work_queue WHERE job_type = ? AND payload = ? "
            "AND status IN ('pending', 'failed', 'running') LIMIT 1",
            (job_type, json.dumps(payload, sort_keys=True)),
        ) as cursor:
            return await cursor.fetchone() is not None

    def _now(self) -> datetime:
        """Current time — overridable for testing."""
        if self._clock:
            return self._clock()
        return datetime.now(UTC)

    # ── Schema ──

    async def init_schema(self) -> None:
        """Create work queue tables if they don't exist + run idempotent migrations."""
        await self._db.executescript("""
            CREATE TABLE IF NOT EXISTS work_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_type TEXT NOT NULL,
                payload TEXT NOT NULL DEFAULT '{}',
                status TEXT NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL DEFAULT 0,
                next_retry TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                started_at TEXT,
                completed_at TEXT,
                error TEXT,
                result TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_wq_status ON work_queue(status);
            CREATE INDEX IF NOT EXISTS idx_wq_next_retry ON work_queue(next_retry);
            CREATE INDEX IF NOT EXISTS idx_wq_job_type ON work_queue(job_type);
        """)
        await self._db.commit()

        # ── Phase 2 (2026-04-30) — heartbeat + worker_pid columns ──
        # Idempotent migrations. Pre-Phase-2 rows have NULL for both
        # columns; ``reclaim_zombies`` treats NULL heartbeat as zombie
        # after a one-time grace period so the first reclaim sweep
        # claims them cleanly.
        for column_def in (
            "ALTER TABLE work_queue ADD COLUMN last_heartbeat_at TEXT",
            "ALTER TABLE work_queue ADD COLUMN worker_pid INTEGER",
            # P2 Phase 1 sub-piece 2 (2026-05-05) — lease columns.
            # ``worker_id`` is the composite identity ``f"{pid}-{started_at}"``
            # matching ``ProcessRegistry.process_id``. ``lease_until`` is
            # the wall-clock time the lease expires. Pre-migration rows
            # carry NULL for both; ``reclaim_zombies`` falls back to the
            # legacy heartbeat logic for those rows so no row is stranded.
            "ALTER TABLE work_queue ADD COLUMN worker_id TEXT",
            "ALTER TABLE work_queue ADD COLUMN lease_until TEXT",
        ):
            try:
                await self._db.execute(column_def)
            except Exception:
                # Column already exists — idempotent re-init is fine.
                pass
        # Index on last_heartbeat_at to make zombie reclaim sweeps fast
        # when the queue grows large.
        try:
            await self._db.execute(
                "CREATE INDEX IF NOT EXISTS idx_wq_heartbeat ON work_queue(last_heartbeat_at)",
            )
        except Exception:
            pass
        # Module counters must scan metadata only. A job_type-only index forces
        # one table lookup per retained job, including pages carrying payloads.
        # Cover the read to keep the shared read connection responsive at scale.
        # Create after the heartbeat-column migration so older vaults upgrade.
        await self._db.execute(
            "CREATE INDEX IF NOT EXISTS idx_wq_module_status "
            "ON work_queue(job_type, status, last_heartbeat_at)",
        )
        # Index on lease_until — same purpose for the new lease-aware
        # reclaim path. Lookups by lease_until are point-in-time checks
        # against ``WHERE lease_until < ?``, exactly the workload an
        # index is built for.
        try:
            await self._db.execute(
                "CREATE INDEX IF NOT EXISTS idx_wq_lease ON work_queue(lease_until)",
            )
        except Exception:
            pass
        await self._db.commit()

    # ── P2 Phase 1 sub-piece 2 — worker_id setter ──

    def set_worker_id(self, worker_id: str) -> None:
        """Set this queue's composite worker identity.

        Called by ``main.py`` lifespan AFTER ``ProcessRegistry.register``
        completes, so the value stamped on rows matches the corresponding
        ``process_registry.process_id`` row. Empty string falls back to
        the constructor default (``f"{pid}-startup"``).

        Pure setter — does not touch existing rows. Future ``_execute_job``
        calls stamp the new value; rows claimed before this call retain
        their previous ``worker_id`` (typically ``-startup``), which is
        still valid for reclaim purposes.
        """
        if worker_id:
            self._worker_id = worker_id

    @property
    def worker_id(self) -> str:
        """Read-only view of the composite worker identity."""
        return self._worker_id

    # ── Handler Registration ──

    def register_handler(
        self,
        job_type: str,
        handler: Any,
        *,
        needs_llm: bool = True,
        wall_clock_seconds: int | None = None,
    ) -> None:
        """Register an async handler for a job type.

        Handler signature: async def handler(payload: dict) -> dict | None

        ``needs_llm`` (default True) declares whether this job's work depends
        on the LLM. LLM-dependent jobs defer in ``_process_batch`` when the
        LLM is unhealthy (the queue's original "guarantee every LLM-dependent
        job completes" purpose). Set ``needs_llm=False`` for pure-I/O jobs —
        e.g. the Outlook import (COM → inbox markdown) must run even during an
        LLM outage so it buffers emails for the LLM-dependent ingest that
        defers separately. Default True keeps every existing handler's
        behavior byte-identical.

        ``wall_clock_seconds`` (default None = the queue-wide 900s bound)
        raises THIS job type's hard per-execution ceiling. For job types
        whose honest worst case exceeds the default — media transcription
        downloads + whisper-transcribes up to the duration cap — a too-small
        ceiling isn't a safety net, it's an infinite fail/retry loop: every
        attempt is killed at 900s and rescheduled forever. Values below the
        queue default are ignored (the default is a floor, not a ceiling).

        2026-05-09: warns on silent override. Mirrors the warning shape on
        Registry.register_tool and CronScheduler.register_handler — same
        architectural class where two registrations of the same name lead
        to one silently winning.
        """
        if job_type in self._handlers and self._handlers[job_type] is not handler:
            log.warning(
                "work_queue handler registration collision: job_type '%s' already had a handler; "
                "second registration replaces it. Use distinct job_type names if both should coexist.",
                job_type,
            )
        self._handlers[job_type] = handler
        if needs_llm:
            self._llm_independent.discard(job_type)
        else:
            self._llm_independent.add(job_type)
        if wall_clock_seconds is not None and int(wall_clock_seconds) > self._handler_wall_clock_seconds:
            self._handler_wall_clocks[job_type] = int(wall_clock_seconds)
        else:
            self._handler_wall_clocks.pop(job_type, None)
        log.debug(
            "Work queue: registered handler for '%s' (needs_llm=%s, wall_clock=%ss)",
            job_type, needs_llm,
            self._handler_wall_clocks.get(job_type, self._handler_wall_clock_seconds),
        )

    # ── LLM Health ──

    def set_llm_health(self, healthy: bool, model: str = "") -> None:
        """Update LLM availability status. Called by health monitor."""
        was_unhealthy = not self._llm_healthy
        self._llm_healthy = healthy
        if model:
            self._active_model = model
        # Wake the processor if LLM just came back online
        if healthy and was_unhealthy:
            log.info("Work queue: LLM available (%s) — draining pending jobs", model or self._active_model)
            self._drain_event.set()
            self._wake_lanes()
            # Also auto-restore quarantined files so the watcher retries them.
            if self._restore_quarantine_cb:
                try:
                    self._restore_quarantine_cb()
                except Exception:
                    log.exception("Work queue: auto-restore-quarantine callback failed")

    def set_provider_health_map(self, health: dict[str, bool]) -> None:
        """H2 — publish the per-provider health map (from the heartbeat /
        ProviderRegistry.health()). Wakes the processor when ANY provider just
        recovered so provider-tagged jobs drain promptly. Never raises."""
        if not isinstance(health, dict):
            return
        recovered = any(
            health.get(k) and not self._provider_health.get(k) for k in health
        )
        self._provider_health = {str(k): bool(v) for k, v in health.items()}
        if recovered:
            self._drain_event.set()
            self._wake_lanes()

    def _provider_ready(self, payload: Any) -> bool:
        """Whether a job's required provider is healthy. A job payload may carry
        a ``provider`` tag (H2); if so it gates on the per-provider map, else on
        the global flag. Unknown provider (never published) falls back to the
        global flag so a tag never strands a job."""
        provider = ""
        if isinstance(payload, dict):
            provider = str(payload.get("provider") or "").strip()
        if provider and provider in self._provider_health:
            return self._provider_health[provider]
        return self._llm_healthy

    @property
    def llm_healthy(self) -> bool:
        return self._llm_healthy

    @property
    def active_model(self) -> str:
        return self._active_model

    async def _reprobe_llm_health(self) -> bool:
        """Lightweight LLM probe when unhealthy and pending jobs exist.

        Bridges the gap between the 30s poll interval and the 15-min
        heartbeat cycle so Ollama coming online is detected within ~60s
        instead of up to 15 minutes.
        """
        import time

        now = time.monotonic()
        if now - self._last_reprobe < _REPROBE_INTERVAL:
            return False  # too soon since last probe

        self._last_reprobe = now

        if not self._llm:
            return False  # no provider to probe

        try:
            from agntspace.llm.base import Message as LLMMessage

            await asyncio.wait_for(
                self._llm.complete(  # type: ignore[union-attr]
                    messages=[LLMMessage(role="user", content="ping")],
                    system="Reply with exactly: pong",
                    max_tokens=10,
                    temperature=0,
                ),
                timeout=10,
            )
            # LLM is back — update health
            model_name = getattr(self._llm, "model_name", getattr(self._llm, "_model", ""))
            self.set_llm_health(True, model=model_name)
            log.info("Work queue: LLM reprobe succeeded — draining pending jobs")
            return True
        except Exception:
            # If Ollama mode, try auto-starting it
            _model = getattr(self._llm, "_model", "") or ""
            if _model.startswith("ollama/") or _model.startswith("ollama_chat/"):
                from agntspace.llm.ollama_discovery import ensure_ollama_running
                if ensure_ollama_running():
                    log.info("Work queue: Ollama auto-started, marking healthy")
                    model_name = getattr(self._llm, "model_name", _model)
                    self.set_llm_health(True, model=model_name)
                    return True
            log.debug("Work queue: LLM reprobe still failing")
            return False

    # ── Enqueue ──

    async def enqueue(
        self,
        job_type: str,
        payload: dict | None = None,
        max_attempts: int = _MAX_ATTEMPTS,
        deduplicate: bool = True,
    ) -> int | None:
        """Add a job to the queue. Returns the job ID.

        With ``deduplicate=True`` (the default), if an identical
        pending/failed row already exists, returns its existing ID
        rather than inserting a new one — callers can poll that ID
        for the in-flight outcome. Pre-Phase-2 versions returned
        ``None`` on dedup; the legacy background-task callers
        (asyncio.create_task wrappers) discard the return so the
        change is non-breaking.

        Args:
            job_type: Handler key (e.g., 'ingest', 'compile')
            payload: JSON-serializable dict with job parameters
            max_attempts: 0 = retry forever (default)
            deduplicate: If True, skip if identical pending job exists
        """
        payload = payload or {}
        payload_json = json.dumps(payload, sort_keys=True)
        now = self._now().isoformat()

        if deduplicate:
            # Check for existing pending/failed job with same type and payload
            async with self._db.execute(
                "SELECT id FROM work_queue WHERE job_type = ? AND payload = ? AND status IN ('pending', 'failed')",
                (job_type, payload_json),
            ) as cursor:
                existing = await cursor.fetchone()
                if existing:
                    log.debug("Work queue: dedup — %s already queued (id=%d)", job_type, existing[0])
                    # Phase 2 of the process split (2026-05-12):
                    # return the EXISTING job_id rather than None so
                    # HTTP route consumers can return a usable
                    # ``status_url`` to clients that double-click. The
                    # legacy background-task callers
                    # (asyncio.create_task wrappers) discard the
                    # return value, so they're unaffected.
                    return int(existing[0])

        async with self._db.execute(
            """INSERT INTO work_queue (job_type, payload, status, max_attempts, next_retry, created_at, updated_at)
               VALUES (?, ?, 'pending', ?, ?, ?, ?)""",
            (job_type, payload_json, max_attempts, now, now, now),
        ) as cursor:
            job_id = cursor.lastrowid
        await self._db.commit()

        log.info("Work queue: enqueued %s (id=%d, payload=%s)", job_type, job_id, payload_json[:200])

        if self._heartbeat:
            await self._heartbeat.record_pulse(
                "automation",
                f"Queued {job_type}: {self._describe_job(job_type, payload)}",
            )

        # Wake the processor (and the lane that owns this type, if any)
        self._drain_event.set()
        self._wake_lanes(job_type)
        return job_id

    # ── Per-job wait (Phase 2 of the process split) ──

    def _signal_job_terminal(self, job_id: int) -> None:
        """Fire + drop the per-job event for ``job_id`` if any caller is
        waiting on it via :meth:`await_job`.

        Called from the two terminal-state transitions inside
        :meth:`_execute_job` (success and dead_letter). The retry path
        writes ``status='failed'`` but THAT row is NOT terminal — the
        dispatcher will re-claim it on the next poll cycle, so we
        deliberately do NOT signal there.

        Idempotent: subsequent calls with the same ``job_id`` are
        no-ops because the event was already popped. The popped event
        is set anyway in case a late waiter races (a caller can still
        await an event that's been removed from the dict as long as
        they hold a reference).
        """

        evt = self._job_done_events.pop(job_id, None)
        if evt is not None:
            evt.set()

    async def count_jobs(
        self, job_type: str, payload: dict | None = None, *, status: str = "",
    ) -> int:
        """How many jobs match this type (+ exact payload, + status)?

        A real ``COUNT(*)`` (Rule 20). Exists because ``enqueue``'s dedup only
        looks at ``pending``/``failed`` rows — by design, so a finished job can
        legitimately be re-run — which leaves callers that WANT to bound
        re-runs with no way to ask how many already happened. The
        uncategorized-draft sweep uses it so a draft whose lines are genuinely
        unplaceable stops being retried, and it survives a restart because the
        queue table is the record rather than any in-memory counter.

        The payload is matched on the same canonical ``sort_keys`` JSON
        ``enqueue`` stores, so a caller cannot miss its own rows by ordering a
        dict differently.
        """
        clauses = ["job_type = ?"]
        params: list = [job_type]
        if payload is not None:
            clauses.append("payload = ?")
            params.append(json.dumps(payload, sort_keys=True))
        if status:
            clauses.append("status = ?")
            params.append(status)
        try:
            async with self._db.execute(
                f"SELECT COUNT(*) FROM work_queue WHERE {' AND '.join(clauses)}",
                tuple(params),
            ) as cur:
                row = await cur.fetchone()
                return int(row[0]) if row else 0
        except Exception:
            log.debug("count_jobs failed for %s", job_type, exc_info=True)
            return 0

    async def get_job(self, job_id: int) -> dict | None:
        """Return the full row state for ``job_id`` regardless of
        terminal-ness. Phase 2 Session 5 (2026-05-15): the UI's
        poll-and-progress toaster needs to see IN-FLIGHT state
        (status, attempts, last_heartbeat_at, elapsed) too, not just
        terminal results — the existing ``_fetch_job_terminal_state``
        returns None until the job completes, which is correct for
        ``await_job`` but useless for "show progress while it runs".

        Returns a dict with the canonical row shape, or None when the
        job_id doesn't exist:

        ``{id, job_type, payload, status, attempts, max_attempts,
        next_retry, created_at, updated_at, started_at, completed_at,
        error, result, last_heartbeat_at, worker_pid, worker_id,
        lease_until}``

        ``payload`` and ``result`` are JSON-decoded when non-empty;
        invalid JSON falls through to the raw string so callers can
        decide how to handle corrupt rows. Reads through the
        read-replica connection (``_db_read``) so polling doesn't
        contend with the writer side.
        """

        async with self._db_read.execute(
            """SELECT id, job_type, payload, status, attempts, max_attempts,
                      next_retry, created_at, updated_at, started_at,
                      completed_at, error, result, last_heartbeat_at,
                      worker_pid, worker_id, lease_until
               FROM work_queue WHERE id = ?""",
            (job_id,),
        ) as cursor:
            row = await cursor.fetchone()
        if row is None:
            return None

        (
            row_id, job_type, payload_raw, status, attempts, max_attempts,
            next_retry, created_at, updated_at, started_at, completed_at,
            error, result_raw, last_heartbeat_at, worker_pid, worker_id,
            lease_until,
        ) = row

        # JSON-decode payload (always written as JSON by enqueue) +
        # result (always JSON when present); preserve raw on parse
        # failure rather than crashing the read.
        def _decode(value: str | None) -> Any:
            if not value:
                return None
            try:
                return json.loads(value)
            except Exception:  # noqa: BLE001 — defensive against corrupt rows
                return value

        return {
            "id": row_id,
            "job_type": job_type,
            "payload": _decode(payload_raw),
            "status": status,
            "attempts": attempts,
            "max_attempts": max_attempts,
            "next_retry": next_retry,
            "created_at": created_at,
            "updated_at": updated_at,
            "started_at": started_at,
            "completed_at": completed_at,
            "error": error,
            "result": _decode(result_raw),
            "last_heartbeat_at": last_heartbeat_at,
            "worker_pid": worker_pid,
            "worker_id": worker_id,
            "lease_until": lease_until,
            # Convenience boolean — clients polling for progress can
            # short-circuit on ``terminal: true`` rather than re-matching
            # the status enum.
            "terminal": status in ("completed", "dead_letter"),
        }

    async def _fetch_job_terminal_state(
        self, job_id: int,
    ) -> tuple[str, str | None, str | None] | None:
        """Return ``(status, result_json, error)`` for ``job_id`` IFF
        the row is in a terminal state (``completed`` / ``dead_letter``),
        else None (still pending / running / scheduled for retry) or
        the job doesn't exist.

        Distinguishes "doesn't exist" from "still in-flight" via the
        empty-result tuple: callers that get None back must re-check
        existence themselves if they care to differentiate. The two
        cases collapse cleanly for ``await_job``'s purpose: both mean
        "keep waiting" (an unknown job_id never finishes, so it
        TimeoutErrors).
        """

        async with self._db_read.execute(
            "SELECT status, result, error FROM work_queue WHERE id = ?",
            (job_id,),
        ) as cursor:
            row = await cursor.fetchone()
        if row is None:
            return None
        status, result, error = row
        if status in ("completed", "dead_letter"):
            return (status, result, error)
        return None

    async def await_job(
        self,
        job_id: int,
        *,
        timeout: float = 600.0,
    ) -> dict:
        """Block until ``job_id`` reaches a terminal state.

        Returns ``{"job_id", "status", "result", "error"}`` where:

        * ``status`` is one of ``"completed"`` / ``"dead_letter"``.
        * ``result`` is the JSON-decoded handler return value (or None
          when the handler returned None on a completed job).
        * ``error`` is the last failure string when status is
          ``"dead_letter"`` (else None).

        ``completed`` is the success path; ``dead_letter`` is the
        retry-exhausted failure path. Both are terminal — neither
        raises. Callers inspect ``status`` to branch.

        ``timeout`` defaults to 10 minutes — matches the work queue's
        per-job wall-clock limit (``_DEFAULT_HANDLER_WALL_CLOCK_SECONDS``).
        Raises :class:`asyncio.TimeoutError` if the job hasn't reached a
        terminal state within the window. Raises :class:`KeyError` if
        the job_id isn't found AT ALL at the timeout boundary.

        Phase 2 of the process split (2026-05-12): this is the
        prerequisite primitive for route conversions — long-running
        POST endpoints can switch from blocking inline to returning a
        ``job_id`` + supporting ``?wait=true`` for backward-compat
        callers that need the resolved result. See
        ``tasks/plan-process-split-route-audit.md`` for the full
        conversion plan.
        """

        # Fast path: already terminal. No need to allocate an event.
        terminal = await self._fetch_job_terminal_state(job_id)
        if terminal is not None:
            return _await_job_response(job_id, terminal)

        # Allocate (or reuse) the per-job event. Multiple awaiters on
        # the same job share one event — the dispatcher's signal wakes
        # them all. The first awaiter creates; subsequent ones reuse.
        evt = self._job_done_events.get(job_id)
        if evt is None:
            evt = asyncio.Event()
            self._job_done_events[job_id] = evt

        # The event alone is NOT sufficient. ``_job_done_events`` is an
        # in-memory dict and the Event is a process-local object, but the
        # job is executed by whichever process claimed it. In the split
        # deployment (web + worker) the WORKER sets its own Event while the
        # WEB process waits on a different object that nothing will ever
        # set — so the wait ran to the full timeout even though the job had
        # completed. Measured 2026-07-29 on the live stack: job 362119
        # completed in 36s, `POST /api/kb/main/compile` (wait=true, the
        # DEFAULT) was still blocked at 900s. The route docstring claimed
        # this path "still works" via "the shared SQLite event loop"; there
        # is no such cross-process signal.
        #
        # So: race the local Event against a poll of the shared table. The
        # Event keeps singleton mode at near-zero latency (it fires the
        # instant the handler returns); the poll is what makes the
        # cross-process case terminate at all.
        try:
            terminal = await self._await_terminal_racing_poll(
                job_id, evt, timeout=timeout,
            )
        except TimeoutError:
            # Final existence check so we can distinguish "unknown
            # job_id" from "job still in-flight at timeout". The
            # unknown case is a programming error in the caller; the
            # in-flight case is just a slow handler.
            terminal_final = await self._fetch_job_terminal_state(job_id)
            if terminal_final is not None:
                # Raced with a late completion — return it.
                return _await_job_response(job_id, terminal_final)
            # Last attempt to identify "doesn't exist" before raising
            # the timeout. A non-existent id never produces a row.
            async with self._db_read.execute(
                "SELECT 1 FROM work_queue WHERE id = ? LIMIT 1",
                (job_id,),
            ) as cursor:
                exists = (await cursor.fetchone()) is not None
            if not exists:
                raise KeyError(
                    f"work_queue job_id {job_id!r} does not exist"
                ) from None
            raise
        finally:
            # Drop our reference so the dict doesn't grow without bound.
            # ``_signal_job_terminal`` pops only in the process that RAN
            # the job, so in the split deployment the waiting process
            # would otherwise leak one entry per awaited job.
            self._job_done_events.pop(job_id, None)

        if terminal is None:
            # Race: event fired but row wasn't terminal? Shouldn't
            # happen because ``_signal_job_terminal`` is called AFTER
            # the SQL UPDATE + commit. Treat as a transient — final
            # SELECT will find it on the very next probe.
            raise RuntimeError(
                f"job {job_id} signalled terminal but row is not yet committed "
                "— this indicates a write-after-signal race in _execute_job"
            )
        return _await_job_response(job_id, terminal)

    async def _await_terminal_racing_poll(
        self,
        job_id: int,
        evt: asyncio.Event,
        *,
        timeout: float,
    ) -> dict | None:
        """Wait for ``job_id`` to go terminal, by EITHER signal path.

        Returns the terminal row, or None when the local Event fired but
        the row read back non-terminal (the caller turns that into the
        write-after-signal RuntimeError). Raises :class:`TimeoutError`
        when neither path resolves inside ``timeout``.

        Two signals, because there are two topologies:

        * in-process (singleton, or the worker awaiting its own job) —
          ``evt`` fires immediately when the handler returns.
        * cross-process (web awaits a job the worker runs) — nothing
          fires ``evt`` here, so only the table poll can observe it.

        Polling is deliberately the FALLBACK rather than the only
        mechanism: making every wait poll-driven would add up to
        ``_AWAIT_JOB_POLL_SECONDS`` of latency to the common singleton
        path, which is the one interactive callers actually hit.
        """

        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        waiter: asyncio.Task[bool] = asyncio.ensure_future(evt.wait())
        try:
            while True:
                remaining = deadline - loop.time()
                if remaining <= 0:
                    raise TimeoutError
                done, _ = await asyncio.wait(
                    {waiter},
                    timeout=min(_AWAIT_JOB_POLL_SECONDS, remaining),
                )
                if waiter in done:
                    # Local dispatcher signalled. May legitimately read
                    # back None -> caller raises the write-after-signal
                    # error, preserving the pre-existing contract.
                    return await self._fetch_job_terminal_state(job_id)
                terminal = await self._fetch_job_terminal_state(job_id)
                if terminal is not None:
                    return terminal
        finally:
            waiter.cancel()

    # ── Queue Status ──

    async def oldest_untouched_eligible_seconds(self) -> float | None:
        """Age (seconds) of the longest-UNTOUCHED eligible pending job (D3).

        Eligible = ``status='pending'`` AND ``next_retry`` absent or due.
        "Untouched" is measured from ``updated_at`` — a healthy drain loop
        attempts eligible jobs (bumping ``updated_at``), so this number
        stays small; a wedged-but-alive worker (the 2026-07-14 class:
        process up, event loop dead) lets it grow unbounded. DB-side MIN
        (Rule 20). None when no eligible job exists. Never raises.
        """
        if not self._db:
            return None
        now = self._now()
        try:
            cur = await self._db.execute(
                "SELECT MIN(updated_at) FROM work_queue "
                "WHERE status = 'pending' AND (next_retry IS NULL OR next_retry <= ?)",
                (now.isoformat(),),
            )
            row = await cur.fetchone()
            await cur.close()
        except Exception:
            log.debug("oldest_untouched_eligible_seconds query failed", exc_info=True)
            return None
        if not row or not row[0]:
            return None
        try:
            oldest = datetime.fromisoformat(str(row[0]).replace("Z", "+00:00"))
            if oldest.tzinfo is None:
                oldest = oldest.replace(tzinfo=UTC)
            return max(0.0, (now - oldest).total_seconds())
        except (ValueError, TypeError):
            return None

    async def get_status(self) -> dict:
        """Get queue overview for API/UI.

        Phase 5 (2026-04-30) — Rule 20: counter honesty. The legacy
        ``counts.running`` mixed live workers with orphaned rows, lying
        when zombies accumulated. Now ``counts`` reports six distinct
        keys: ``pending``, ``retrying``, ``running_live``, ``running_orphan``,
        ``completed``, ``dead_letter``. Live + orphan never overlap.

        Backwards compat: ``counts.running`` is preserved as a deprecated
        alias = ``running_live + running_orphan`` for older UIs that
        haven't been updated yet.
        """

        counts: dict[str, int] = {
            "pending": 0,
            "retrying": 0,  # subset of "failed" with next_retry in future
            "running_live": 0,
            "running_orphan": 0,
            "completed": 0,
            "dead_letter": 0,
        }

        # Coarse pass — group by status. Splits running rows in pass 2.
        # P2.2: pure SELECT — read-replica path.
        async with self._db_read.execute(
            "SELECT status, COUNT(*) FROM work_queue GROUP BY status",
        ) as cursor:
            raw_counts: dict[str, int] = {row[0]: row[1] for row in await cursor.fetchall()}

        counts["pending"] = raw_counts.get("pending", 0)
        # 'failed' rows are scheduled for retry — semantic alias 'retrying'
        # for UI clarity.
        counts["retrying"] = raw_counts.get("failed", 0)
        counts["completed"] = raw_counts.get("completed", 0)
        counts["dead_letter"] = raw_counts.get("dead_letter", 0)

        # Pass 2 — split running by heartbeat freshness.
        cutoff = (
            self._now() - timedelta(seconds=self._zombie_stale_threshold_seconds)
        ).isoformat()
        # P2.2: pure SELECT — read-replica path.
        async with self._db_read.execute(
            """SELECT
                   SUM(CASE WHEN last_heartbeat_at IS NOT NULL AND last_heartbeat_at >= ? THEN 1 ELSE 0 END) AS live,
                   SUM(CASE WHEN last_heartbeat_at IS NULL OR last_heartbeat_at < ? THEN 1 ELSE 0 END) AS orphan
               FROM work_queue WHERE status = 'running'""",
            (cutoff, cutoff),
        ) as cursor:
            row = await cursor.fetchone()
        counts["running_live"] = int(row[0] or 0) if row else 0
        counts["running_orphan"] = int(row[1] or 0) if row else 0

        # Backwards-compat alias for older UIs reading counts.running.
        # = live + orphan. NEW callers should read running_live separately.
        counts["running"] = counts["running_live"] + counts["running_orphan"]

        pending_jobs: list[dict] = []
        # P2.2: pure SELECT — read-replica path.
        async with self._db_read.execute(
            """SELECT id, job_type, payload, attempts, next_retry, error, created_at
               FROM work_queue WHERE status IN ('pending', 'failed')
               ORDER BY created_at ASC LIMIT 50""",
        ) as cursor:
            async for row in cursor:
                pending_jobs.append({
                    "id": row[0], "job_type": row[1],
                    "payload": json.loads(row[2]),
                    "attempts": row[3], "next_retry": row[4],
                    "last_error": row[5], "created_at": row[6],
                })

        return {
            "llm_healthy": self._llm_healthy,
            "active_model": self._active_model,
            "counts": counts,
            "pending_jobs": pending_jobs,
            "total_pending": counts["pending"] + counts["retrying"],
        }

    # Terminal statuses — the rows `get_history` lists. Kept as one constant so
    # the COUNT and the SELECT below can never disagree about what "history"
    # means, which is the only way `total` could drift from `items` again.
    _HISTORY_STATUSES: tuple[str, ...] = ("completed", "dead_letter")  # arch:deterministic — schema status enum, not a policy

    async def count_history(self) -> int:
        """True number of terminal jobs, independent of any page size.

        Rule 20: a ``total`` computed as ``len(<sliced list>)`` is a lie wearing
        a pagination shape — it reports the page size as the grand total, so a
        vault with 300 finished jobs renders "50". The count MUST come from a
        separate query path than the list it describes; proving it with the same
        truncated list is what the rule forbids. Mirrors
        ``DecisionLogger.count_action_type``, added for this exact bug class.
        """
        placeholders = ",".join("?" * len(self._HISTORY_STATUSES))
        # P2.2: pure SELECT — read-replica path.
        async with self._db_read.execute(
            f"SELECT COUNT(*) FROM work_queue WHERE status IN ({placeholders})",  # noqa: S608 — placeholders are generated from a private constant, never user input
            self._HISTORY_STATUSES,
        ) as cursor:
            row = await cursor.fetchone()
        return int(row[0]) if row else 0

    async def get_history(self, limit: int = 50) -> list[dict]:
        """Get recently completed/dead_letter jobs."""
        jobs: list[dict] = []
        placeholders = ",".join("?" * len(self._HISTORY_STATUSES))
        # P2.2: pure SELECT — read-replica path.
        async with self._db_read.execute(
            # A job that gave up never completed, so it has no completed_at. NULL
            # sorts last: every one of them fell below the finished jobs and off
            # the page, taking its Retry with it. updated_at is when it ended.
            f"""SELECT id, job_type, payload, status, attempts, completed_at, error, result, updated_at
               FROM work_queue WHERE status IN ({placeholders})
               ORDER BY COALESCE(completed_at, updated_at) DESC, id DESC LIMIT ?""",  # noqa: S608 — placeholders from a private constant, never user input
            (*self._HISTORY_STATUSES, limit),
        ) as cursor:
            async for row in cursor:
                jobs.append({
                    "id": row[0], "job_type": row[1],
                    "payload": json.loads(row[2]),
                    "status": row[3], "attempts": row[4],
                    "completed_at": row[5], "error": row[6],
                    "result": row[7],
                    "ended_at": row[5] or row[8],
                })
        return jobs

    async def counts_by_type(self) -> dict[str, dict[str, int]]:
        """Complete module counters, without loading job payloads or a page.

        A stale running row is orphaned, not evidence of live work. Use the
        same lease threshold as get_status so the two surfaces agree.
        """
        cutoff = (self._now() - timedelta(seconds=self._zombie_stale_threshold_seconds)).isoformat()
        async with self._db_read.execute(
            """SELECT job_type,
                      CASE WHEN status = 'running' AND
                           (last_heartbeat_at IS NULL OR last_heartbeat_at < ?)
                           THEN 'orphaned'
                           WHEN status = 'failed' THEN 'retrying'
                           ELSE status END AS observed_status,
                      COUNT(*)
               FROM work_queue GROUP BY job_type, observed_status""", (cutoff,),
        ) as cursor:
            result: dict[str, dict[str, int]] = {}
            for kind, status, count in await cursor.fetchall():
                result.setdefault(kind, {})[status] = int(count)
        return result

    async def list_jobs_of_type(
        self, job_type: str, *, limit: int = 50,
    ) -> tuple[list[dict], int]:
        """All rows of ONE job type, newest first, plus the TRUE total.

        The total is a separate ``COUNT(*)`` over the filtered set — never
        ``len()`` of the sliced list (Rule 20). Serves per-feature job
        surfaces (media transcription's /api/media/jobs) that need every
        status, not just the terminal ones ``get_history`` returns.
        """
        async with self._db_read.execute(
            "SELECT COUNT(*) FROM work_queue WHERE job_type = ?", (job_type,)
        ) as cursor:
            total = int((await cursor.fetchone())[0])
        jobs: list[dict] = []
        async with self._db_read.execute(
            """SELECT id, job_type, payload, status, attempts, max_attempts,
                      created_at, started_at, completed_at, next_retry, error, result
               FROM work_queue WHERE job_type = ?
               ORDER BY id DESC LIMIT ?""",
            (job_type, limit),
        ) as cursor:
            async for row in cursor:
                try:
                    payload = json.loads(row[2]) if row[2] else {}
                except (TypeError, ValueError):
                    payload = {}
                try:
                    result = json.loads(row[11]) if row[11] else None
                except (TypeError, ValueError):
                    result = None
                jobs.append({
                    "id": row[0], "job_type": row[1], "payload": payload,
                    "status": row[3], "attempts": row[4], "max_attempts": row[5],
                    "created_at": row[6], "started_at": row[7],
                    "completed_at": row[8], "next_retry": row[9],
                    "error": row[10], "result": result,
                })
        return jobs, total

    # ── Manual Controls ──

    async def retry_job(self, job_id: int) -> bool:
        """Reset a failed/dead_letter job to pending for immediate retry."""
        now = self._now().isoformat()
        async with self._db.execute(
            """UPDATE work_queue SET status = 'pending', next_retry = ?, updated_at = ?, error = NULL
               WHERE id = ? AND status IN ('failed', 'dead_letter')""",
            (now, now, job_id),
        ) as cursor:
            if cursor.rowcount == 0:
                return False
        await self._db.commit()
        self._drain_event.set()
        self._wake_lanes()
        return True

    async def retry_all(self) -> int:
        """Reset all failed/dead_letter jobs to pending."""
        now = self._now().isoformat()
        async with self._db.execute(
            """UPDATE work_queue SET status = 'pending', next_retry = ?, updated_at = ?, error = NULL
               WHERE status IN ('failed', 'dead_letter')""",
            (now, now),
        ) as cursor:
            count = cursor.rowcount
        await self._db.commit()
        if count:
            self._drain_event.set()
            self._wake_lanes()
        return count

    async def cancel_job(self, job_id: int) -> bool:
        """Cancel a pending/failed job."""
        async with self._db.execute(
            """DELETE FROM work_queue WHERE id = ? AND status IN ('pending', 'failed', 'dead_letter')""",
            (job_id,),
        ) as cursor:
            if cursor.rowcount == 0:
                return False
        await self._db.commit()
        return True

    async def delete_job(self, job_id: int) -> bool:
        """Delete ONE job row in any non-running state (history management).

        Broader than :meth:`cancel_job` (which spares completed rows): a
        user pruning their job list is deleting BOOKKEEPING, and a finished
        row is exactly the bookkeeping they mean. Running rows stay —
        deleting the row under a live handler would orphan the work.
        """
        async with self._db.execute(
            "DELETE FROM work_queue WHERE id = ? AND status != 'running'",
            (job_id,),
        ) as cursor:
            if cursor.rowcount == 0:
                return False
        await self._db.commit()
        return True

    async def clear_terminal_of_type(self, job_type: str) -> int:
        """Delete every finished (completed/dead_letter) row of ONE job type.

        The bulk half of :meth:`delete_job` for per-feature job surfaces
        ("Clear finished" on the media page). Pending/failed/running rows
        are live work and stay untouched.
        """
        async with self._db.execute(
            """DELETE FROM work_queue
               WHERE job_type = ? AND status IN ('completed', 'dead_letter')""",
            (job_type,),
        ) as cursor:
            count = cursor.rowcount
        await self._db.commit()
        return count

    async def clear_completed(self, older_than_days: int = 7) -> int:
        """Remove completed jobs older than N days."""
        cutoff = (self._now() - timedelta(days=older_than_days)).isoformat()
        async with self._db.execute(
            "DELETE FROM work_queue WHERE status = 'completed' AND completed_at < ?",
            (cutoff,),
        ) as cursor:
            count = cursor.rowcount
        await self._db.commit()
        return count

    # ── Processing Loop ──

    def start(self) -> None:
        """Start the background queue processor."""
        if self._task and not self._task.done():
            return
        self._running = True
        self._task = asyncio.create_task(self._run())
        for lane in self._lanes.values():
            if lane.task is None or lane.task.done():
                lane.task = asyncio.create_task(self._run_lane(lane))
        log.info("Work queue: processor started (lanes: %s)", ", ".join(self._lanes) or "none")

    def stop(self) -> None:
        """Stop the queue processor."""
        self._running = False
        self._drain_event.set()  # Wake to exit
        if self._task:
            self._task.cancel()
            self._task = None
        for lane in self._lanes.values():
            lane.event.set()
            if lane.task is not None:
                lane.task.cancel()
                lane.task = None
        log.info("Work queue: processor stopped")

    async def _run_lane(self, lane: _Lane) -> None:
        """A lane's loop: only its own job types, looked for every few seconds."""
        await asyncio.sleep(min(lane.poll_seconds, 2.0))
        while self._running:
            try:
                lane.event.clear()
                await self._process_batch(only=lane.job_types)
                try:
                    await asyncio.wait_for(lane.event.wait(), timeout=lane.poll_seconds)
                except TimeoutError:
                    pass
            except asyncio.CancelledError:
                break
            except Exception:
                log.exception("Work queue: lane %s error", lane.name)
                await asyncio.sleep(lane.poll_seconds)

    async def _run(self) -> None:
        """Main processing loop — runs forever, drains queue when LLM is available."""
        await asyncio.sleep(5)  # Let other services initialize

        # Immediately drain any pending jobs from before shutdown
        try:
            processed = await self._process_batch()
            if processed > 0:
                log.info("Work queue: drained %d pending jobs on startup", processed)
        except Exception:
            log.debug("Work queue: startup drain failed, will retry in loop", exc_info=True)

        while self._running:
            try:
                # Wait for signal or poll interval
                try:
                    await asyncio.wait_for(self._drain_event.wait(), timeout=_POLL_INTERVAL)
                except TimeoutError:
                    pass
                self._drain_event.clear()

                if not self._running:
                    break

                # Process all ready jobs
                processed = await self._process_batch()
                if processed > 0:
                    log.info("Work queue: processed %d jobs", processed)

            except asyncio.CancelledError:
                break
            except Exception:
                log.exception("Work queue: processor error")
                await asyncio.sleep(10)

    async def _process_batch(self, *, only: frozenset[str] | None = None) -> int:
        """Process all jobs that are ready. Returns count of jobs attempted.

        ``only`` limits the batch to a lane's job types. Without it this is
        the main loop, which leaves every lane's types to that lane.
        """
        now = self._now().isoformat()
        processed = 0
        type_clause, type_params = "", []
        if only is not None:
            type_clause = f" AND job_type IN ({', '.join('?' for _ in only)})"
            type_params = sorted(only)
        elif self._lanes:
            lane_types = sorted(self._lane_types())
            type_clause = f" AND job_type NOT IN ({', '.join('?' for _ in lane_types)})"
            type_params = lane_types

        # Fetch ready jobs: pending with next_retry <= now, or NULL next_retry
        async with self._db.execute(
            f"""SELECT id, job_type, payload, attempts, max_attempts
               FROM work_queue
               WHERE status IN ('pending', 'failed')
                 AND (next_retry IS NULL OR next_retry <= ?){type_clause}
               ORDER BY created_at ASC""",
            (now, *type_params),
        ) as cursor:
            jobs = await cursor.fetchall()

        # If LLM is unhealthy and there are pending jobs, try a quick reprobe
        # before giving up for another 30s cycle.  This closes the 15-minute
        # blind spot between heartbeat ticks.
        if jobs and not self._llm_healthy:
            await self._reprobe_llm_health()

        for row in jobs:
            if not self._running:
                break

            job_id, job_type, payload_json, attempts, max_attempts = row
            payload = json.loads(payload_json)

            # Check if handler exists
            handler = self._handlers.get(job_type)
            if not handler:
                log.warning("Work queue: no handler for job type '%s' (id=%d) — skipping", job_type, job_id)
                continue

            # Check LLM health before attempting LLM-dependent work. Jobs
            # registered with needs_llm=False (pure I/O — e.g. the Outlook
            # import lands emails in the durable inbox buffer; the
            # LLM-dependent ingest defers separately) run regardless so
            # their output is captured even during an LLM outage.
            if not self._provider_ready(payload) and job_type not in self._llm_independent:
                log.debug("Work queue: LLM unavailable — deferring %s (id=%d)", job_type, job_id)
                continue

            processed += 1
            self.in_flight += 1
            try:
                await self._execute_job(job_id, job_type, payload, handler, attempts, max_attempts)
            finally:
                self.in_flight = max(0, self.in_flight - 1)

        return processed

    # ── Phase 2 (2026-04-30) — heartbeat + zombie reclaim ──

    async def _ping_heartbeat_loop(self, job_id: int) -> None:
        """Re-stamp ``last_heartbeat_at`` for a running job until cancelled.

        Runs as a background task spawned by ``_execute_job``. Cancelled when
        the job completes (success / fail / dead-letter). Sleeps the
        configured interval between pings.

        Best-effort — a transient DB error logs at debug and continues; the
        next ping still fires. Worker death cancels this task naturally
        (asyncio task is GC'd with the process), leaving the heartbeat
        stale → reclaim sweep claims the row.
        """
        try:
            while True:
                await asyncio.sleep(self._heartbeat_interval_seconds)
                try:
                    # Heartbeat extends BOTH the legacy heartbeat-at column
                    # (Phase 2) AND the new lease_until (P2 Phase 1 sub-piece
                    # 2). lease_until = now + _lease_duration_seconds — every
                    # ping pushes the expiry further into the future, so a
                    # healthy worker keeps the row's lease comfortably ahead
                    # of any reclaim sweep.
                    now_dt = self._now()
                    now_iso = now_dt.isoformat()
                    lease_until_iso = (
                        now_dt + timedelta(seconds=self._lease_duration_seconds)
                    ).isoformat()
                    await self._db.execute(
                        "UPDATE work_queue SET last_heartbeat_at = ?, lease_until = ? "
                        "WHERE id = ? AND status = 'running'",
                        (now_iso, lease_until_iso, job_id),
                    )
                    await self._db.commit()
                except Exception:
                    # Don't let a transient DB error kill the loop. Next ping retries.
                    log.debug("Work queue: heartbeat ping failed for id=%d", job_id, exc_info=True)
        except asyncio.CancelledError:
            return

    async def reclaim_zombies(self) -> dict:
        """Sweep ``state='running'`` rows whose heartbeat is stale.

        For each row found:
          - If ``attempts < max_attempts`` (or ``max_attempts == 0`` —
            infinite retry) → flip back to ``'pending'`` so the queue
            picks it up on the next cycle. The attempt counter is NOT
            touched here: it counts CLAIMS, and the next claim's atomic
            ``attempts = attempts + 1`` (``_execute_job``) records the
            retry — so the backoff index grows exactly once per run.
          - Else → flip to ``'dead_letter'`` and emit a high-importance
            heartbeat pulse so the user sees the give-up.

        Idempotent. Returns ``{"scanned": N, "reclaimed": M, "dead_lettered": K}``.
        Safe to call repeatedly — fresh heartbeats are never touched.

        ``worker_pid`` defense (single-vault): rows whose ``worker_pid``
        matches the CURRENT process AND have a stale heartbeat are STILL
        zombies — that means our own process forked a worker that crashed.
        Reclaim them anyway. The single-vault process-lock invariant means
        no two AgntSpace instances run against the same vault, so a non-
        matching pid is also definitively dead.

        P2 Phase 1 sub-piece 2 (2026-05-05) — lease-aware filter. The
        SELECT now considers a row a zombie if EITHER:
          - ``lease_until`` is set and expired (new path), OR
          - ``last_heartbeat_at`` is NULL or older than the cutoff
            (legacy path — covers pre-migration rows whose lease_until
            is NULL).
        Both signals point the same direction for healthy workers
        (heartbeat ping extends both columns); the lease path is just
        more explicit and cheaper to evaluate (a single point-in-time
        comparison vs. computing now-heartbeat).
        """
        now_dt = self._now()
        now_iso = now_dt.isoformat()
        cutoff = (now_dt - timedelta(seconds=self._zombie_stale_threshold_seconds)).isoformat()

        # Find candidates: state='running' AND any of:
        #   (a) lease_until present and expired,
        #   (b) lease_until missing AND heartbeat NULL or stale (legacy path).
        #
        # NULL lease_until is treated as "no explicit lease set" — fall
        # through to heartbeat check. Pre-migration rows OR rows claimed
        # by an older binary still get reclaimed cleanly.
        async with self._db.execute(
            """SELECT id, job_type, attempts, max_attempts, last_heartbeat_at,
                      worker_pid, worker_id, lease_until
               FROM work_queue
               WHERE status = 'running'
                 AND (
                       (lease_until IS NOT NULL AND lease_until < ?)
                    OR (lease_until IS NULL
                        AND (last_heartbeat_at IS NULL OR last_heartbeat_at < ?))
                 )""",
            (now_iso, cutoff),
        ) as cursor:
            zombies = await cursor.fetchall()

        scanned = len(zombies)
        reclaimed = 0
        dead_lettered = 0

        if not zombies:
            return {"scanned": 0, "reclaimed": 0, "dead_lettered": 0}

        for row in zombies:
            (
                job_id, job_type, attempts, max_attempts,
                last_heartbeat, worker_pid, _worker_id, lease_until,
            ) = row

            # Defensive: skip rows whose lease_until is in the future
            # (race window where a fresh stamp landed between SELECT and
            # UPDATE). Lease is the PRIMARY signal when set; heartbeat
            # is the fallback ONLY when lease_until is NULL (legacy /
            # pre-migration rows). Mixing the two would let a coincidentally
            # fresh heartbeat keep an expired-lease row alive — exactly
            # the failure mode that motivates the lease-as-explicit-expiry
            # design.
            now = self._now()

            if lease_until is not None:
                # Lease is the source of truth for this row. Re-check.
                try:
                    from datetime import datetime as _dt
                    lease_dt = _dt.fromisoformat(lease_until)
                    if lease_dt.tzinfo is None:
                        lease_dt = lease_dt.replace(tzinfo=UTC)
                    if lease_dt > now:
                        continue  # lease still valid — leave it alone
                except (ValueError, TypeError):
                    pass  # malformed lease — treat as zombie
            else:
                # Legacy fallback path: only re-check heartbeat when no
                # lease was ever set (NULL lease_until).
                if last_heartbeat is not None:
                    try:
                        from datetime import datetime as _dt
                        hb_dt = _dt.fromisoformat(last_heartbeat)
                        if hb_dt.tzinfo is None:
                            hb_dt = hb_dt.replace(tzinfo=UTC)
                        age = (now - hb_dt).total_seconds()
                        if age < self._zombie_stale_threshold_seconds:
                            continue  # got a fresh ping — leave it alone
                    except (ValueError, TypeError):
                        pass  # malformed heartbeat — treat as zombie

            if max_attempts > 0 and attempts >= max_attempts:
                # Exhausted — dead-letter via COMPARE-AND-SWAP. The
                # ``WHERE id = ? AND status = 'running'`` clause is
                # load-bearing under concurrent invocation: two writers
                # calling reclaim_zombies simultaneously must not
                # double-process the same row. The first writer's
                # UPDATE flips status from 'running' → 'dead_letter';
                # the second writer's matching UPDATE sees rowcount=0
                # (the row is no longer 'running') and we don't
                # increment our counter. Caught by the Phase 1 stress
                # test ``test_concurrent_reclaim_does_not_double_purge``.
                cursor = await self._db.execute(
                    """UPDATE work_queue
                       SET status = 'dead_letter',
                           error = COALESCE(error, '') || ' [reclaimed_zombie]',
                           updated_at = ?, last_heartbeat_at = NULL,
                           lease_until = NULL
                       WHERE id = ? AND status = 'running'""",
                    (now.isoformat(), job_id),
                )
                row_changed = cursor.rowcount
                await cursor.close()
                if row_changed > 0:
                    dead_lettered += 1
                    if self._heartbeat:
                        try:
                            await self._heartbeat.record_pulse(
                                "error",
                                f"Work queue: {job_type} (id={job_id}) zombie reclaimed → "
                                f"dead-letter (attempts={attempts}/{max_attempts})",
                            )
                        except Exception:
                            pass
            else:
                # Retry via COMPARE-AND-SWAP — flip back to pending so
                # the next cycle picks it up. Clear BOTH legacy heartbeat
                # marker AND new lease so a subsequent reclaim doesn't
                # see the row as still owned. The ``status = 'running'``
                # filter prevents double-counting under concurrent
                # invocation; see the dead-letter branch above for
                # the full rationale.
                cursor = await self._db.execute(
                    """UPDATE work_queue
                       SET status = 'pending',
                           error = COALESCE(error, '') || ' [reclaimed_zombie]',
                           next_retry = ?, updated_at = ?, last_heartbeat_at = NULL,
                           lease_until = NULL
                       WHERE id = ? AND status = 'running'""",
                    (now.isoformat(), now.isoformat(), job_id),
                )
                row_changed = cursor.rowcount
                await cursor.close()
                if row_changed > 0:
                    reclaimed += 1

        await self._db.commit()

        if reclaimed or dead_lettered:
            # Demoted from WARNING → INFO: routine reclaim of orphaned
            # rows is the expected recovery path (prior process died
            # without cleanup), not a failure surface. WARNING reserved
            # for the case where rows actually hit max_attempts and
            # landed in dead_letter — that's the real "user should look".
            if dead_lettered:
                log.warning(
                    "Work queue: zombie reclaim swept %d row(s) — %d retried, %d dead-lettered",
                    scanned, reclaimed, dead_lettered,
                )
            else:
                log.info(
                    "Work queue: zombie reclaim swept %d row(s) — %d retried",
                    scanned, reclaimed,
                )
            # Wake the processor so reclaimed rows get picked up promptly
            self._drain_event.set()
            self._wake_lanes()

        return {
            "scanned": scanned,
            "reclaimed": reclaimed,
            "dead_lettered": dead_lettered,
        }

    async def _execute_job(
        self,
        job_id: int,
        job_type: str,
        payload: dict,
        handler: Any,
        attempts: int,
        max_attempts: int,
    ) -> None:
        """Execute a single job with error handling and retry scheduling.

        Phase 2 addition (2026-04-30): stamps ``last_heartbeat_at`` and
        ``worker_pid`` at job-start, then spawns a background task that
        re-stamps ``last_heartbeat_at`` every ``_heartbeat_interval_seconds``
        until the job completes. A worker that dies mid-execution leaves a
        stale heartbeat — the next ``reclaim_zombies`` sweep finds the row
        and either retries it (attempt counter < max) or moves it to
        dead-letter. No more zombie ``state='running'`` rows that lie about
        live work.
        """
        now_dt = self._now()
        now = now_dt.isoformat()

        # Mark as running + stamp heartbeat + worker_pid + lease.
        # P2 Phase 1 sub-piece 2 (2026-05-05): also stamps the new
        # ``worker_id`` (composite identity matching ProcessRegistry)
        # and ``lease_until`` (explicit wall-clock expiry).
        # ``last_heartbeat_at`` + ``worker_pid`` are kept populated for
        # backward compat with the Phase 2 reclaim-by-heartbeat path
        # so a partial migration doesn't strand any row.
        #
        # P3.A (2026-05-19) — CAS-on-claim. The WHERE clause requires the
        # row to STILL be in a claimable state (``pending`` or ``failed``)
        # before this worker stamps itself as the owner. With ONE drainer
        # per vault (Phase 2 invariant via ``should_dispatch_jobs``) this
        # is a no-op — the SELECT in ``_process_batch`` is the only source
        # of rows and no concurrent claim exists.  With TWO+ drainers
        # (Phase 3 multi-worker scaling), the second drainer's UPDATE
        # matches zero rows (``cursor.rowcount == 0``); we return cleanly
        # without spawning the heartbeat task or running the handler.
        # The race-loser path NEVER raises and NEVER touches the row that
        # the winner is now executing.  Locked by
        # ``tests/unit/automation/test_work_queue_cas.py``.
        #
        # ``attempts`` is INCREMENTED IN SQL, never written from the
        # caller's snapshot (2026-09-15). Two drainers SELECT overlapping
        # batches, then work through them one row at a time; by the time
        # drainer B reaches a row, drainer A may have claimed it, run it,
        # and had it requeued (a completion write that hit a lock, or a
        # lease reclaim) with attempts=1 — and B's snapshot still says 0.
        # ``attempts = <snapshot + 1>`` then wrote 1 over 1: a real second
        # claim the counter never recorded, so the row read "ran twice on
        # one claim" (the perf job, 2026-09-15). The same stale batch must
        # also honour the row's backoff — the ``next_retry`` clause is the
        # batch SELECT's own readiness predicate, so a claim from an old
        # snapshot can never jump a retry delay a newer state imposed.
        lease_until = (
            now_dt + timedelta(seconds=self._lease_duration_seconds)
        ).isoformat()
        async with self._db.execute(
            """UPDATE work_queue SET status = 'running', started_at = ?,
               attempts = attempts + 1,
               updated_at = ?, last_heartbeat_at = ?, worker_pid = ?,
               worker_id = ?, lease_until = ?
               WHERE id = ? AND status IN ('pending', 'failed')
                 AND (next_retry IS NULL OR next_retry <= ?)""",
            (now, now, now, self._worker_pid,
             self._worker_id, lease_until, job_id, now),
        ) as cursor:
            claimed = cursor.rowcount == 1
        await self._db.commit()

        if not claimed:
            # CAS miss — another drainer (or the reclaim path) won the
            # race for this row, or the row is inside a backoff a newer
            # state imposed.  Don't spawn heartbeat, don't run handler,
            # don't touch the row.  Caller's loop continues.
            # Telemetry: log at debug so the race shows up in forensics
            # without spamming production logs.
            log.debug(
                "Work queue: CAS claim miss for id=%d type=%s (race lost)",
                job_id,
                job_type,
            )
            return

        # The TRUE attempt number — the one the row holds after the
        # atomic increment — drives the dead-letter check, the backoff
        # index and every log line below. The snapshot the caller passed
        # is only ever a hint.
        async with self._db.execute(
            "SELECT attempts FROM work_queue WHERE id = ?", (job_id,),
        ) as cursor:
            claimed_row = await cursor.fetchone()
        attempts = int(claimed_row[0]) if claimed_row and claimed_row[0] is not None else attempts + 1

        # Spawn the heartbeat ping task. It re-stamps last_heartbeat_at
        # every N seconds so the reclaim sweep can distinguish "running"
        # from "running but worker died." Cancelled in the finally block.
        heartbeat_task = asyncio.create_task(self._ping_heartbeat_loop(job_id))

        try:
            # Phase 7a (2026-04-30) — per-job hard wall clock. The handler
            # may have its own timeout (e.g. agent_dispatch.AgentIngestDispatcher
            # has 600s) but we enforce a strictly-larger ceiling at the queue
            # level so a non-cooperative await CANNOT hold the worker
            # indefinitely. After this fires, the queue moves on; the row
            # is rescheduled like any other failure (retry with backoff,
            # then dead-letter). Hostage scenarios bounded.
            result = await asyncio.wait_for(
                handler(payload),
                timeout=self._handler_wall_clocks.get(
                    job_type, self._handler_wall_clock_seconds
                ),
            )
            result_json = json.dumps(result) if result else None

            # Success — clear heartbeat + lease markers (terminal rows
            # don't need either; clearing the lease is what tells future
            # reclaim sweeps "this row is done, not abandoned").
            completed_at = self._now().isoformat()
            await self._db.execute(
                """UPDATE work_queue
                   SET status = 'completed', completed_at = ?, result = ?, error = NULL,
                       updated_at = ?, last_heartbeat_at = NULL, lease_until = NULL
                   WHERE id = ?""",
                (completed_at, result_json, completed_at, job_id),
            )
            await self._db.commit()
            log.info("Work queue: completed %s (id=%d, attempts=%d)", job_type, job_id, attempts)
            # Phase 2 of the process split: wake any HTTP routes
            # blocked in ``await_job(job_id)`` waiting on this row.
            self._signal_job_terminal(job_id)

        except Exception as exc:
            gave_up = exc if isinstance(exc, JobFailed) else None
            error_msg = str(exc) if gave_up else f"{type(exc).__name__}: {exc}"
            log.warning(
                "Work queue: %s failed (id=%d, attempt=%d): %s",
                job_type, job_id, attempts, error_msg,
            )

            if gave_up:
                await self._db.execute(
                    """UPDATE work_queue
                       SET status = 'dead_letter', error = ?, result = ?, updated_at = ?,
                           last_heartbeat_at = NULL, lease_until = NULL
                       WHERE id = ?""",
                    (error_msg, json.dumps(gave_up.report), self._now().isoformat(), job_id),
                )
                await self._db.commit()
                self._signal_job_terminal(job_id)
                return

            # Check if we should give up (only if max_attempts > 0)
            if max_attempts > 0 and attempts >= max_attempts:
                await self._db.execute(
                    """UPDATE work_queue
                       SET status = 'dead_letter', error = ?, updated_at = ?,
                           last_heartbeat_at = NULL, lease_until = NULL
                       WHERE id = ?""",
                    (error_msg, self._now().isoformat(), job_id),
                )
                await self._db.commit()
                log.error("Work queue: %s exhausted max attempts (id=%d) — moved to dead letter", job_type, job_id)
                # Phase 2 of the process split: dead_letter is a
                # terminal state too — wake any ``await_job`` waiters.
                self._signal_job_terminal(job_id)
                if self._heartbeat:
                    await self._heartbeat.record_pulse(
                        "error",
                        f"Work queue: {job_type} failed after {attempts} attempts: {error_msg[:200]}",
                    )
                return

            # A rejection of THIS request (context window, content policy)
            # cannot succeed on the next attempt, and it does not mean the
            # provider is down. Dead-letter it and leave every other job
            # running. Provider-wide rejections (invalid key, credit, quota,
            # the configured model) still pause the queue below and retry
            # when a probe succeeds.
            from agntspace.llm.base import LLMError
            if (
                isinstance(exc, LLMError)
                and not exc.retryable
                and not exc.provider_wide
            ):
                await self._db.execute(
                    """UPDATE work_queue
                       SET status = 'dead_letter', error = ?, updated_at = ?,
                           last_heartbeat_at = NULL, lease_until = NULL
                       WHERE id = ?""",
                    (error_msg, self._now().isoformat(), job_id),
                )
                await self._db.commit()
                log.warning(
                    "Work queue: %s will not be retried — the provider rejected "
                    "this request (id=%d): %s",
                    job_type, job_id, error_msg[:200],
                )
                self._signal_job_terminal(job_id)
                return

            # Schedule retry with exponential backoff
            delay_idx = min(attempts - 1, len(_RETRY_DELAYS) - 1)
            delay = _RETRY_DELAYS[delay_idx]
            next_retry = (self._now() + timedelta(seconds=delay)).isoformat()

            await self._db.execute(
                """UPDATE work_queue
                   SET status = 'failed', error = ?, next_retry = ?, updated_at = ?,
                       last_heartbeat_at = NULL, lease_until = NULL
                   WHERE id = ?""",
                (error_msg, next_retry, self._now().isoformat(), job_id),
            )
            await self._db.commit()
            log.info(
                "Work queue: %s scheduled for retry in %ds (id=%d, attempt=%d)",
                job_type, delay, job_id, attempts,
            )

            # Provider-wide LLM failures pause the drain until a probe succeeds.
            if isinstance(exc, LLMError) and not exc.retryable:
                self._llm_healthy = False
                log.warning("Work queue: LLM marked unhealthy — %s", error_msg[:100])
                if self._heartbeat:
                    await self._heartbeat.record_pulse(
                        "error",
                        f"LLM unavailable ({self._active_model}): {error_msg[:200]}. "
                        f"Queued work will retry when service is restored.",
                    )
        finally:
            # Always cancel + drain the heartbeat task. Without this the
            # heartbeat keeps pinging a row in 'completed' or 'failed'
            # state, which is harmless but noisy.
            heartbeat_task.cancel()
            try:
                await heartbeat_task
            except (asyncio.CancelledError, BaseException):  # noqa: BLE001
                pass

    # ── Helpers ──

    @staticmethod
    def _describe_job(job_type: str, payload: dict) -> str:
        """Human-readable job description for notifications."""
        slug = payload.get("slug", "")
        if job_type == "ingest":
            return f"ingest files in KB '{slug}'"
        if job_type == "compile":
            return f"compile wiki for KB '{slug}'"
        if job_type == "reflect":
            return f"reflect on KB '{slug}'"
        if job_type == "research":
            return f"research '{payload.get('query', '')}' in '{payload.get('topic', '')}'"
        if job_type == "lint":
            return f"lint KB '{slug}'"
        if job_type == "wiki_job":
            return f"full wiki pipeline for KB '{slug}'"
        if job_type == "media_transcribe":
            return f"transcribe media URL {payload.get('url', '')}"
        if job_type == "media_derive":
            return f"derive {payload.get('kind', '')} for {payload.get('filename', '')}"
        if job_type == "memory_daily":
            return "daily memory consolidation"
        if job_type == "memory_compact":
            return f"compact memory layer '{payload.get('layer', '')}'"
        if job_type == "outlook_import":
            return f"import Outlook emails tagged '{payload.get('category', '')}'"
        return f"{job_type}: {json.dumps(payload)[:100]}"
