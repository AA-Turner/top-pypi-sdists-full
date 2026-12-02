"""Persistent cron scheduler — disk-backed jobs that survive restarts.

Jobs are stored in SQLite. The scheduler checks every minute for due jobs,
executes them, and records the result. Supports cron expressions (via croniter)
and simple interval-based schedules.

Jobs can deliver output to:
- Agent observations (default)
- A specific channel (Telegram, Discord, etc.)
- A webhook URL
"""

from __future__ import annotations

import asyncio
import inspect
import json
import logging
from datetime import UTC, datetime, timedelta, tzinfo
from typing import TYPE_CHECKING, Any

import aiosqlite

if TYPE_CHECKING:
    from agntspace.automation.heartbeat import Heartbeat
    from agntspace.journal.service import JournalService

log = logging.getLogger(__name__)


# Per-handler hard timeout. A handler that hasn't returned within this
# duration is force-cancelled. The cron tick loop is SEQUENTIAL — one
# stuck handler blocks every other due job — so an unbounded handler
# wait is a structural availability bug, not just a stylistic concern.
#
# Default 1 hour is generous for any legitimate cron handler. The
# heaviest known handler (news-watcher) takes 8-15 min on success;
# 60 min covers worst-case scrape + LLM retry + slow network. Anything
# longer is genuinely stuck and the queue health matters more than
# the hung run completing.
#
# arch:deterministic — engine substrate, tunable via CronScheduler
# constructor or skill YAML override per Rule 12.
_DEFAULT_HANDLER_TIMEOUT_SECONDS: int = 3600  # 1 hour

# Stale-run reclaim threshold. cron_history rows in 'running' state
# older than this are presumed dead (server crashed mid-handler, or
# the handler genuinely overran far past the timeout cap). Set 2× the
# handler timeout — anything in this window is unambiguously orphaned.
#
# arch:deterministic — engine substrate.
_DEFAULT_RECLAIM_THRESHOLD_SECONDS: int = 7200  # arch:deterministic — 2h staleness floor; same-shape primitive as work_queue zombie reclaim


def _human_seconds(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    if seconds < 90:
        return f"{int(seconds)} s"
    if seconds < 3600:
        return f"{int(seconds // 60)} min"
    if seconds < 86400:
        return f"{seconds / 3600:.1f} h"
    return f"{seconds / 86400:.1f} days"


def cron_caller(job_name: str) -> str:
    """The cost-log caller of a cron job's runs. Each run's correlation id is
    ``cron-<job>-<hex>``, and the cost log keeps the part before the last
    hyphen as the caller, so a job's spend is the rows with this caller."""
    return f"cron-{job_name}"


class CronScheduler:
    """Persistent cron scheduler backed by SQLite."""

    def __init__(
        self,
        db: aiosqlite.Connection,
        journal: JournalService,
        heartbeat: Heartbeat | None = None,
        *,
        handler_timeout_seconds: int | None = None,
        reclaim_threshold_seconds: int | None = None,
    ) -> None:
        self._db = db
        self._journal = journal
        self._heartbeat = heartbeat
        self._handlers: dict[str, object] = {}
        # A3 (2026-09-02): ``deliver_to`` beyond observations. Injected by
        # main.py (deliver_to_user over the channel manager); None = the
        # engine records "not delivered" on the history row, never silence.
        self._deliverer: object | None = None
        self._cost_tracker: object | None = None
        # Per-handler skip_memory flag (Hermes-inspired, 2026-05-16 night).
        # When True, the cron tick wraps the handler in a scope that sets
        # the ``_skip_memory_var`` contextvar so MentionIndexer (and any
        # future episodic-memory consumer) short-circuits for this run.
        # Background sweeps that already produce summary artifacts
        # (daily briefing, news watcher, evolution drift audit) should
        # not double-write hippocampal triples on every cron tick.
        self._skip_memory_flags: dict[str, bool] = {}
        self._task: asyncio.Task | None = None  # type: ignore[type-arg]
        self._running = False
        # B6 (2026-09-07): how many handlers are executing right now — the
        # keep-awake source for the scheduler process.
        self.in_flight = 0
        # B6: suspend/resume detection + the catch-up window (set_always_on).
        self._gap_detector: Any = None
        self._catch_up_window_seconds: float = 21600.0
        self._max_missed_slots: int = 1000
        self._activity: Any = None
        self._late_notes: dict[str, str] = {}
        # Per-handler force-cancel cap (see module docstring on
        # _DEFAULT_HANDLER_TIMEOUT_SECONDS for the rationale).
        self._handler_timeout_seconds = (
            handler_timeout_seconds
            if handler_timeout_seconds is not None
            else _DEFAULT_HANDLER_TIMEOUT_SECONDS
        )
        # Stale-row reclaim cutoff (see _DEFAULT_RECLAIM_THRESHOLD_SECONDS).
        self._reclaim_threshold_seconds = (
            reclaim_threshold_seconds
            if reclaim_threshold_seconds is not None
            else _DEFAULT_RECLAIM_THRESHOLD_SECONDS
        )

    async def init_schema(self) -> None:
        """Create cron tables if they don't exist."""
        await self._db.executescript("""
            CREATE TABLE IF NOT EXISTS cron_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                schedule TEXT NOT NULL,
                action TEXT NOT NULL,
                action_args TEXT NOT NULL DEFAULT '{}',
                enabled INTEGER NOT NULL DEFAULT 1,
                last_run TEXT,
                next_run TEXT,
                last_result TEXT,
                created_at TEXT NOT NULL,
                deliver_to TEXT DEFAULT 'observations'
            );

            CREATE TABLE IF NOT EXISTS cron_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_name TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                status TEXT NOT NULL DEFAULT 'running',
                result TEXT
            );

            -- B6 (2026-09-07): runs the engine had to BLOCK after a gap (the
            -- computer was asleep or off past the catch-up window). Read by
            -- the routine-blocked-offline detector; `seen` = acknowledged.
            CREATE TABLE IF NOT EXISTS blocked_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_name TEXT NOT NULL,
                schedule TEXT,
                scheduled_for TEXT NOT NULL,
                detected_at TEXT NOT NULL,
                gap_kind TEXT NOT NULL DEFAULT 'off',
                gap_seconds REAL NOT NULL DEFAULT 0,
                missed_slots INTEGER NOT NULL DEFAULT 1,
                seen INTEGER NOT NULL DEFAULT 0
            );
        """)
        # What a run cost (2026-10-31): added to databases made before.
        cursor = await self._db.execute("PRAGMA table_info(cron_history)")
        have = {row[1] for row in await cursor.fetchall()}
        for column, ddl in (("cost_usd", "REAL"), ("input_tokens", "INTEGER"), ("output_tokens", "INTEGER")):
            if column not in have:
                await self._db.execute(f"ALTER TABLE cron_history ADD COLUMN {column} {ddl}")
        await self._db.commit()

    async def add_job(
        self,
        name: str,
        schedule: str,
        action: str,
        action_args: dict | None = None,
        deliver_to: str = "observations",
    ) -> dict:
        """Add or update a cron job.

        Args:
            name: Unique job identifier
            schedule: Cron expression (e.g., '0 7 * * *') or interval ('every 15m', 'every 2h')
            action: Action type ('briefing', 'eod', 'memory', 'reflection', 'custom')
            action_args: Optional arguments for the action
            deliver_to: Where to deliver output ('observations', 'channel:telegram', 'webhook:url')
        """
        now = datetime.now(UTC).isoformat()
        next_run = self._compute_next_run(schedule, now)

        await self._db.execute(
            """INSERT INTO cron_jobs (name, schedule, action, action_args, enabled, next_run, created_at, deliver_to)
               VALUES (?, ?, ?, ?, 1, ?, ?, ?)
               ON CONFLICT(name) DO UPDATE SET
                 schedule=excluded.schedule, action=excluded.action,
                 action_args=excluded.action_args,
                 -- D4: preserve the EXISTING next_run when the schedule is
                 -- unchanged (jobs are re-registered on every boot). Overwriting
                 -- it pushed a past-due slot into the future → a machine that was
                 -- off over a scheduled run silently skipped it, never catching up.
                 -- Recompute only when the schedule string actually changed.
                 next_run=CASE WHEN cron_jobs.schedule = excluded.schedule
                               THEN cron_jobs.next_run ELSE excluded.next_run END,
                 deliver_to=excluded.deliver_to, enabled=1""",
            (name, schedule, action, json.dumps(action_args or {}), next_run, now, deliver_to),
        )
        await self._db.commit()
        log.info("Cron job added/updated: %s (%s) → next: %s", name, schedule, next_run)
        return {"name": name, "schedule": schedule, "next_run": next_run}

    async def remove_job(self, name: str) -> bool:
        """Remove a cron job."""
        cursor = await self._db.execute("DELETE FROM cron_jobs WHERE name = ?", (name,))
        await self._db.commit()
        removed = cursor.rowcount > 0
        if removed:
            log.info("Cron job removed: %s", name)
        return removed

    async def enable_job(self, name: str, enabled: bool = True) -> None:
        """Enable or disable a cron job."""
        await self._db.execute(
            "UPDATE cron_jobs SET enabled = ? WHERE name = ?",
            (1 if enabled else 0, name),
        )
        await self._db.commit()

    async def list_jobs(self) -> list[dict]:
        """List all cron jobs."""
        cursor = await self._db.execute(
            "SELECT name, schedule, action, enabled, last_run, next_run, deliver_to, action_args, last_result "
            "FROM cron_jobs ORDER BY name"
        )
        rows = await cursor.fetchall()
        return [
            {
                "name": row[0],
                "schedule": row[1],
                "action": row[2],
                "enabled": bool(row[3]),
                "last_run": row[4],
                "next_run": row[5],
                "deliver_to": row[6],
                # A3: the routine views read agent_key / task / label from here.
                "action_args": self._parse_args(row[7]),
                "last_result": row[8],
            }
            for row in rows
        ]

    @staticmethod
    def _parse_args(raw: object) -> dict:
        if isinstance(raw, dict):
            return raw
        try:
            parsed = json.loads(raw) if raw else {}
        except (TypeError, ValueError):
            return {}
        return parsed if isinstance(parsed, dict) else {}

    async def get_history(self, job_name: str | None = None, limit: int = 20) -> list[dict]:
        """Get execution history."""
        columns = "job_name, started_at, finished_at, status, result, cost_usd, input_tokens, output_tokens"
        if job_name:
            cursor = await self._db.execute(
                f"SELECT {columns} FROM cron_history WHERE job_name = ? ORDER BY started_at DESC LIMIT ?",
                (job_name, limit),
            )
        else:
            cursor = await self._db.execute(
                f"SELECT {columns} FROM cron_history ORDER BY started_at DESC LIMIT ?",
                (limit,),
            )
        rows = await cursor.fetchall()
        # cost_usd is None for a run made before costs were recorded, or one
        # whose cost could not be read: unknown, never shown as zero.
        return [
            {"job_name": r[0], "started_at": r[1], "finished_at": r[2], "status": r[3], "result": r[4],
             "cost_usd": r[5], "input_tokens": r[6], "output_tokens": r[7]}
            for r in rows
        ]

    async def history_between(self, start: str, end: str) -> list[dict]:
        """Every history row that started in ``[start, end)``, oldest first —
        complete, not a page: the routines-today view counts from it
        (Rule 20). ``start``/``end`` are UTC ISO strings, the form the engine
        writes."""
        cursor = await self._db.execute(
            "SELECT job_name, started_at, finished_at, status, result FROM cron_history "
            "WHERE started_at >= ? AND started_at < ? ORDER BY started_at",
            (start, end),
        )
        rows = await cursor.fetchall()
        return [
            {"job_name": r[0], "started_at": r[1], "finished_at": r[2], "status": r[3], "result": r[4]}
            for r in rows
        ]

    def set_cost_tracker(self, cost_tracker: object | None) -> None:
        """The CostTracker each run's spend is read from (its rows carry the
        run's correlation id, ``cron-<job>-<hex>``)."""
        self._cost_tracker = cost_tracker

    async def _run_cost(self, correlation_id: str) -> dict | None:
        tracker = self._cost_tracker
        if tracker is None:
            return None
        try:
            return await tracker.get_correlation_cost(correlation_id)
        except Exception:
            log.debug("cron run cost read failed for %s", correlation_id, exc_info=True)
            return None

    def set_deliverer(self, deliverer: object | None) -> None:
        """``async (target, message, job_name) -> {status, channel}`` used for
        ``deliver_to = channel:<name>`` (A3)."""
        self._deliverer = deliverer

    async def count_history(self, job_name: str) -> int:
        """True number of history rows for a job (Rule 20 — never len(slice))."""
        cursor = await self._db.execute(
            "SELECT COUNT(*) FROM cron_history WHERE job_name = ?", (job_name,),
        )
        row = await cursor.fetchone()
        return int(row[0]) if row else 0

    async def _post_webhook(self, url: str, payload: dict) -> bool:
        """``deliver_to = webhook:<url>`` (A3) — one JSON POST, 15 s cap."""
        try:
            import httpx

            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(url, json=payload)
            return 200 <= resp.status_code < 300
        except Exception:
            log.warning("cron webhook delivery failed: %s", url, exc_info=True)
            return False

    async def _deliver(self, name: str, deliver_to: str, result_text: str) -> str:
        """Deliver a successful result per ``deliver_to``. Returns a short
        note appended to the history row so a drop is visible (Rule 26):
        ``observations`` → journal; ``channel:<name>`` → the injected
        deliverer (channel_hint = <name>, empty = best available);
        ``webhook:<url>`` → JSON POST. Before A3 only observations was
        honoured and the other two silently discarded the output."""
        target = (deliver_to or "observations").strip()
        if target == "observations":
            self._journal.append_observation(f"Cron [{name}]: {result_text[:200]}")
            return ""
        if target.startswith("channel:"):
            if self._deliverer is None:
                log.warning("cron job %s: deliver_to=%s but no deliverer is wired", name, target)
                return " | not delivered: no channel deliverer wired"
            try:
                out = await self._deliverer(target, result_text, name)  # type: ignore[operator]
            except Exception:
                log.warning("cron job %s: channel delivery raised", name, exc_info=True)
                return " | not delivered: channel delivery failed"
            status = (out or {}).get("status") if isinstance(out, dict) else ""
            if status == "sent":
                return f" | delivered via {(out or {}).get('channel', '?')}"
            return f" | not delivered: {status or 'no channel'}"
        if target.startswith("webhook:"):
            url = target[len("webhook:"):].strip()
            ok = await self._post_webhook(url, {"job": name, "status": "success", "result": result_text})
            return " | delivered to webhook" if ok else " | not delivered: webhook failed"
        log.warning("cron job %s: unknown deliver_to %r", name, target)
        return f" | not delivered: unknown target {target}"

    def register_handler(
        self,
        action: str,
        handler: object,
        *,
        skip_memory: bool = False,
    ) -> None:
        """Register an action handler (callable or coroutine).

        Args:
            action: Action name jobs reference via ``action=``.
            handler: Sync or async callable. Receives ``**args`` from the
                job's ``action_args`` JSON.
            skip_memory: When True, cron-fired executions of this handler
                short-circuit episodic-memory writers (``MentionIndexer``
                today; future hippocampal consumers via the same
                ``_skip_memory_var`` contextvar). Default False = legacy
                behavior. Set True for background sweeps that already
                produce summary artifacts (daily briefing, news watcher,
                evolution drift audit) — those handlers are ONE logical
                event each, not one event-per-mention-found, and routing
                through the mention indexer pollutes the hippocampal
                layer with cron-tick noise. Hermes-inspired re-implementation
                (2026-05-16 night).

        2026-05-09: warns on silent override. Multiple handlers registering
        the same action name = the last registration wins with no signal
        to the operator. Mirrors the warning shape on Registry.register_tool
        and WorkQueue.register_handler — same architectural class.
        """
        if action in self._handlers and self._handlers[action] is not handler:
            log.warning(
                "cron handler registration collision: action '%s' already had a handler; "
                "second registration replaces it silently from the agent's perspective. "
                "Consider distinct action names if both should coexist.",
                action,
            )
        self._handlers[action] = handler
        self._skip_memory_flags[action] = bool(skip_memory)

    def handler_skips_memory(self, action: str) -> bool:
        """Return True iff the handler was registered with skip_memory=True.

        Read by ``check_and_run`` to decide whether to wrap the handler
        execution in a ``set_skip_memory(True)`` scope. Returns False for
        unknown actions (the un-wrapped legacy path is the safe default).
        """
        return self._skip_memory_flags.get(action, False)

    def start(self) -> None:
        """Start the cron check loop (runs every 60 seconds)."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())
        log.debug("Cron scheduler started")

    def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None

    async def check_and_run(self) -> list[str]:
        """Check for due jobs and execute them. Returns list of jobs run.

        Each job runs inside a ``cron-<name>-*`` correlation scope
        (Rule #17 Tier B) so its handler's activity events, decisions,
        and vault writes share one causal chain visible in /decisions.
        """
        now = datetime.now(UTC).isoformat()
        cursor = await self._db.execute(
            "SELECT name, action, action_args, schedule, deliver_to, next_run FROM cron_jobs "
            "WHERE enabled = 1 AND next_run <= ?",
            (now,),
        )
        due_jobs = await cursor.fetchall()
        executed = []

        for name, action, args_json, schedule, deliver_to, due_at in due_jobs:
            # Claim BEFORE running. Selection alone is not admission: two
            # schedulers alive at once (a crash-respawn that outlived its
            # launcher, a singleton `start` beside a multiplexed `start-all` —
            # they hold DIFFERENT lock files and exclude each other not at all)
            # both select this row and both run it. Since A3 a cron row can be
            # a ROUTINE, so a duplicate fire is a duplicate ACTION: a message
            # sent twice, a command run twice, a budget spent twice.
            if not await self._claim(name, due_at, schedule, now):
                continue
            await self._execute_one(
                name, action, args_json, schedule, deliver_to,
                advance_schedule=True,
            )
            executed.append(name)

        return executed

    async def _claim(
        self, name: str, due_at: str, schedule: str, now: str,
    ) -> bool:
        """Compare-and-swap this job's due time. True = we own this run.

        The CAS token is the ``next_run`` we just read: the first writer moves
        it forward, so every other scheduler's UPDATE matches zero rows and
        skips. One statement, atomic under SQLite's own locking, no schema
        change and no dependence on how many processes exist — the correct
        layer for this (Rule 15), because a lock check only answers "should I
        be running at all", never "did someone else already take this row".

        ``_execute_one`` still writes ``next_run`` from ``finished`` when it
        returns, so the value a completed run leaves behind is exactly what it
        was before this existed. What changed: a run that dies with the process
        now waits for its next scheduled slot instead of re-firing on every
        tick — which ``reclaim_stale_runs`` already did for the history row.

        Fail-open: an unparseable schedule cannot be claimed, and refusing to
        run is worse than racing, so we run it and let ``_execute_one`` report.
        """
        try:
            claimed_next = self._compute_next_run(schedule, now)
        except Exception:
            log.warning(
                "Cron %s: schedule %r would not compute — running unclaimed",
                name, schedule, exc_info=True,
            )
            return True
        cursor = await self._db.execute(
            "UPDATE cron_jobs SET next_run = ? "
            "WHERE name = ? AND enabled = 1 AND next_run = ?",
            (claimed_next, name, due_at),
        )
        await self._db.commit()
        if (cursor.rowcount or 0) == 1:
            return True
        log.info(
            "Cron %s: due row already claimed elsewhere (next_run moved) — skipping",
            name,
        )
        return False

    async def _execute_one(
        self,
        name: str,
        action: str,
        args_json: str,
        schedule: str,
        deliver_to: str,
        *,
        advance_schedule: bool,
    ) -> tuple[str, str]:
        """One job, counted: ``in_flight`` is the keep-awake source for this
        process (B6) — the machine stays awake while a handler runs."""
        self.in_flight += 1
        try:
            return await self._execute_one_inner(name, action, args_json, schedule, deliver_to, advance_schedule=advance_schedule)
        finally:
            self.in_flight = max(0, self.in_flight - 1)

    async def _execute_one_inner(
        self,
        name: str,
        action: str,
        args_json: str,
        schedule: str,
        deliver_to: str,
        *,
        advance_schedule: bool,
    ) -> tuple[str, str]:
        """Execute ONE job with the full bookkeeping the tick loop does.

        Extracted from ``check_and_run`` (2026-08-21) so ``run_job_now``
        cannot drift from the scheduled path: correlation scope, history
        rows, the per-handler hard timeout (a stuck handler must never
        take the sequential tick loop offline), skip_memory hygiene,
        observation delivery and the heartbeat pulse are ONE code path.
        ``advance_schedule=False`` (manual runs) updates history +
        last_run/last_result but leaves ``next_run`` alone — a manual run
        must not postpone the regular cadence. Returns (status, result).
        """
        from agntspace.activity.decisions import (
            correlation_scope,
            new_correlation_id,
            reset_skip_memory,
            set_skip_memory,
        )

        run_correlation = new_correlation_id(cron_caller(name))
        with correlation_scope(run_correlation):
            args = json.loads(args_json)
            # Stable execution context for handlers that launch durable child work.
            # The keys are reserved for the scheduler and cannot be supplied by a
            # blueprint.  A routine can therefore derive an idempotency key from
            # the exact history row that owns the launch, while an ordinary
            # handler remains free to ignore them through ``**kwargs``.
            started = datetime.now(UTC).isoformat()
            if action == "routine_run":
                args["_cron_started_at"] = started
                args["_cron_correlation_id"] = run_correlation
                args["_cron_deliver_to"] = deliver_to
            log.info("Cron executing: %s (action: %s)", name, action)
            await self._db.execute(
                "INSERT INTO cron_history (job_name, started_at, status) VALUES (?, ?, 'running')",
                (name, started),
            )
            await self._db.commit()

            result_text = ""
            status = "success"
            # Bound before the handler runs: a timeout or an exception leaves it unset.
            result = None
            skip_memory_token = None
            if self.handler_skips_memory(action):
                skip_memory_token = set_skip_memory(True)
            try:
                handler = self._handlers.get(action)
                if handler:
                    # Python 3.14+ deprecated asyncio.iscoroutinefunction;
                    # inspect.iscoroutinefunction is the canonical
                    # replacement and works on every supported Python.
                    if inspect.iscoroutinefunction(handler):
                        result = await asyncio.wait_for(
                            handler(**args),
                            timeout=self._handler_timeout_seconds,
                        )
                    else:
                        result = handler(**args)
                    # A3: a handler may return a structured outcome —
                    # {cron_status: success|error|awaiting_user, summary} — so a
                    # run that parked for the user is neither a success nor an
                    # exception in the history.
                    if isinstance(result, dict) and result.get("cron_status"):
                        status = str(result.get("cron_status") or "success")
                        result_text = str(result.get("summary") or result.get("result") or status)
                    else:
                        result_text = str(result) if result else "ok"
                else:
                    result_text = f"No handler registered for action: {action}"
                    status = "error"
            except TimeoutError:
                result_text = (
                    f"handler timed out after {self._handler_timeout_seconds}s "
                    f"(force-cancelled by cron scheduler)"
                )
                status = "timeout"
                log.warning(
                    "Cron job timed out: %s (cap=%ds)",
                    name, self._handler_timeout_seconds,
                )
            except Exception as e:
                result_text = str(e)
                status = "error"
                log.exception("Cron job failed: %s", name)
            finally:
                # Always reset the skip_memory contextvar even on
                # timeout / exception so the next due job in this
                # tick sees a clean scope. A leaked True would
                # silently suppress memory writes app-wide.
                if skip_memory_token is not None:
                    reset_skip_memory(skip_memory_token)

            # B6: a run the gap detector let through late says so on its row.
            late_note = self._late_notes.pop(name, "")
            if late_note:
                result_text = f"{result_text} [{late_note}]" if result_text else f"[{late_note}]"
            finished = datetime.now(UTC).isoformat()
            # What this run cost: every LLM call it made carries its correlation id.
            spent = await self._run_cost(run_correlation)
            await self._db.execute(
                "UPDATE cron_history SET finished_at = ?, status = ?, result = ?, "
                "cost_usd = ?, input_tokens = ?, output_tokens = ? "
                "WHERE job_name = ? AND started_at = ?",
                (finished, status, result_text[:500],
                 spent["cost_usd"] if spent else None, spent["input_tokens"] if spent else None,
                 spent["output_tokens"] if spent else None, name, started),
            )

            if advance_schedule:
                next_run = self._compute_next_run(schedule, finished)
                await self._db.execute(
                    "UPDATE cron_jobs SET last_run = ?, next_run = ?, last_result = ? WHERE name = ?",
                    (finished, next_run, status, name),
                )
            else:
                await self._db.execute(
                    "UPDATE cron_jobs SET last_run = ?, last_result = ? WHERE name = ?",
                    (finished, status, name),
                )
            await self._db.commit()

            # A handler may hold its result back from delivery: a passive routine
            # whose run found nothing returns deliver=False (routine_notify).
            held_back = isinstance(result, dict) and result.get("deliver") is False
            if status == "success" and result_text and not held_back:
                note = await self._deliver(name, deliver_to, result_text)
                if note:
                    result_text = f"{result_text}{note}"
                    await self._db.execute(
                        "UPDATE cron_history SET result = ? WHERE job_name = ? AND started_at = ?",
                        (result_text[:500], name, started),
                    )
                    await self._db.commit()

            if self._heartbeat:
                await self._heartbeat.record_pulse(
                    "cron", f"{name}: {status}", status="deviation" if status == "error" else "normal"
                )

            return status, result_text

    async def run_job_now(self, name: str) -> dict:
        """Run ONE registered job immediately, regardless of its schedule.

        The ops/probe entry point (first user: the memory capture-funnel
        probe, 2026-08-21). Works on disabled jobs too — that is the point
        of a manual trigger. Same execution path, history rows and timeout
        as the tick loop; ``next_run`` is NOT advanced. Raises ``KeyError``
        for an unknown job name (route → 404).
        """
        cursor = await self._db.execute(
            "SELECT name, action, action_args, schedule, deliver_to FROM cron_jobs "
            "WHERE name = ?",
            (name,),
        )
        row = await cursor.fetchone()
        if row is None:
            raise KeyError(f"no cron job named {name!r}")
        job_name, action, args_json, schedule, deliver_to = row
        status, result_text = await self._execute_one(
            job_name, action, args_json, schedule, deliver_to,
            advance_schedule=False,
        )
        return {"name": job_name, "status": status, "result": result_text}

    async def reclaim_stale_runs(self) -> dict:
        """Sweep cron_history rows in 'running' state older than the
        reclaim threshold; mark them 'timeout' AND advance the matching
        cron_jobs.last_run/next_run so the job can fire again on its
        next scheduled boundary.

        This closes the architectural gap that produced the 2026-05-05
        Wolf-vault diagnosis: news-watcher cron handlers crashed/hung
        across server restarts, leaving cron_history rows stuck
        ``status='running'`` forever. cron_jobs.last_run/next_run never
        advanced (the only place those advance is on successful
        handler return), so the dashboard reported next_run hours in
        the past while the job was effectively dead.

        Mirrors WorkQueue.reclaim_zombies (Phase 2, 2026-04-30) but
        operates on the cron schema. Same CAS guard pattern from this
        session's stress test (2026-05-05) — both UPDATE branches
        include ``AND status='running'`` so two concurrent reclaim
        callers don't double-process the same row.

        Returns ``{"reclaimed": N, "jobs_advanced": K}``. Idempotent.
        Safe to call repeatedly (in fact called on every tick from
        ``_loop`` so a hung handler self-heals within ~60s of the
        threshold elapsing).
        """
        cutoff = (
            datetime.now(UTC)
            - timedelta(seconds=self._reclaim_threshold_seconds)
        ).isoformat()

        # Phase 1 — find stale running rows
        async with self._db.execute(
            "SELECT id, job_name, started_at FROM cron_history "
            "WHERE status = 'running' AND started_at < ?",
            (cutoff,),
        ) as cur:
            stale_rows = await cur.fetchall()

        if not stale_rows:
            return {"reclaimed": 0, "jobs_advanced": 0}

        now_iso = datetime.now(UTC).isoformat()
        reclaimed = 0
        # Track unique job_names that had any reclaim, so we can advance
        # their cron_jobs.last_run/next_run pointers in phase 3.
        affected_jobs: set[str] = set()

        # Phase 2 — flip stale rows to 'timeout' via CAS UPDATE.
        # The ``AND status = 'running'`` filter is load-bearing: two
        # concurrent reclaim callers must not double-count. A row that
        # the first caller has already flipped will see rowcount=0
        # for the second caller's UPDATE.
        for row_id, job_name, _started_at in stale_rows:
            cursor = await self._db.execute(
                "UPDATE cron_history SET finished_at = ?, status = 'timeout', "
                "result = COALESCE(result, '') || '[reclaimed_stale]' "
                "WHERE id = ? AND status = 'running'",
                (now_iso, row_id),
            )
            row_changed = cursor.rowcount
            await cursor.close()
            if row_changed > 0:
                reclaimed += 1
                affected_jobs.add(job_name)

        # Phase 3 — advance cron_jobs.last_run/next_run for each
        # job that had at least one reclaimed row. Without this,
        # cron_jobs.next_run stays in the past forever (because
        # next_run advancement happens only on the success/error
        # path of check_and_run, not on a reclaim).
        jobs_advanced = 0
        for job_name in affected_jobs:
            async with self._db.execute(
                "SELECT schedule FROM cron_jobs WHERE name = ?",
                (job_name,),
            ) as cur:
                row = await cur.fetchone()
            if row is None:
                # Cron job was removed since the run started (e.g. user
                # disabled the topic). Stale history entry is now
                # orphaned — that's fine, it's already marked timeout.
                continue
            schedule = row[0]
            try:
                next_run = self._compute_next_run(schedule, now_iso)
            except Exception:
                log.debug(
                    "Cron: failed to compute next_run for %s during reclaim",
                    job_name, exc_info=True,
                )
                continue
            cursor = await self._db.execute(
                "UPDATE cron_jobs SET last_run = ?, next_run = ?, "
                "last_result = 'timeout' WHERE name = ?",
                (now_iso, next_run, job_name),
            )
            if cursor.rowcount > 0:
                jobs_advanced += 1
            await cursor.close()

        await self._db.commit()

        if reclaimed > 0:
            log.warning(
                "Cron: reclaimed %d stale run(s) across %d job(s); "
                "next scheduled tick will pick them up",
                reclaimed, jobs_advanced,
            )

        return {"reclaimed": reclaimed, "jobs_advanced": jobs_advanced}


    # ── always-on (bots B6 half 1, 2026-09-07) ──────────────────────────
    def set_always_on(self, config: dict | None, *, gap_detector: Any = None, activity: Any = None) -> None:
        """Wire the suspend/resume detector, the catch-up window and the
        activity logger (strategy from ``_meta/always-on/config/always_on.yaml``)."""
        cfg = dict(config or {})
        catch_up = dict(cfg.get("catch_up") or {})
        self._catch_up_window_seconds = max(0.0, float(catch_up.get("window_seconds", 21600) or 21600))
        self._max_missed_slots = max(1, int(catch_up.get("max_missed_slots", 1000) or 1000))
        self._gap_detector = gap_detector
        self._activity = activity

    @property
    def catch_up_window_seconds(self) -> float:
        return self._catch_up_window_seconds

    def _missed_slots(self, schedule: str, from_iso: str, now_iso: str) -> int:
        """How many scheduled slots fell between a past-due ``next_run`` and now (capped)."""
        count = 0
        cursor = from_iso
        while count < self._max_missed_slots:
            count += 1
            try:
                cursor = self._compute_next_run(schedule, cursor)
            except Exception:  # noqa: BLE001
                break
            if cursor > now_iso:
                break
        return max(1, count)

    async def catch_up(self, gap: Any) -> dict[str, Any]:
        """After a gap (a loop that woke far later than planned, or a boot
        after downtime): every enabled job whose time passed either runs on
        the normal path — once, late, with a note on its row — when it is
        inside the catch-up window, or is BLOCKED: recorded in its history as
        ``blocked_offline``, kept in the ``blocked_runs`` ledger for the
        detector, and moved to its next slot. Never silently re-phased. One
        activity event per gap (Rule 13), high when something was blocked."""
        now_dt = datetime.now(UTC)
        now = now_dt.isoformat()
        kind = str(getattr(gap, "kind", "off") or "off")
        gap_seconds = float(getattr(gap, "seconds", 0.0) or 0.0)
        kind_text = "asleep" if kind == "suspend" else "off"
        cursor = await self._db.execute(
            "SELECT name, schedule, action_args, next_run FROM cron_jobs "
            "WHERE enabled = 1 AND next_run IS NOT NULL AND next_run <= ?",
            (now,),
        )
        rows = await cursor.fetchall()
        caught: list[dict[str, Any]] = []
        blocked: list[dict[str, Any]] = []
        for name, schedule, args_json, next_run in rows:
            try:
                due = datetime.fromisoformat(str(next_run))
            except (TypeError, ValueError):
                continue
            if due.tzinfo is None:
                due = due.replace(tzinfo=UTC)
            late = max(0.0, (now_dt - due).total_seconds())
            window = self._catch_up_window_seconds
            try:
                args = json.loads(args_json or "{}")
            except (TypeError, ValueError):
                args = {}
            override = args.get("catch_up_seconds") if isinstance(args, dict) else None
            if override is not None:
                try:
                    window = max(0.0, float(override))
                except (TypeError, ValueError):
                    pass
            if late <= window:
                self._late_notes[name] = f"ran {_human_seconds(late)} late — this computer was {kind_text}"
                caught.append({"job": name, "late_seconds": round(late)})
                continue
            missed = self._missed_slots(str(schedule), str(next_run), now)
            new_next = self._compute_next_run(str(schedule), now)
            note = (
                f"skipped: {missed} scheduled run(s) fell {_human_seconds(late)} behind while this computer was "
                f"{kind_text} — beyond the {_human_seconds(window)} catch-up window"
            )
            await self._db.execute(
                "INSERT INTO cron_history (job_name, started_at, finished_at, status, result) VALUES (?, ?, ?, 'blocked_offline', ?)",
                (name, now, now, note[:500]),
            )
            await self._db.execute(
                "INSERT INTO blocked_runs (job_name, schedule, scheduled_for, detected_at, gap_kind, gap_seconds, missed_slots, seen) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
                (name, schedule, next_run, now, kind, gap_seconds, missed),
            )
            await self._db.execute(
                "UPDATE cron_jobs SET next_run = ?, last_result = 'blocked_offline' WHERE name = ?",
                (new_next, name),
            )
            blocked.append({"job": name, "missed_slots": missed, "scheduled_for": next_run, "next_run": new_next})
        await self._db.commit()
        report = {"gap_seconds": round(gap_seconds, 1), "kind": kind, "caught_up": caught, "blocked": blocked}
        summary = (
            f"This computer was {kind_text} for {_human_seconds(gap_seconds)}: "
            f"{len(caught)} routine(s) catching up, {len(blocked)} blocked"
        )
        log.info("Cron gap: %s", summary)
        if self._activity is not None:
            try:
                self._activity.log("system", "resumed_after_gap", summary, report, importance="high" if blocked else "medium")
            except Exception:  # noqa: BLE001
                log.debug("resumed_after_gap event failed", exc_info=True)
        return report

    async def list_blocked_runs(self, *, since: str = "", unseen_only: bool = False) -> list[dict[str, Any]]:
        conds: list[str] = []
        params: list[Any] = []
        if since:
            conds.append("detected_at >= ?")
            params.append(since)
        if unseen_only:
            conds.append("seen = 0")
        where = (" WHERE " + " AND ".join(conds)) if conds else ""
        cursor = await self._db.execute(
            "SELECT job_name, schedule, scheduled_for, detected_at, gap_kind, gap_seconds, missed_slots, seen "
            f"FROM blocked_runs{where} ORDER BY detected_at DESC LIMIT 5000",
            params,
        )
        rows = await cursor.fetchall()
        keys = ("job_name", "schedule", "scheduled_for", "detected_at", "gap_kind", "gap_seconds", "missed_slots", "seen")
        return [dict(zip(keys, r, strict=False)) for r in rows]

    async def mark_blocked_seen(self, job_name: str) -> int:
        cursor = await self._db.execute("UPDATE blocked_runs SET seen = 1 WHERE job_name = ? AND seen = 0", (job_name,))
        await self._db.commit()
        return int(cursor.rowcount or 0)

    async def _loop(self) -> None:
        """Main cron loop — gap check, stale-run sweep, due jobs, every 60 seconds.

        B6: the gap detector notices a suspend (this loop woke far later
        than planned) or a boot after downtime (the tick stamp is old) and
        ``catch_up`` runs BEFORE due jobs are selected, so a run past the
        catch-up window is blocked instead of fired at the wrong hour."""
        detector = self._gap_detector
        if detector is not None:
            try:
                boot_gap = detector.boot_gap()
                if boot_gap is not None:
                    await self.catch_up(boot_gap)
            except Exception:
                log.exception("Cron boot gap check failed")
        while self._running:
            if detector is not None:
                try:
                    gap = detector.check()
                    if gap is not None:
                        await self.catch_up(gap)
                except asyncio.CancelledError:
                    break
                except Exception:
                    log.exception("Cron gap check failed")
            try:
                # Reclaim stale rows BEFORE selecting due jobs. A job
                # whose previous run timed out and got reclaimed sees
                # its next_run advance during the same tick, then
                # check_and_run picks it up on the NEXT scheduled
                # boundary (correct — we don't fire-immediately-after-
                # reclaim because that would dogpile a known-flaky job).
                await self.reclaim_stale_runs()
            except asyncio.CancelledError:
                break
            except Exception:
                log.exception("Cron reclaim error")

            try:
                executed = await self.check_and_run()
                if executed:
                    log.info("Cron cycle: executed %s", ", ".join(executed))
            except asyncio.CancelledError:
                break
            except Exception:
                log.exception("Cron loop error")
            if detector is not None:
                detector.before_sleep(60)
            await asyncio.sleep(60)

    @staticmethod
    def _compute_next_run(schedule: str, after: str, tz: tzinfo | None = None) -> str:
        """Compute the next run time from a schedule expression.

        Supports:
        - Cron expressions: '0 7 * * *' (requires croniter)
        - Intervals: 'every 15m', 'every 2h', 'every 1d'
        """
        from datetime import timedelta

        after_dt = datetime.fromisoformat(after.replace("Z", "+00:00"))
        if after_dt.tzinfo is None:
            after_dt = after_dt.replace(tzinfo=UTC)

        # Interval format: 'every Nm', 'every Nh', 'every Nd'.
        # Stays on the UTC clock deliberately: an interval is DURATION math,
        # and resolving it locally would make "every 24h" stretch or shrink to
        # 23/25h across a DST boundary. Only wall-clock schedules go local.
        if schedule.startswith("every "):
            part = schedule[6:].strip()
            unit = part[-1]
            amount = int(part[:-1])
            if unit == "m":
                delta = timedelta(minutes=amount)
            elif unit == "h":
                delta = timedelta(hours=amount)
            elif unit == "d":
                delta = timedelta(days=amount)
            else:
                delta = timedelta(minutes=amount)
            return (after_dt + delta).isoformat()

        # Cron expression — WALL-CLOCK semantics. "0 3 * * *" means 3 AM to the
        # user, not 3 AM UTC, so resolve against the local clock and convert the
        # resulting instant back to UTC for storage. Resolving in UTC (the
        # behaviour until 2026-07-15) silently moved every schedule off its
        # stated hour by the user's offset: the deep dream CLAUDE.md documents
        # as "daily 3 AM" fired at 05:00 in Stockholm, and "0 5 * * 0" (REM,
        # "Sun 5 AM") fired Saturday 22:00 in Los Angeles — wrong hour AND
        # wrong day. croniter carries the tzinfo of its start datetime through
        # get_next(), including across DST folds.
        # ``tz`` lets a caller that was handed a zone (Routines today) read the
        # slots in that zone; every other caller gets the user's timezone.
        from agntspace.infra.timezone import get_tz

        local_after = after_dt.astimezone(tz or get_tz())

        try:
            from croniter import croniter

            cron = croniter(schedule, local_after)
            return cron.get_next(datetime).astimezone(UTC).isoformat()
        except ImportError:
            # Fallback: basic cron parsing without croniter.
            # Handles: fixed values, "*", and "*/N" step syntax.
            parts = schedule.split()
            if len(parts) >= 2:
                minute_str = parts[0]
                hour_str = parts[1]

                def _parse_field(field: str, current: int, max_val: int) -> tuple[int, int | None]:
                    """Return (value, step) for a cron field."""
                    if field == "*":
                        return 0, None
                    if field.startswith("*/"):
                        step = int(field[2:])
                        # Next aligned value >= current
                        aligned = ((current // step) + 1) * step
                        if aligned >= max_val:
                            aligned = 0
                        return aligned, step
                    return int(field), None

                # Handle */N in hour field (e.g. "0 */6 * * *" = every 6 hours)
                if hour_str.startswith("*/"):
                    step = int(hour_str[2:])
                    minute = int(minute_str) if minute_str != "*" else 0
                    # Find next hour that's a multiple of step
                    next_hour = ((local_after.hour // step) + 1) * step
                    next_dt = local_after.replace(minute=minute, second=0, microsecond=0)
                    if next_hour >= 24:
                        # Roll to next day at hour 0
                        next_dt = next_dt.replace(hour=0) + timedelta(days=1)
                    else:
                        next_dt = next_dt.replace(hour=next_hour)
                    if next_dt <= local_after:
                        next_dt += timedelta(hours=step)
                    return next_dt.astimezone(UTC).isoformat()

                # Day-of-week support. The fallback previously ignored the 5th
                # field, so `0 5 * * 0` (weekly Sunday REM dream) silently ran
                # DAILY. Cron dow: 0/7=Sun, 1=Mon..6=Sat → Python weekday()
                # 0=Mon..6=Sun. Ranges/steps/names fall through to croniter.
                def _dow_days(field: str) -> set[int] | None:
                    if not field or field == "*":
                        return None
                    out: set[int] = set()
                    for tok in field.split(","):
                        tok = tok.strip()
                        if not tok.isdigit():
                            return None  # ranges/steps/names → croniter path owns it
                        out.add(((int(tok) % 7) - 1) % 7)
                    return out

                minute = int(minute_str) if minute_str != "*" else 0
                hour = int(hour_str) if hour_str != "*" else 0
                next_dt = local_after.replace(hour=hour, minute=minute, second=0, microsecond=0)
                if next_dt <= local_after:
                    next_dt += timedelta(days=1)
                dow = _dow_days(parts[4]) if len(parts) >= 5 else None
                if dow is not None:
                    for _ in range(7):
                        if next_dt.weekday() in dow:
                            break
                        next_dt += timedelta(days=1)
                # weekday() is read off the LOCAL datetime on purpose — the dow
                # field means the user's Sunday, not UTC's.
                return next_dt.astimezone(UTC).isoformat()
            # Default: 1 hour from now
            return (after_dt + timedelta(hours=1)).isoformat()
