"""The run store: five tables in ``automation.db`` on a connection of its own.

The shared automation connection is committed by many services, so a
transaction on it can be split by somebody else's commit. This store opens its
own and serialises its own transactions with a lock.

Every change to a run goes through :meth:`WorkflowRunStore.change`: the new
state and the events that explain it are written in one transaction, and the
run's change number goes up. A write made from an older reading is refused
(:class:`StaleChange`), so two processes cannot both win. Nothing is deleted.
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import aiosqlite

log = logging.getLogger(__name__)

# arch:deterministic — the columns each write may set; keys are checked
# against these sets so no caller-supplied name ever reaches the SQL text.
_RUN_COLUMNS = frozenset({  # arch:deterministic — column names
    "status", "ended", "end_note", "cancel_requested", "ways_back", "started_at", "ended_at", "context",
})
_STEP_COLUMNS = frozenset({  # arch:deterministic — column names
    "state", "turn", "attempts", "note", "reason", "moved", "started_at", "ended_at",
})
_ATTEMPT_COLUMNS = frozenset({  # arch:deterministic — column names
    "step_id", "turn", "number", "status", "result", "cause", "detail", "agent", "model", "input_tokens",
    "output_tokens", "duration_ms", "critique", "agent_run_id", "job_id", "started_at", "ended_at",
})
_JSON_RUN_COLUMNS = ("definition", "inputs", "ways_back")  # arch:deterministic — column names stored as JSON

_SCHEMA = """
CREATE TABLE IF NOT EXISTS workflow_runs (
    id TEXT PRIMARY KEY,
    workflow_id TEXT NOT NULL,
    workflow_name TEXT NOT NULL,
    definition TEXT NOT NULL,
    inputs TEXT NOT NULL DEFAULT '{}',
    context TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL,
    ended TEXT NOT NULL DEFAULT '',
    end_note TEXT NOT NULL DEFAULT '',
    started_by TEXT NOT NULL DEFAULT '',
    conversation_id TEXT NOT NULL DEFAULT '',
    project TEXT NOT NULL DEFAULT '',
    correlation_id TEXT NOT NULL,
    cancel_requested INTEGER NOT NULL DEFAULT 0,
    ways_back TEXT NOT NULL DEFAULT '{}',
    change INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    started_at TEXT,
    updated_at TEXT NOT NULL,
    ended_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_wfr_workflow ON workflow_runs(workflow_id, created_at);
CREATE INDEX IF NOT EXISTS idx_wfr_status ON workflow_runs(status);

CREATE TABLE IF NOT EXISTS workflow_run_steps (
    run_id TEXT NOT NULL,
    step_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    state TEXT NOT NULL DEFAULT 'todo',
    turn INTEGER NOT NULL DEFAULT 1,
    attempts INTEGER NOT NULL DEFAULT 0,
    note TEXT NOT NULL DEFAULT '',
    reason TEXT NOT NULL DEFAULT '',
    moved INTEGER NOT NULL DEFAULT 0,
    started_at TEXT,
    ended_at TEXT,
    PRIMARY KEY (run_id, step_id)
);

CREATE TABLE IF NOT EXISTS workflow_run_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    step_id TEXT NOT NULL,
    turn INTEGER NOT NULL,
    number INTEGER NOT NULL,
    status TEXT NOT NULL,
    result TEXT NOT NULL DEFAULT '',
    cause TEXT NOT NULL DEFAULT '',
    detail TEXT NOT NULL DEFAULT '',
    agent TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT '',
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    critique TEXT NOT NULL DEFAULT '',
    agent_run_id TEXT NOT NULL DEFAULT '',
    job_id INTEGER,
    started_at TEXT NOT NULL,
    ended_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_wfra_step ON workflow_run_attempts(run_id, step_id, turn);

CREATE TABLE IF NOT EXISTS workflow_run_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    at TEXT NOT NULL,
    what TEXT NOT NULL,
    step_id TEXT NOT NULL DEFAULT '',
    who TEXT NOT NULL DEFAULT '',
    reason TEXT NOT NULL DEFAULT '',
    data TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_wfre_run ON workflow_run_events(run_id, id);

CREATE TABLE IF NOT EXISTS workflow_run_artifacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    step_id TEXT NOT NULL,
    attempt_id INTEGER,
    kind TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    path TEXT NOT NULL DEFAULT '',
    at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_wfrf_run ON workflow_run_artifacts(run_id);
"""


class StaleChange(Exception):
    """The run changed since it was read; read it again and decide again."""

    def __init__(self, run_id: str, expected: int, current: int | None) -> None:
        super().__init__(f"run {run_id} is at change {current}, not {expected}")
        self.run_id = run_id
        self.expected = expected
        self.current = current


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _checked(columns: dict[str, Any], allowed: frozenset[str], what: str) -> dict[str, Any]:
    unknown = sorted(set(columns) - allowed)
    if unknown:
        raise ValueError(f"{what}: unknown columns {unknown}")
    return columns


def _dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _loads(text: str | None, default: Any) -> Any:
    if not text:
        return default
    try:
        return json.loads(text)
    except ValueError:
        return default


class WorkflowRunStore:
    """Runs, their steps, attempts, events and files."""

    def __init__(self, db: aiosqlite.Connection) -> None:
        self._db = db
        self._lock = asyncio.Lock()

    @classmethod
    async def open(cls, path: Path) -> WorkflowRunStore:
        from agntspace.infra.automation_db import get_automation_db

        return cls(await get_automation_db(Path(path)))

    async def close(self) -> None:
        await self._db.close()

    async def init_schema(self) -> None:
        async with self._lock:
            await self._db.executescript(_SCHEMA)
            await self._db.commit()

    # ── writes ────────────────────────────────────────────────────────

    async def create_run(self, run: dict[str, Any], steps: list[dict[str, Any]], *, event: dict[str, Any]) -> None:
        now = _now()
        async with self._lock:
            await self._db.execute("BEGIN IMMEDIATE")
            try:
                await self._db.execute(
                    """INSERT INTO workflow_runs (id, workflow_id, workflow_name, definition, inputs, context,
                       status, started_by, conversation_id, project, correlation_id, ways_back, change,
                       created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '{}', 1, ?, ?)""",
                    (run["id"], run["workflow_id"], run["workflow_name"], _dumps(run["definition"]),
                     _dumps(run.get("inputs") or {}), str(run.get("context") or ""), run["status"],
                     str(run.get("started_by") or ""), str(run.get("conversation_id") or ""),
                     str(run.get("project") or ""), run["correlation_id"], now, now),
                )
                for step in steps:
                    await self._db.execute(
                        "INSERT INTO workflow_run_steps (run_id, step_id, position) VALUES (?, ?, ?)",
                        (run["id"], step["step_id"], int(step["position"])),
                    )
                await self._insert_event(run["id"], event, now)
                await self._db.commit()
            except BaseException:
                await self._db.rollback()
                raise

    async def change(
        self,
        run_id: str,
        expected: int,
        *,
        run: dict[str, Any] | None = None,
        steps: dict[str, dict[str, Any]] | None = None,
        events: list[dict[str, Any]] | None = None,
        new_attempt: dict[str, Any] | None = None,
        attempts: dict[int, dict[str, Any]] | None = None,
        artifacts: list[dict[str, Any]] | None = None,
    ) -> tuple[int, int | None]:
        """Apply one change to a run in one transaction.

        ``expected`` is the change number the caller read; any other value in
        the row means somebody changed the run since, and nothing is written.
        Returns the new change number and the id of ``new_attempt`` if given.
        """
        run_cols = _checked(dict(run or {}), _RUN_COLUMNS, "run")
        step_cols = {sid: _checked(dict(cols), _STEP_COLUMNS, f"step {sid}") for sid, cols in (steps or {}).items()}
        attempt_cols = {aid: _checked(dict(cols), _ATTEMPT_COLUMNS, f"attempt {aid}") for aid, cols in (attempts or {}).items()}
        if new_attempt is not None:
            _checked(dict(new_attempt), _ATTEMPT_COLUMNS, "new attempt")
        if "ways_back" in run_cols:
            run_cols["ways_back"] = _dumps(run_cols["ways_back"])
        now = _now()
        async with self._lock:
            await self._db.execute("BEGIN IMMEDIATE")
            try:
                async with self._db.execute("SELECT change FROM workflow_runs WHERE id = ?", (run_id,)) as cur:
                    row = await cur.fetchone()
                current = int(row[0]) if row else None
                if current != expected:
                    raise StaleChange(run_id, expected, current)
                sets = {**run_cols, "change": current + 1, "updated_at": now}
                await self._db.execute(
                    f"UPDATE workflow_runs SET {', '.join(f'{k} = ?' for k in sets)} WHERE id = ?",
                    (*sets.values(), run_id),
                )
                for sid, cols in step_cols.items():
                    if cols:
                        await self._db.execute(
                            f"UPDATE workflow_run_steps SET {', '.join(f'{k} = ?' for k in cols)} "
                            "WHERE run_id = ? AND step_id = ?",
                            (*cols.values(), run_id, sid),
                        )
                attempt_id: int | None = None
                if new_attempt is not None:
                    cols = {"started_at": now, **new_attempt}
                    async with self._db.execute(
                        f"INSERT INTO workflow_run_attempts (run_id, {', '.join(cols)}) "
                        f"VALUES (?, {', '.join('?' for _ in cols)})",
                        (run_id, *cols.values()),
                    ) as cur:
                        attempt_id = cur.lastrowid
                for aid, cols in attempt_cols.items():
                    if cols:
                        await self._db.execute(
                            f"UPDATE workflow_run_attempts SET {', '.join(f'{k} = ?' for k in cols)} "
                            "WHERE id = ? AND run_id = ?",
                            (*cols.values(), aid, run_id),
                        )
                for art in artifacts or []:
                    await self._db.execute(
                        """INSERT INTO workflow_run_artifacts (run_id, step_id, attempt_id, kind, title, path, at)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (run_id, str(art.get("step_id") or ""), art.get("attempt_id", attempt_id),
                         str(art.get("kind") or ""), str(art.get("title") or ""), str(art.get("path") or ""), now),
                    )
                for event in events or []:
                    await self._insert_event(run_id, event, now)
                await self._db.commit()
            except BaseException:
                await self._db.rollback()
                raise
        return current + 1, attempt_id

    async def _insert_event(self, run_id: str, event: dict[str, Any], now: str) -> None:
        await self._db.execute(
            """INSERT INTO workflow_run_events (run_id, at, what, step_id, who, reason, data)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (run_id, now, str(event["what"]), str(event.get("step_id") or ""), str(event.get("who") or ""),
             str(event.get("reason") or ""), _dumps(event.get("data") or {})),
        )

    # ── reads ─────────────────────────────────────────────────────────

    def _run_dict(self, row: aiosqlite.Row) -> dict[str, Any]:
        d = dict(row)
        for col in _JSON_RUN_COLUMNS:
            if col in d:
                d[col] = _loads(d[col], {})
        d["cancel_requested"] = bool(d.get("cancel_requested"))
        return d

    async def get_run(self, run_id: str) -> dict[str, Any] | None:
        async with self._lock:
            async with self._db.execute("SELECT * FROM workflow_runs WHERE id = ?", (run_id,)) as cur:
                row = await cur.fetchone()
            if row is None:
                return None
            run = self._run_dict(row)
            async with self._db.execute(
                "SELECT * FROM workflow_run_steps WHERE run_id = ? ORDER BY position", (run_id,),
            ) as cur:
                run["steps"] = [dict(r) for r in await cur.fetchall()]
        for step in run["steps"]:
            step["moved"] = bool(step.get("moved"))
        return run

    async def list_runs(
        self, *, workflow_id: str = "", status: str = "", limit: int = 50, offset: int = 0,
    ) -> dict[str, Any]:
        """A page of runs, newest first, with the true total and a count per
        status (Rule 20). The counts follow the workflow filter, not the status
        filter, so the status chips can show what each would hold."""
        where, params = [], []
        if workflow_id:
            where.append("workflow_id = ?")
            params.append(workflow_id)
        base = f" WHERE {' AND '.join(where)}" if where else ""
        filtered = base
        fparams = list(params)
        if status:
            filtered = f"{base}{' AND' if where else ' WHERE'} status = ?"
            fparams.append(status)
        cols = ("id, workflow_id, workflow_name, definition, inputs, context, status, ended, end_note, started_by, "
                "conversation_id, project, correlation_id, cancel_requested, change, created_at, started_at, "
                "updated_at, ended_at")
        async with self._lock:
            async with self._db.execute(f"SELECT COUNT(*) FROM workflow_runs{filtered}", fparams) as cur:
                total = int((await cur.fetchone())[0])
            async with self._db.execute(
                f"SELECT {cols} FROM workflow_runs{filtered} ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
                (*fparams, int(limit), int(offset)),
            ) as cur:
                items = [self._run_dict(r) for r in await cur.fetchall()]
            async with self._db.execute(
                f"SELECT status, COUNT(*) FROM workflow_runs{base} GROUP BY status", params,
            ) as cur:
                counts = {str(r[0]): int(r[1]) for r in await cur.fetchall()}
            for item in items:
                async with self._db.execute(
                    "SELECT * FROM workflow_run_steps WHERE run_id = ? ORDER BY position", (item["id"],),
                ) as cur:
                    item["steps"] = [dict(r) for r in await cur.fetchall()]
        return {"items": items, "total": total, "has_more": offset + len(items) < total, "counts": counts}

    async def live_runs(self) -> list[dict[str, Any]]:
        """Every run that has not ended, with its steps (for the sweep)."""
        async with self._lock:
            async with self._db.execute(
                "SELECT id FROM workflow_runs WHERE status IN ('queued', 'running') ORDER BY created_at",
            ) as cur:
                ids = [r[0] for r in await cur.fetchall()]
        runs = []
        for rid in ids:
            run = await self.get_run(rid)
            if run is not None:
                runs.append(run)
        return runs

    async def attention_runs(self, *, failed_since: str, limit: int) -> dict[str, Any]:
        """Runs the agent should know about without asking (WFL1-03): every
        run still going, and every run that failed at or after ``failed_since``.
        Newest first, at most ``limit`` with their steps, and the true total."""
        where = "status IN ('queued', 'running') OR (status = 'failed' AND COALESCE(ended_at, updated_at) >= ?)"
        async with self._lock:
            async with self._db.execute(f"SELECT COUNT(*) FROM workflow_runs WHERE {where}", (failed_since,)) as cur:
                total = int((await cur.fetchone())[0])
            async with self._db.execute(
                f"SELECT id FROM workflow_runs WHERE {where} ORDER BY created_at DESC, id DESC LIMIT ?",
                (failed_since, int(limit)),
            ) as cur:
                ids = [r[0] for r in await cur.fetchall()]
        items = [run for run in [await self.get_run(rid) for rid in ids] if run is not None]
        return {"items": items, "total": total}

    async def attempts(self, run_id: str, *, step_id: str = "") -> list[dict[str, Any]]:
        sql = "SELECT * FROM workflow_run_attempts WHERE run_id = ?"
        params: list[Any] = [run_id]
        if step_id:
            sql += " AND step_id = ?"
            params.append(step_id)
        async with self._lock:
            async with self._db.execute(sql + " ORDER BY id", params) as cur:
                rows = [dict(r) for r in await cur.fetchall()]
        for row in rows:
            row["critique"] = _loads(row.get("critique"), [])
        return rows

    async def events(self, run_id: str) -> list[dict[str, Any]]:
        async with self._lock:
            async with self._db.execute(
                "SELECT * FROM workflow_run_events WHERE run_id = ? ORDER BY id", (run_id,),
            ) as cur:
                rows = [dict(r) for r in await cur.fetchall()]
        for row in rows:
            row["data"] = _loads(row.get("data"), {})
        return rows

    async def artifacts(self, run_id: str) -> list[dict[str, Any]]:
        async with self._lock:
            async with self._db.execute(
                "SELECT * FROM workflow_run_artifacts WHERE run_id = ? ORDER BY id", (run_id,),
            ) as cur:
                return [dict(r) for r in await cur.fetchall()]

    async def cancel_requested(self, run_id: str) -> bool:
        async with self._lock:
            async with self._db.execute(
                "SELECT cancel_requested FROM workflow_runs WHERE id = ?", (run_id,),
            ) as cur:
                row = await cur.fetchone()
        return bool(row and row[0])
