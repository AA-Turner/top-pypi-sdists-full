"""Agent-run service — stores coding-agent run/step/log/worker events.

Pure bookkeeping on automation.db (the worker/scheduler coordination file,
alongside ``background_delegations``): no LLM call exists in this module
and none may be added — observability must cost nothing and keep working
when the model is down. The service owns its DDL (process_registry.py
pattern).

Write path: ``ingest(events)`` validates every event with
:func:`model.parse_event` first and applies the batch in one transaction, so
a malformed batch changes nothing and a client can retry it whole. Events are
idempotent by construction: run and step ids are chosen by the reporting
agent, terminal states are final, and a replayed ``run.finished`` is a no-op.

Read path reconciles lazily (the focus-session convention): a worker whose
heartbeat is older than ``WORKER_OFFLINE_AFTER_S`` reads as offline, and a
running run whose worker went quiet for ``RUN_LOST_AFTER_S`` is failed with
an explicit summary instead of showing a timer that ticks forever.

Accountability: a finished run emits one ``agent_run_finished`` activity
event (Rule 13), and the read-only ``agent_runs_summary`` tool lets the chat
agent answer "what are my coding agents doing?" from these rows instead of
guessing (Rule 25).
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import aiosqlite

from agntspace.agent_runs.gpu import clean_gpus, gpu_brief
from agntspace.agent_runs.model import (
    MAX_EVENTS_PER_BATCH,
    TERMINAL_RUN,
    Event,
    EventError,
    parse_event,
    run_accepts,
    run_is_cancellable,
    step_status_when_run_ends,
    worker_state,
)

log = logging.getLogger(__name__)

# arch:deterministic — liveness cutoffs for a heartbeat-driven worker list
WORKER_OFFLINE_AFTER_S = 90
# arch:deterministic — a running run on a silent worker is lost after this
RUN_LOST_AFTER_S = 600
# arch:deterministic — a running run with no event at all for this long is
# lost even while its worker heartbeats (its process died; the PC did not)
RUN_SILENT_AFTER_S = 3600
# arch:deterministic — storage bound per run; overflow is COUNTED, never silent
MAX_LOG_LINES_PER_RUN = 20000
# arch:deterministic — lines of log tail shown inline under an active run
LOG_TAIL_LINES = 12

_SCHEMA = """
CREATE TABLE IF NOT EXISTS agent_workers (
    id TEXT PRIMARY KEY,
    host TEXT NOT NULL DEFAULT '',
    label TEXT NOT NULL DEFAULT '',
    platform TEXT NOT NULL DEFAULT '',
    form TEXT NOT NULL DEFAULT '',
    cpu_percent REAL,
    memory_used_mb REAL,
    memory_total_mb REAL,
    load_avg REAL,
    gpus_json TEXT NOT NULL DEFAULT '[]',
    current_run_id TEXT NOT NULL DEFAULT '',
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_runs (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL DEFAULT '',
    agent TEXT NOT NULL DEFAULT '',
    repo TEXT NOT NULL DEFAULT '',
    branch TEXT NOT NULL DEFAULT '',
    started_by TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',
    worker_id TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'waiting',
    summary TEXT NOT NULL DEFAULT '',
    cancel_requested INTEGER NOT NULL DEFAULT 0,
    log_lines INTEGER NOT NULL DEFAULT 0,
    logs_dropped INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    started_at TEXT,
    finished_at TEXT,
    last_event_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_agent_runs_status ON agent_runs(status);
CREATE INDEX IF NOT EXISTS idx_agent_runs_finished ON agent_runs(finished_at);
CREATE TABLE IF NOT EXISTS agent_run_steps (
    run_id TEXT NOT NULL,
    step_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    name TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'running',
    summary TEXT NOT NULL DEFAULT '',
    started_at TEXT,
    finished_at TEXT,
    PRIMARY KEY (run_id, step_id)
);
CREATE TABLE IF NOT EXISTS agent_run_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    step_id TEXT NOT NULL DEFAULT '',
    ts TEXT NOT NULL,
    level TEXT NOT NULL DEFAULT 'info',
    line TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_agent_run_logs_run ON agent_run_logs(run_id, id);
"""


# The ``agent`` a locally run check reports itself as (``agntspace runs check``): a lint, type check or
# test run that failed on a developer's machine, before the change reached GitHub.
LOCAL_CHECK_AGENT = "local-check"
# arch:deterministic — an error line is cut here, as the panel cuts GitHub's (repeats.ERROR_CHARS)
_CHECK_ERROR_CHARS = 240


def _first_line(text: str | None) -> str:
    """The first non-empty line of a check's error text, cut for the panel."""
    return next((line.strip() for line in str(text or "").splitlines() if line.strip()), "")[:_CHECK_ERROR_CHARS]


def safe_title(run: dict) -> str:
    """A title that quotes no stored content: a background task's title is
    the first line of its task text, so it becomes the agent's name."""
    run_id = str(run.get("id") or "")
    if run_id.startswith("delegation-"):
        return f"Background task for {run.get('agent') or 'a subagent'}"
    return str(run.get("title") or run_id)


def redact_for_model(payload: dict, folder: str) -> dict:
    """``summary()`` or one run, for a cloud model while a folder is gated.

    AgntSpace's own runs (not cancellable from the page) lose their free
    text - run and step summaries, log lines, a background task's title -
    because it may quote a gated folder through any tool the run called.
    Runs reported by outside agents keep their text: it never came from
    the vault. The page and CLI are not a model and show everything.
    """
    note = (
        f"Text of AgntSpace's own runs is withheld: the '{folder}' folder is gated in the "
        "contract and the privacy mode is cloud. Statuses, steps and timings are shown. "
        "Do not guess what the withheld text said."
    )

    def scrub(run: dict) -> dict:
        if run_is_cancellable(str(run.get("id") or "")):
            return run
        out = {**run, "title": safe_title(run), "summary": "[withheld]" if run.get("summary") else ""}
        if "steps" in out:
            out["steps"] = [
                {**s, "summary": "[withheld]" if s.get("summary") else ""} if isinstance(s, dict) else s
                for s in out["steps"]
            ]
        return out

    result = dict(payload)
    for key in ("active", "recent"):
        if isinstance(result.get(key), list):
            result[key] = [scrub(r) for r in result[key]]
    if isinstance(result.get("run"), dict):
        own = not run_is_cancellable(str(result["run"].get("id") or ""))
        result["run"] = scrub(result["run"])
        if own and "logs" in result:
            result["logs"] = []
    result["withheld"] = note
    return result


class RunNotFoundError(LookupError):
    """No run with that id."""


class AgentRunService:
    """SQLite-backed store for coding-agent runs. All methods are async."""

    def __init__(
        self,
        db: aiosqlite.Connection,
        db_read: aiosqlite.Connection | None = None,
        activity_logger: object | None = None,
        now_fn: Callable[[], datetime] | None = None,
    ) -> None:
        self._db = db
        self._db_read = db_read if db_read is not None else db
        self._activity = activity_logger
        self._now = now_fn or (lambda: datetime.now(UTC))
        # One writer at a time inside this process: a batch is a read-modify-
        # write (next step seq, log count), so two interleaved batches for the
        # same run could otherwise both claim seq N.
        self._lock = asyncio.Lock()

    async def init_schema(self) -> None:
        await self._db.executescript(_SCHEMA)
        # A table made before the GPU readings (2026-12-21) gets the column.
        async with self._db.execute("PRAGMA table_info(agent_workers)") as cur:
            columns = {row[1] for row in await cur.fetchall()}
        if "gpus_json" not in columns:
            await self._db.execute("ALTER TABLE agent_workers ADD COLUMN gpus_json TEXT NOT NULL DEFAULT '[]'")
        if "form" not in columns:
            await self._db.execute("ALTER TABLE agent_workers ADD COLUMN form TEXT NOT NULL DEFAULT ''")
        await self._db.commit()

    def _iso(self) -> str:
        return self._now().astimezone(UTC).isoformat()

    # ------------------------------------------------------------------ write

    async def ingest(self, raw_events: list[Any]) -> dict:
        """Validate and apply a batch of events atomically.

        Returns ``{applied, results, cancel_requested}``: ``results`` lists
        the run id each run event resolved to (so a client that let the
        server mint an id learns it), and ``cancel_requested`` names every
        run touched by this batch that a person asked to cancel — the
        reporting agent's cue to stop and send ``run.finished cancelled``.
        """
        if not isinstance(raw_events, list):
            raise EventError("invalid_batch", "events must be a list")
        if len(raw_events) > MAX_EVENTS_PER_BATCH:
            raise EventError("batch_too_large", f"send at most {MAX_EVENTS_PER_BATCH} events per batch")
        parsed: list[Event] = []
        for index, raw in enumerate(raw_events):
            try:
                parsed.append(parse_event(raw))
            except EventError as exc:
                raise EventError(exc.code, f"event {index}: {exc}") from exc

        finished: list[dict] = []
        results: list[dict] = []
        touched: set[str] = set()
        async with self._lock:
            try:
                for event in parsed:
                    result = await self._apply(event, finished)
                    results.append(result)
                    if result.get("run_id"):
                        touched.add(result["run_id"])
                await self._db.commit()
            except BaseException:
                await self._db.rollback()
                raise
            cancel_requested = await self._cancel_flags(touched)

        for row in finished:
            self._log_finished(row)
        return {"applied": len(parsed), "results": results, "cancel_requested": cancel_requested}

    async def _apply(self, event: Event, finished: list[dict]) -> dict:
        now = self._iso()
        if event.type == "worker.heartbeat":
            await self._upsert_worker(event.worker_id, event.worker_meta, now)
            return {"type": event.type, "worker_id": event.worker_id}

        if event.type in ("run.queued", "run.started"):
            return await self._queue_or_start(event, now)

        run = await self._run_row(event.run_id)
        if run is None:
            raise EventError("unknown_run", f"run {event.run_id!r} was never queued or started")
        if event.worker_id and event.worker_id != run["worker_id"] and run_accepts(run["status"]):
            await self._db.execute("UPDATE agent_runs SET worker_id = ? WHERE id = ?", (event.worker_id, event.run_id))
            await self._touch_worker(event.worker_id, event.run_id, now)
        if not run_accepts(run["status"]):
            # Terminal runs are final: replays and late stragglers are ignored,
            # visibly, so a retried batch is harmless.
            return {"type": event.type, "run_id": event.run_id, "ignored": f"run already {run['status']}"}

        if event.type == "step.started":
            await self._start_step(event, run, now)
        elif event.type == "step.finished":
            await self._finish_step(event, now)
        elif event.type == "log":
            await self._append_logs(event, run, now)
        elif event.type == "run.finished":
            row = await self._finish_run(event.run_id, event.status, event.summary, now)
            if row is not None:
                finished.append(row)
        await self._db.execute("UPDATE agent_runs SET last_event_at = ? WHERE id = ?", (now, event.run_id))
        return {"type": event.type, "run_id": event.run_id}

    async def _upsert_worker(self, worker_id: str, meta: dict, now: str) -> None:
        # No GPU field (a worker from before the readings) keeps what is stored.
        gpus = meta.get("gpus")
        gpus_json = json.dumps(gpus) if isinstance(gpus, list) else None
        await self._db.execute(
            """INSERT INTO agent_workers
                   (id, host, label, platform, form, cpu_percent, memory_used_mb, memory_total_mb,
                    load_avg, gpus_json, first_seen_at, last_seen_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE(?, '[]'), ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                   host = COALESCE(NULLIF(excluded.host, ''), host),
                   label = COALESCE(NULLIF(excluded.label, ''), label),
                   platform = COALESCE(NULLIF(excluded.platform, ''), platform),
                   form = COALESCE(NULLIF(excluded.form, ''), form),
                   cpu_percent = excluded.cpu_percent,
                   memory_used_mb = excluded.memory_used_mb,
                   memory_total_mb = excluded.memory_total_mb,
                   load_avg = excluded.load_avg,
                   gpus_json = CASE WHEN ? IS NULL THEN gpus_json ELSE excluded.gpus_json END,
                   last_seen_at = excluded.last_seen_at""",
            (
                worker_id, meta.get("host") or "", meta.get("label") or "", meta.get("platform") or "", meta.get("form") or "",
                meta.get("cpu_percent"), meta.get("memory_used_mb"), meta.get("memory_total_mb"),
                meta.get("load_avg"), gpus_json, now, now, gpus_json,
            ),
        )

    async def _touch_worker(self, worker_id: str, run_id: str, now: str) -> None:
        """Any event from a worker proves it is alive and names its job."""
        await self._db.execute(
            """INSERT INTO agent_workers (id, current_run_id, first_seen_at, last_seen_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET current_run_id = excluded.current_run_id,
                                             last_seen_at = excluded.last_seen_at""",
            (worker_id, run_id, now, now),
        )

    async def _queue_or_start(self, event: Event, now: str) -> dict:
        run_id = event.run_id or f"run-{uuid.uuid4().hex[:12]}"
        run = await self._run_row(run_id)
        meta = event.run_meta
        if run is None:
            status = "running" if event.type == "run.started" else "waiting"
            await self._db.execute(
                """INSERT INTO agent_runs
                       (id, title, agent, repo, branch, started_by, url, worker_id, status,
                        created_at, started_at, last_event_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    run_id, meta.get("title") or run_id, meta.get("agent", ""), meta.get("repo", ""),
                    meta.get("branch", ""), meta.get("started_by", ""), meta.get("url", ""),
                    event.worker_id, status, now, now if status == "running" else None, now,
                ),
            )
        elif not run_accepts(run["status"]):
            return {"type": event.type, "run_id": run_id, "ignored": f"run already {run['status']}"}
        else:
            # Fill metadata the first event left blank; never blank out a value.
            sets = [f"{k} = ?" for k in meta]
            params: list[Any] = list(meta.values())
            if event.worker_id:
                sets.append("worker_id = ?")
                params.append(event.worker_id)
            if event.type == "run.started" and run["status"] == "waiting":
                sets += ["status = 'running'", "started_at = ?"]
                params.append(now)
            sets.append("last_event_at = ?")
            params.append(now)
            await self._db.execute(f"UPDATE agent_runs SET {', '.join(sets)} WHERE id = ?", (*params, run_id))  # noqa: S608 — column names come from the fixed _RUN_META_KEYS
        if event.worker_id and event.type == "run.started":
            await self._touch_worker(event.worker_id, run_id, now)
        return {"type": event.type, "run_id": run_id}

    async def _start_step(self, event: Event, run: aiosqlite.Row, now: str) -> None:
        if run["status"] == "waiting":
            await self._db.execute(
                "UPDATE agent_runs SET status = 'running', started_at = ? WHERE id = ?", (now, event.run_id)
            )
        async with self._db.execute(
            "SELECT status FROM agent_run_steps WHERE run_id = ? AND step_id = ?", (event.run_id, event.step_id)
        ) as cur:
            existing = await cur.fetchone()
        if existing is not None:
            return  # replay of a step that already exists — keep its state
        async with self._db.execute(
            "SELECT COALESCE(MAX(seq), 0) + 1 FROM agent_run_steps WHERE run_id = ?", (event.run_id,)
        ) as cur:
            seq = (await cur.fetchone())[0]
        await self._db.execute(
            """INSERT INTO agent_run_steps (run_id, step_id, seq, name, status, started_at)
               VALUES (?, ?, ?, ?, 'running', ?)""",
            (event.run_id, event.step_id, seq, event.name, now),
        )

    async def _finish_step(self, event: Event, now: str) -> None:
        async with self._db.execute(
            "SELECT status FROM agent_run_steps WHERE run_id = ? AND step_id = ?", (event.run_id, event.step_id)
        ) as cur:
            row = await cur.fetchone()
        if row is None:
            # A step reported only at its end (fast step, lost start event):
            # record it rather than reject — the outcome is what matters.
            async with self._db.execute(
                "SELECT COALESCE(MAX(seq), 0) + 1 FROM agent_run_steps WHERE run_id = ?", (event.run_id,)
            ) as cur:
                seq = (await cur.fetchone())[0]
            await self._db.execute(
                """INSERT INTO agent_run_steps (run_id, step_id, seq, name, status, summary, started_at, finished_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (event.run_id, event.step_id, seq, event.step_id, event.status, event.summary, now, now),
            )
            return
        if row["status"] in ("passed", "failed", "cancelled", "skipped"):
            return
        await self._db.execute(
            """UPDATE agent_run_steps SET status = ?, summary = ?, finished_at = ?
               WHERE run_id = ? AND step_id = ?""",
            (event.status, event.summary, now, event.run_id, event.step_id),
        )

    async def _append_logs(self, event: Event, run: aiosqlite.Row, now: str) -> None:
        room = max(0, MAX_LOG_LINES_PER_RUN - int(run["log_lines"]))
        keep = event.lines[:room]
        dropped = len(event.lines) - len(keep)
        if keep:
            await self._db.executemany(
                "INSERT INTO agent_run_logs (run_id, step_id, ts, level, line) VALUES (?, ?, ?, ?, ?)",
                [(event.run_id, event.step_id, now, event.level, line) for line in keep],
            )
        await self._db.execute(
            "UPDATE agent_runs SET log_lines = log_lines + ?, logs_dropped = logs_dropped + ? WHERE id = ?",
            (len(keep), dropped, event.run_id),
        )

    async def _finish_run(self, run_id: str, status: str, summary: str, now: str) -> dict | None:
        run = await self._run_row(run_id)
        if run is None or not run_accepts(run["status"]):
            return None
        async with self._db.execute(
            "SELECT step_id, status FROM agent_run_steps WHERE run_id = ?", (run_id,)
        ) as cur:
            steps = await cur.fetchall()
        for step in steps:
            new_status = step_status_when_run_ends(step["status"], status)
            if new_status != step["status"]:
                await self._db.execute(
                    "UPDATE agent_run_steps SET status = ?, finished_at = ? WHERE run_id = ? AND step_id = ?",
                    (new_status, now, run_id, step["step_id"]),
                )
        await self._db.execute(
            """UPDATE agent_runs SET status = ?, summary = CASE WHEN ? = '' THEN summary ELSE ? END,
                   finished_at = ?, started_at = COALESCE(started_at, ?), last_event_at = ?
               WHERE id = ?""",
            (status, summary, summary, now, now, now, run_id),
        )
        if run["worker_id"]:
            await self._db.execute(
                "UPDATE agent_workers SET current_run_id = '' WHERE id = ? AND current_run_id = ?",
                (run["worker_id"], run_id),
            )
        return {**dict(run), "status": status, "summary": summary or run["summary"], "finished_at": now}

    async def _cancel_flags(self, run_ids: set[str]) -> list[str]:
        if not run_ids:
            return []
        marks = ",".join("?" for _ in run_ids)
        async with self._db.execute(
            f"SELECT id FROM agent_runs WHERE cancel_requested = 1 AND status IN ('waiting', 'running') AND id IN ({marks})",  # noqa: S608 — placeholders only
            tuple(run_ids),
        ) as cur:
            return sorted(row["id"] for row in await cur.fetchall())

    async def request_cancel(self, run_id: str) -> dict:
        """A person asks to stop a run.

        A waiting run (no worker has picked it up) is cancelled at once. A
        running run gets ``cancel_requested``; its agent sees the flag in the
        reply to its next event batch and ends the run itself, so the steps'
        final states come from the agent that knows them. A running run whose
        worker is offline has nobody to ask, so it is cancelled here.
        """
        async with self._lock:
            run = await self._run_row(run_id)
            if run is None:
                raise RunNotFoundError(run_id)
            if not run_accepts(run["status"]):
                return await self._get_run_unlocked(run_id)
            if not run_is_cancellable(run_id):
                raise EventError(
                    "not_cancellable",
                    "AgntSpace's own skill runs and background tasks cannot be stopped from this page yet",
                )
            now = self._iso()
            worker_alive = False
            if run["worker_id"]:
                async with self._db.execute(
                    "SELECT last_seen_at FROM agent_workers WHERE id = ?", (run["worker_id"],)
                ) as cur:
                    w = await cur.fetchone()
                worker_alive = w is not None and self._age_s(w["last_seen_at"]) <= WORKER_OFFLINE_AFTER_S
            finished_row = None
            if run["status"] == "waiting" or not worker_alive:
                finished_row = await self._finish_run(run_id, "cancelled", "Cancelled by user", now)
            else:
                await self._db.execute("UPDATE agent_runs SET cancel_requested = 1 WHERE id = ?", (run_id,))
            await self._db.commit()
        if finished_row is not None:
            self._log_finished(finished_row)
        return await self.get_run(run_id)

    # -------------------------------------------------------------- reconcile

    def _age_s(self, iso: str | None) -> float:
        if not iso:
            return float("inf")
        try:
            then = datetime.fromisoformat(iso)
        except ValueError:
            return float("inf")
        if then.tzinfo is None:
            then = then.replace(tzinfo=UTC)
        return (self._now() - then).total_seconds()

    async def reconcile(self) -> int:
        """Fail running runs whose worker stopped reporting. Returns count."""
        cutoff = (self._now() - timedelta(seconds=RUN_LOST_AFTER_S)).astimezone(UTC).isoformat()
        async with self._lock:
            async with self._db.execute(
                """SELECT r.id, r.worker_id, w.last_seen_at FROM agent_runs r
                   LEFT JOIN agent_workers w ON w.id = r.worker_id
                   WHERE r.status = 'running' AND r.last_event_at < ?""",
                (cutoff,),
            ) as cur:
                stale = await cur.fetchall()
            silent_cutoff = (self._now() - timedelta(seconds=RUN_SILENT_AFTER_S)).astimezone(UTC).isoformat()
            async with self._db.execute(
                "SELECT id FROM agent_runs WHERE status = 'running' AND last_event_at < ?", (silent_cutoff,),
            ) as cur:
                silent = {row["id"] for row in await cur.fetchall()}
            lost = [
                row for row in stale
                if self._age_s(row["last_seen_at"]) > RUN_LOST_AFTER_S or row["id"] in silent
            ]
            finished: list[dict] = []
            now = self._iso()
            for row in lost:
                who = f"worker {row['worker_id']}" if row["worker_id"] else "its agent"
                if row["id"] in silent and self._age_s(row["last_seen_at"]) <= RUN_LOST_AFTER_S:
                    reason = f"Lost: no report from this run for over {RUN_SILENT_AFTER_S // 60} minutes"
                else:
                    reason = f"Lost: {who} stopped reporting for over {RUN_LOST_AFTER_S // 60} minutes"
                result = await self._finish_run(row["id"], "failed", reason, now)
                if result is not None:
                    finished.append(result)
            if finished:
                await self._db.commit()
        for row in finished:
            self._log_finished(row)
        return len(finished)

    # ------------------------------------------------------------------- read

    async def _run_row(self, run_id: str) -> aiosqlite.Row | None:
        async with self._db.execute("SELECT * FROM agent_runs WHERE id = ?", (run_id,)) as cur:
            return await cur.fetchone()

    def _run_dict(self, row: Any) -> dict:
        out = dict(row)
        out["cancel_requested"] = bool(out.get("cancel_requested"))
        out["cancellable"] = run_is_cancellable(str(out.get("id") or ""))
        out["duration_s"] = self._duration(out.get("started_at"), out.get("finished_at"))
        return out

    def _duration(self, started: str | None, finished: str | None) -> float | None:
        if not started:
            return None
        end = datetime.fromisoformat(finished) if finished else self._now()
        return max(0.0, round((end - datetime.fromisoformat(started)).total_seconds(), 1))

    async def _steps_for(self, run_ids: list[str]) -> dict[str, list[dict]]:
        if not run_ids:
            return {}
        marks = ",".join("?" for _ in run_ids)
        async with self._db_read.execute(
            f"SELECT * FROM agent_run_steps WHERE run_id IN ({marks}) ORDER BY run_id, seq",  # noqa: S608 — placeholders only
            tuple(run_ids),
        ) as cur:
            rows = await cur.fetchall()
        out: dict[str, list[dict]] = {rid: [] for rid in run_ids}
        for row in rows:
            step = dict(row)
            step["duration_s"] = self._duration(step.get("started_at"), step.get("finished_at"))
            out[step["run_id"]].append(step)
        return out

    async def _log_tail(self, run_id: str, limit: int) -> list[dict]:
        async with self._db_read.execute(
            "SELECT * FROM agent_run_logs WHERE run_id = ? ORDER BY id DESC LIMIT ?", (run_id, limit)
        ) as cur:
            rows = await cur.fetchall()
        return [dict(r) for r in reversed(rows)]

    async def list_workers(self) -> list[dict]:
        """Workers with liveness and the runs they hold.

        Busy is derived from the runs themselves (``running`` with this
        worker), not from one ``current_run_id`` column, because a worker
        can run several at once — AgntSpace's own processes do.
        """
        async with self._db_read.execute("SELECT * FROM agent_workers ORDER BY id") as cur:
            rows = await cur.fetchall()
        async with self._db_read.execute(
            """SELECT id, title, worker_id FROM agent_runs
               WHERE status = 'running' AND worker_id != ''
               ORDER BY COALESCE(started_at, created_at) DESC"""
        ) as cur:
            running: dict[str, list] = {}
            for run in await cur.fetchall():
                running.setdefault(run["worker_id"], []).append(run)
        workers = []
        for row in rows:
            w = dict(row)
            try:
                w["gpus"] = clean_gpus(json.loads(w.pop("gpus_json", None) or "[]"))
            except ValueError:
                w["gpus"] = []
            held = running.get(w["id"], [])
            w["running_count"] = len(held)
            w["current_run_id"] = held[0]["id"] if held else ""
            w["current_run_title"] = held[0]["title"] if held else None
            age = self._age_s(w["last_seen_at"])
            w["seconds_since_seen"] = None if age == float("inf") else round(age, 1)
            w["state"] = worker_state(
                seconds_since_seen=w["seconds_since_seen"],
                current_run_id=w["current_run_id"],
                offline_after=WORKER_OFFLINE_AFTER_S,
            )
            workers.append(w)
        return workers

    async def list_runs(
        self, *, status: str | None = None, active: bool | None = None, limit: int = 20, offset: int = 0,
    ) -> dict:
        """Runs newest first — ``{items, total, has_more}`` (Rule 20)."""
        await self.reconcile()
        limit = max(1, min(int(limit), 200))
        offset = max(0, int(offset))
        where, params = [], []
        if status:
            where.append("status = ?")
            params.append(status)
        if active is True:
            where.append("status IN ('waiting', 'running')")
        elif active is False:
            where.append("status IN ('passed', 'failed', 'cancelled')")
        clause = f"WHERE {' AND '.join(where)}" if where else ""
        order = "COALESCE(finished_at, created_at) DESC" if active is False else "created_at DESC"
        async with self._db_read.execute(f"SELECT COUNT(*) FROM agent_runs {clause}", params) as cur:  # noqa: S608 — fixed fragments
            total = (await cur.fetchone())[0]
        async with self._db_read.execute(
            f"SELECT * FROM agent_runs {clause} ORDER BY {order}, id DESC LIMIT ? OFFSET ?",  # noqa: S608 — fixed fragments
            (*params, limit, offset),
        ) as cur:
            rows = await cur.fetchall()
        items = [self._run_dict(r) for r in rows]
        steps = await self._steps_for([r["id"] for r in items])
        for item in items:
            item["steps"] = steps.get(item["id"], [])
        return {"items": items, "total": total, "has_more": offset + len(items) < total}

    async def overview(self, *, recent_limit: int = 20) -> dict:
        """Everything the dashboard shows in one call."""
        active = await self.list_runs(active=True, limit=200)
        for item in active["items"]:
            item["log_tail"] = await self._log_tail(item["id"], LOG_TAIL_LINES)
        recent = await self.list_runs(active=False, limit=recent_limit)
        return {
            "server_time": self._iso(),
            "workers": await self.list_workers(),
            "active": active["items"],
            "recent": recent,
        }

    async def _get_run_unlocked(self, run_id: str) -> dict:
        async with self._db_read.execute("SELECT * FROM agent_runs WHERE id = ?", (run_id,)) as cur:
            row = await cur.fetchone()
        if row is None:
            raise RunNotFoundError(run_id)
        run = self._run_dict(row)
        run["steps"] = (await self._steps_for([run_id]))[run_id]
        return run

    async def get_run(self, run_id: str) -> dict:
        await self.reconcile()
        return await self._get_run_unlocked(run_id)

    async def get_logs(
        self, run_id: str, *, step_id: str | None = None, after_id: int = 0, limit: int = 500,
    ) -> dict:
        """Log lines after ``after_id`` (for incremental tailing)."""
        if await self._run_row(run_id) is None:
            raise RunNotFoundError(run_id)
        limit = max(1, min(int(limit), 5000))
        params: list[Any] = [run_id, int(after_id)]
        step_clause = ""
        if step_id is not None:
            step_clause = "AND step_id = ?"
            params.append(step_id)
        async with self._db_read.execute(
            f"SELECT * FROM agent_run_logs WHERE run_id = ? AND id > ? {step_clause} ORDER BY id LIMIT ?",  # noqa: S608 — fixed fragment
            (*params, limit + 1),
        ) as cur:
            rows = [dict(r) for r in await cur.fetchall()]
        has_more = len(rows) > limit
        rows = rows[:limit]
        return {"items": rows, "next_after_id": rows[-1]["id"] if rows else int(after_id), "has_more": has_more}

    async def failed_checks(self, repo: str, since_iso: str) -> list[dict]:
        """Local checks of ``repo`` that failed since ``since_iso``, shaped like finished CI runs.

        A local check is a run reported with ``agent = LOCAL_CHECK_AGENT`` (``agntspace runs check``, from
        a git hook or an agent that ran the tests itself). Each failed step is one failed job whose error
        is the step's summary; a failed run with no failed step is one job named after the run. Read by
        the Repeat mistakes panel beside GitHub's failed jobs, marked ``local``.
        """
        def stamp(iso: str | None) -> str:
            # The form GitHub's timestamps have: the panel compares and sorts them as text.
            try:
                return datetime.fromisoformat(str(iso)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            except ValueError:
                return ""

        try:
            since = datetime.fromisoformat(since_iso.replace("Z", "+00:00")).astimezone(UTC).isoformat()
        except ValueError:
            return []
        async with self._db_read.execute(
            "SELECT id, title, branch, url, summary, finished_at FROM agent_runs "
            "WHERE agent = ? AND lower(repo) = lower(?) AND status = 'failed' AND finished_at >= ? ORDER BY finished_at",
            (LOCAL_CHECK_AGENT, repo, since),
        ) as cur:
            rows = [dict(r) for r in await cur.fetchall()]
        steps = await self._steps_for([r["id"] for r in rows])
        out = []
        for r in rows:
            done = stamp(r["finished_at"])
            failed = [s for s in steps.get(r["id"], []) if s.get("status") == "failed"]
            jobs = [
                {"name": s.get("name") or s.get("step_id"), "conclusion": "failure", "failed_step": None,
                 "error": _first_line(s.get("summary")), "completed": stamp(s.get("finished_at")) or done, "url": r["url"] or None}
                for s in failed
            ] or [{"name": r["title"], "conclusion": "failure", "failed_step": None,
                   "error": _first_line(r["summary"]), "completed": done, "url": r["url"] or None}]
            out.append({
                "id": f"local:{r['id']}", "name": r["title"], "branch": r["branch"], "status": "completed",
                "updated": done, "url": r["url"] or None, "local": True, "jobs": jobs,
            })
        return out

    async def summary(self) -> dict:
        """Compact view for the ``agent_runs_summary`` agent tool."""
        await self.reconcile()
        workers = await self.list_workers()
        active = await self.list_runs(active=True, limit=50)
        recent = await self.list_runs(active=False, limit=10)

        def brief(run: dict) -> dict:
            current = next((s["name"] for s in reversed(run["steps"]) if s["status"] == "running"), "")
            return {
                "id": run["id"], "title": run["title"], "status": run["status"], "agent": run["agent"],
                "repo": run["repo"], "branch": run["branch"], "worker": run["worker_id"],
                "started_by": run["started_by"], "duration_s": run["duration_s"],
                "current_step": current, "summary": run["summary"][:300],
            }

        return {
            "workers": [
                {"id": w["id"], "state": w["state"], "cpu_percent": w["cpu_percent"],
                 "memory_used_mb": w["memory_used_mb"], "memory_total_mb": w["memory_total_mb"],
                 "gpus": gpu_brief(w["gpus"]), "current_run": w["current_run_id"]}
                for w in workers
            ],
            "active": [brief(r) for r in active["items"]],
            "active_total": active["total"],
            "recent": [brief(r) for r in recent["items"]],
            "finished_total": recent["total"],
        }

    # -------------------------------------------------------------- activity

    def _log_finished(self, run: dict) -> None:
        if self._activity is None or run.get("status") not in TERMINAL_RUN:
            return
        status = run["status"]
        # AgntSpace's own runs carry text from whatever their tools read
        # (possibly a gated folder); the activity log feeds the agent's world
        # model, so it gets the safe title and no summary for those runs.
        own = not run_is_cancellable(str(run.get("id") or ""))
        title = safe_title(run) if own else (run.get("title") or run.get("id"))
        importance = "high" if status == "failed" else "medium"
        try:
            self._activity.log(
                "agent_runs",
                "agent_run_finished",
                f"Agent run {status}: {title}",
                details={
                    "run_id": run.get("id"), "status": status, "agent": run.get("agent"),
                    "repo": run.get("repo"), "branch": run.get("branch"),
                    "worker_id": run.get("worker_id"),
                    "summary": "" if own else (run.get("summary") or "")[:500],
                },
                importance=importance,
            )
        except Exception:  # noqa: BLE001 — observability must never break ingest
            log.warning("agent_runs: activity log failed for %s", run.get("id"), exc_info=True)
