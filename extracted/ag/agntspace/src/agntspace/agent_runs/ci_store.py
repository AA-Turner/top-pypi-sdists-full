"""Finished GitHub Actions runs and their jobs, kept for the Agent runs page.

``CiSource`` reads GitHub and holds the picture in memory. A finished run's
jobs never change, yet they cost one API call each, and after a restart the
page refetched them a few per minute: the "job time per hour" chart and the
place comparison stayed half empty for the first part of every day. This
store keeps each finished run (its slim run row and slim jobs) on
automation.db, the same file as the agent-run tables, so a restart restores
today at once and the API budget is spent only on runs not seen before.

On the online app every account runs this same server with its own SQLite,
so the store serves both. It is pure bookkeeping (no LLM, no network) and
owns its DDL, as ``service.py`` does.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, date, datetime, timedelta
from typing import Any

import aiosqlite

log = logging.getLogger(__name__)

# arch:deterministic — finished runs are kept this long, then pruned
RETENTION_DAYS = 30

_SCHEMA = """
CREATE TABLE IF NOT EXISTS ci_finished_runs (
    repo TEXT NOT NULL,
    run_id INTEGER NOT NULL,
    updated_at TEXT NOT NULL,
    run_json TEXT NOT NULL,
    jobs_json TEXT NOT NULL,
    stored_at TEXT NOT NULL,
    PRIMARY KEY (repo, run_id)
);
CREATE INDEX IF NOT EXISTS idx_ci_finished_runs_repo_updated ON ci_finished_runs (repo, updated_at);
-- The jobs of a rerun run's first attempt (the run row keeps its latest attempt): first-try pass rate and
-- flake rate need both. A table of its own, so a later save of the run row cannot drop it.
CREATE TABLE IF NOT EXISTS ci_first_attempts (
    repo TEXT NOT NULL,
    run_id INTEGER NOT NULL,
    jobs_json TEXT NOT NULL,
    stored_at TEXT NOT NULL,
    PRIMARY KEY (repo, run_id)
);
-- One Repeat mistakes snapshot per repository per local day (counts only), for the learning trend.
CREATE TABLE IF NOT EXISTS ci_learning_daily (
    repo TEXT NOT NULL,
    day TEXT NOT NULL,
    data_json TEXT NOT NULL,
    stored_at TEXT NOT NULL,
    PRIMARY KEY (repo, day)
);
-- The KPIs themselves, one row per repository per local day, kept for good: the runs they are computed
-- from are pruned after RETENTION_DAYS, and a trend over months needs the days, not the runs. Counts,
-- not rates: a rate over any period is recomputed from summed counts.
CREATE TABLE IF NOT EXISTS ci_kpi_daily (
    repo TEXT NOT NULL,
    day TEXT NOT NULL,
    runs INTEGER NOT NULL DEFAULT 0,
    unknown_attempt INTEGER NOT NULL DEFAULT 0,
    first_passed INTEGER NOT NULL DEFAULT 0,
    first_decided INTEGER NOT NULL DEFAULT 0,
    infrastructure INTEGER NOT NULL DEFAULT 0,
    failed_first INTEGER NOT NULL DEFAULT 0,
    flaky INTEGER NOT NULL DEFAULT 0,
    red_hours REAL NOT NULL DEFAULT 0,
    repeats_without_lesson INTEGER,
    classes_without_guard INTEGER,
    guards_not_held INTEGER,
    gating_source TEXT NOT NULL DEFAULT '',
    first_recorded_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (repo, day)
);
-- Local days whose finished runs were read once from GitHub after the fact (CiSource.poll_backfill), so a new
-- install or an upgrade does not wait weeks for its trends. Pruned with the runs.
CREATE TABLE IF NOT EXISTS ci_backfill_days (
    repo TEXT NOT NULL,
    day TEXT NOT NULL,
    runs INTEGER NOT NULL DEFAULT 0,
    done_at TEXT NOT NULL,
    PRIMARY KEY (repo, day)
);
"""

_LOCAL_READS_SCHEMA = """
-- The last good read of each WSL distribution's runners (2026-12-02). In memory only, it was lost on
-- restart: with wsl.exe hung from the first read, the page then saw no WSL runners at all and, until a
-- repository list is saved, dropped every repository they serve, with no error. One row per
-- distribution, replaced in place; the probe is the parsed read (no job text beyond what it held).
CREATE TABLE IF NOT EXISTS ci_local_reads (
    source TEXT PRIMARY KEY,
    probe TEXT NOT NULL,
    read_at TEXT NOT NULL
);
"""

_PAUSED_SCHEMA = """
-- Workflow runs a person paused from the Agent runs page: cancelled on GitHub and
-- remembered here so the page can offer Resume. A row stays until it is resumed or
-- dismissed; GitHub keeps the run itself.
CREATE TABLE IF NOT EXISTS ci_paused_runs (
    repo TEXT NOT NULL,
    run_id INTEGER NOT NULL,
    run_json TEXT NOT NULL,
    paused_at TEXT NOT NULL,
    PRIMARY KEY (repo, run_id)
);
"""

_SERVES_SCHEMA = """
-- Lessons served to an agent or a person: one row per repository, local day, way of serving and lesson.
-- A row with empty lesson fields counts the asks that no lesson answered. Kept for good, like the KPI days:
-- whether a served lesson stopped its mistake is read over months.
CREATE TABLE IF NOT EXISTS ci_lesson_serves (
    repo TEXT NOT NULL,
    day TEXT NOT NULL,
    source TEXT NOT NULL,
    lesson_path TEXT NOT NULL DEFAULT '',
    lesson_date TEXT NOT NULL DEFAULT '',
    lesson_title TEXT NOT NULL DEFAULT '',
    cls TEXT NOT NULL DEFAULT '',
    served INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (repo, day, source, lesson_path, lesson_date, lesson_title)
);
"""

_KPI_COLUMNS = (  # arch:deterministic — the SQL column names of ci_kpi_daily, in order
    "runs", "unknown_attempt", "first_passed", "first_decided", "infrastructure", "failed_first", "flaky",
    "red_hours", "repeats_without_lesson", "classes_without_guard", "guards_not_held", "gating_source",
)
# arch:deterministic — widest window one history read returns (ten years of days)
MAX_HISTORY_DAYS = 3660
DEFAULT_HISTORY_DAYS = 90


class CiStore:
    def __init__(self, db: aiosqlite.Connection, db_read: aiosqlite.Connection | None = None) -> None:
        self._db = db
        self._db_read = db_read if db_read is not None else db

    async def init_schema(self) -> None:
        await self._db.executescript(_SCHEMA)
        await self._db.executescript(_SERVES_SCHEMA)
        await self._db.executescript(_PAUSED_SCHEMA)
        await self._db.executescript(_LOCAL_READS_SCHEMA)
        await self._db.commit()

    async def save_local_read(self, source: str, probe: dict, read_at: str) -> None:
        """Keep ``source``'s last good runner read, replacing the one before."""
        await self._db.execute(
            "INSERT OR REPLACE INTO ci_local_reads (source, probe, read_at) VALUES (?, ?, ?)",
            (source, json.dumps(probe), read_at),
        )
        await self._db.commit()

    async def load_local_reads(self) -> dict[str, dict]:
        """Every kept runner read: ``{source: {"probe": ..., "at": read_at}}``; a corrupt row is skipped."""
        out: dict[str, dict] = {}
        async with self._db_read.execute("SELECT source, probe, read_at FROM ci_local_reads") as cur:
            for source, probe, read_at in await cur.fetchall():
                try:
                    parsed = json.loads(probe)
                except ValueError:
                    log.warning("ci_local_reads: unreadable probe for %s skipped", source)
                    continue
                if isinstance(parsed, dict):
                    out[str(source)] = {"probe": parsed, "at": str(read_at)}
        return out

    async def save(self, repo: str, run: dict, jobs: list[dict]) -> None:
        """Keep one finished run with its jobs; a second save of the same run replaces it."""
        await self._db.execute(
            "INSERT OR REPLACE INTO ci_finished_runs (repo, run_id, updated_at, run_json, jobs_json, stored_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (repo, int(run["id"]), run.get("updated") or run.get("updated_at") or "",
             json.dumps(run, separators=(",", ":")), json.dumps(jobs, separators=(",", ":")),
             datetime.now(UTC).isoformat()),
        )
        await self._db.commit()

    async def load(self, repo: str, since_iso: str, until_iso: str | None = None) -> list[tuple[dict, list[dict]]]:
        """Finished runs of ``repo`` updated at or after ``since_iso`` (and before ``until_iso`` when given),
        oldest first, with their jobs."""
        sql = "SELECT run_json, jobs_json FROM ci_finished_runs WHERE repo = ? AND updated_at >= ?"
        args: tuple = (repo, since_iso)
        if until_iso is not None:
            sql += " AND updated_at < ?"
            args = (*args, until_iso)
        async with self._db_read.execute(sql + " ORDER BY updated_at", args) as cur:
            rows = await cur.fetchall()
        out: list[tuple[dict, list[dict]]] = []
        for run_json, jobs_json in rows:
            try:
                out.append((json.loads(run_json), json.loads(jobs_json)))
            except ValueError:
                log.warning("ci_finished_runs: unreadable row for %s skipped", repo)
        return out

    async def stored_run_ids(self, repo: str, run_ids: list[int]) -> set[int]:
        """Which of ``run_ids`` are already kept for ``repo``."""
        found: set[int] = set()
        ids = [int(i) for i in run_ids]
        for start in range(0, len(ids), 500):
            chunk = ids[start:start + 500]
            marks = ", ".join("?" for _ in chunk)
            async with self._db_read.execute(
                f"SELECT run_id FROM ci_finished_runs WHERE repo = ? AND run_id IN ({marks})",  # noqa: S608 — placeholders only
                (repo, *chunk),
            ) as cur:
                found.update(int(r[0]) for r in await cur.fetchall())
        return found

    async def backfill_days(self, repo: str) -> set[str]:
        """The local days of ``repo`` whose finished runs were already read from GitHub after the fact."""
        async with self._db_read.execute("SELECT day FROM ci_backfill_days WHERE repo = ?", (repo,)) as cur:
            return {str(r[0]) for r in await cur.fetchall()}

    async def mark_backfill_day(self, repo: str, day: str, runs: int) -> None:
        date.fromisoformat(day)
        await self._db.execute(
            "INSERT OR REPLACE INTO ci_backfill_days (repo, day, runs, done_at) VALUES (?, ?, ?, ?)",
            (repo, day, int(runs), datetime.now(UTC).isoformat()),
        )
        await self._db.commit()

    async def save_first_attempt(self, repo: str, run_id: int, jobs: list[dict]) -> None:
        await self._db.execute(
            "INSERT OR REPLACE INTO ci_first_attempts (repo, run_id, jobs_json, stored_at) VALUES (?, ?, ?, ?)",
            (repo, int(run_id), json.dumps(jobs, separators=(",", ":")), datetime.now(UTC).isoformat()),
        )
        await self._db.commit()

    async def load_first_attempts(self, repo: str) -> dict[int, list[dict]]:
        """First-attempt jobs of ``repo``'s rerun runs, by run id."""
        async with self._db_read.execute(
            "SELECT run_id, jobs_json FROM ci_first_attempts WHERE repo = ?", (repo,),
        ) as cur:
            rows = await cur.fetchall()
        out: dict[int, list[dict]] = {}
        for run_id, jobs_json in rows:
            try:
                out[int(run_id)] = json.loads(jobs_json)
            except ValueError:
                log.warning("ci_first_attempts: unreadable row for %s skipped", repo)
        return out

    async def save_learning(self, repo: str, day: str, data: dict) -> None:
        """Keep the day's Repeat mistakes numbers; a later save the same day replaces them."""
        await self._db.execute(
            "INSERT OR REPLACE INTO ci_learning_daily (repo, day, data_json, stored_at) VALUES (?, ?, ?, ?)",
            (repo, day, json.dumps(data, separators=(",", ":")), datetime.now(UTC).isoformat()),
        )
        await self._db.commit()

    async def load_learning(self, repo: str, since_day: str) -> dict[str, dict]:
        async with self._db_read.execute(
            "SELECT day, data_json FROM ci_learning_daily WHERE repo = ? AND day >= ? ORDER BY day", (repo, since_day),
        ) as cur:
            rows = await cur.fetchall()
        out: dict[str, dict] = {}
        for day, data_json in rows:
            try:
                out[str(day)] = json.loads(data_json)
            except ValueError:
                log.warning("ci_learning_daily: unreadable row for %s skipped", repo)
        return out

    async def prune(self, now: datetime | None = None) -> int:
        """Delete runs older than the retention window; returns how many rows went."""
        cutoff = ((now or datetime.now(UTC)) - timedelta(days=RETENTION_DAYS)).isoformat()
        cur = await self._db.execute("DELETE FROM ci_finished_runs WHERE updated_at < ?", (cutoff,))
        await self._db.execute("DELETE FROM ci_first_attempts WHERE stored_at < ?", (cutoff,))
        await self._db.execute("DELETE FROM ci_learning_daily WHERE day < ?", (cutoff[:10],))
        await self._db.execute("DELETE FROM ci_backfill_days WHERE day < ?", (cutoff[:10],))
        await self._db.commit()
        return cur.rowcount or 0

    # Paused runs (kept until resumed or dismissed) -----------------------------

    async def record_pause(self, repo: str, run: dict) -> dict:
        """Remember a run that was just cancelled from the page; a second pause replaces the row."""
        row = {**run, "repo": repo, "paused_at": datetime.now(UTC).isoformat()}
        await self._db.execute(
            "INSERT OR REPLACE INTO ci_paused_runs (repo, run_id, run_json, paused_at) VALUES (?, ?, ?, ?)",
            (repo, int(run["id"]), json.dumps(row, separators=(",", ":")), row["paused_at"]),
        )
        await self._db.commit()
        return row

    async def paused_run(self, repo: str, run_id: int) -> dict | None:
        async with self._db_read.execute(
            "SELECT run_json FROM ci_paused_runs WHERE repo = ? AND run_id = ?", (repo, int(run_id)),
        ) as cur:
            row = await cur.fetchone()
        return json.loads(row[0]) if row else None

    async def paused_runs(self) -> list[dict]:
        """Every paused run, newest first. Bounded by what a person pauses by hand."""
        async with self._db_read.execute(
            "SELECT run_json FROM ci_paused_runs ORDER BY paused_at DESC",
        ) as cur:
            rows = await cur.fetchall()
        return [json.loads(r[0]) for r in rows]

    async def forget_pause(self, repo: str, run_id: int) -> bool:
        cur = await self._db.execute("DELETE FROM ci_paused_runs WHERE repo = ? AND run_id = ?", (repo, int(run_id)))
        await self._db.commit()
        return bool(cur.rowcount)

    # Lessons served (never pruned) ---------------------------------------------

    async def record_lesson_serves(self, repo: str, day: str, source: str, lessons: list[dict | None]) -> None:
        """Count one serving of each lesson (``None`` = an ask that no lesson answered)."""
        date.fromisoformat(day)
        now = datetime.now(UTC).isoformat()
        for lesson in lessons:
            found = lesson or {}
            await self._db.execute(
                "INSERT INTO ci_lesson_serves (repo, day, source, lesson_path, lesson_date, lesson_title, cls, served, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?) "
                "ON CONFLICT(repo, day, source, lesson_path, lesson_date, lesson_title) "
                "DO UPDATE SET served = served + 1, cls = excluded.cls, updated_at = excluded.updated_at",
                (repo, day, source, str(found.get("path") or ""), str(found.get("date") or ""),
                 str(found.get("title") or ""), str(found.get("cls") or found.get("class") or ""), now),
            )
        await self._db.commit()

    async def load_lesson_serves(self, repo: str, first_day: str) -> list[dict]:
        """Every serving row of ``repo`` from ``first_day`` on, oldest first."""
        async with self._db_read.execute(
            "SELECT day, source, lesson_path, lesson_date, lesson_title, cls, served FROM ci_lesson_serves "
            "WHERE repo = ? AND day >= ? ORDER BY day",
            (repo, first_day),
        ) as cur:
            rows = await cur.fetchall()
        keys = ("day", "source", "path", "date", "title", "cls", "served")
        return [dict(zip(keys, r, strict=True)) for r in rows]

    # The KPIs per day, kept for good (never pruned) ---------------------------

    async def save_kpi_days(self, repo: str, days: list[dict], gating_source: str = "") -> int:
        """Keep each day's KPI counts (``kpis.stored_day`` rows). Returns how many rows were written or changed.

        A day is rewritten while it is still inside the computed window (a rerun or a late attempt number
        changes it) and only when a value differs; once it leaves the window its last row stays.
        """
        now = datetime.now(UTC).isoformat()
        columns = ", ".join(_KPI_COLUMNS)
        marks = ", ".join("?" for _ in _KPI_COLUMNS)
        updates = ", ".join(f"{c} = excluded.{c}" for c in _KPI_COLUMNS)
        differs = " OR ".join(f"ci_kpi_daily.{c} IS NOT excluded.{c}" for c in _KPI_COLUMNS)
        changed = 0
        for row in days:
            date.fromisoformat(str(row["day"]))  # a malformed day is a bug in the caller, never a row
            values = [gating_source if c == "gating_source" else row.get(c) for c in _KPI_COLUMNS]
            cur = await self._db.execute(
                f"INSERT INTO ci_kpi_daily (repo, day, {columns}, first_recorded_at, updated_at) "  # noqa: S608 — fixed column names
                f"VALUES (?, ?, {marks}, ?, ?) "
                f"ON CONFLICT(repo, day) DO UPDATE SET {updates}, updated_at = excluded.updated_at WHERE {differs}",
                (repo, row["day"], *values, now, now),
            )
            changed += max(0, cur.rowcount or 0)
            await cur.close()
        await self._db.commit()
        return changed

    async def load_kpi_days(self, repo: str, first_day: str, last_day: str) -> list[dict]:
        """Stored days of ``repo`` from ``first_day`` to ``last_day`` inclusive, oldest first."""
        async with self._db_read.execute(
            f"SELECT day, {', '.join(_KPI_COLUMNS)}, updated_at FROM ci_kpi_daily "  # noqa: S608 — fixed column names
            "WHERE repo = ? AND day >= ? AND day <= ? ORDER BY day",
            (repo, first_day, last_day),
        ) as cur:
            rows = await cur.fetchall()
        keys = ("day", *_KPI_COLUMNS, "updated_at")
        return [dict(zip(keys, r, strict=True)) for r in rows]

    async def kpi_days_span(self, repo: str) -> tuple[int, str | None, str | None]:
        """How many days are stored for ``repo`` in all, and the first and last of them."""
        async with self._db_read.execute(
            "SELECT COUNT(*), MIN(day), MAX(day) FROM ci_kpi_daily WHERE repo = ?", (repo,),
        ) as cur:
            total, first, last = await cur.fetchone() or (0, None, None)
        return int(total or 0), first, last

    async def kpi_repos(self) -> list[str]:
        async with self._db_read.execute("SELECT DISTINCT repo FROM ci_kpi_daily ORDER BY repo") as cur:
            return [r[0] for r in await cur.fetchall()]


async def kpi_history(
    store: CiStore | None, ci_source: Any = None, *, repo: str = "", days: int = DEFAULT_HISTORY_DAYS,
    today: str | None = None,
) -> dict[str, Any]:
    """The stored KPI days: the one read behind the route, the CLI and the agent tool.

    ``repo`` empty means every followed repository (every stored one where no poller runs). Each series holds
    the days inside the window, ``total`` (every stored day of the repository, also outside the window) and
    the period's figures from summed counts. Days are the user's local calendar days.
    """
    from agntspace.agent_runs.kpis import history  # noqa: PLC0415

    if store is None:
        return {"ok": False, "error": "the KPI history is not wired in this process", "repos": []}
    if today is None:
        from agntspace.infra.timezone import local_today  # noqa: PLC0415

        today = local_today()
    days = max(1, min(int(days), MAX_HISTORY_DAYS))
    first = (date.fromisoformat(today) - timedelta(days=days - 1)).isoformat()
    if repo:
        repos = [repo]
    elif ci_source is not None:
        repos = list(ci_source.configured_repos())
    else:
        repos = await store.kpi_repos()
    out = []
    for name in repos:
        rows = await store.load_kpi_days(name, first, today)
        total, first_day, last_day = await store.kpi_days_span(name)
        out.append({
            "repo": name, **history(rows), "total": total, "has_more": total > len(rows),
            "first_day": first_day, "last_day": last_day,
            "gating_source": rows[-1]["gating_source"] if rows else "",
        })
    return {"ok": True, "days": days, "from": first, "to": today, "repos": out}
