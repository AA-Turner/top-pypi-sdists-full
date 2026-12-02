"""Focus session service — a deterministic time-tracking tool.

Focus sessions are the USER's timer (Windows-Clock-style): start a session,
optionally attached to a task, pause/resume, stop. The SERVER owns the
clock — sessions live in SQLite (agntspace.db) and keep running when every
browser window closes, so any window (main page, pop-out) can reattach.

This module is pure bookkeeping: no LLM call exists anywhere in it, and it
must stay that way — the timer costs zero agent resources. Platform
awareness comes from three seams instead:
  * ActivityLogger events on session finalization (Rule 13) so the agent's
    daily summary sees focused time,
  * a progress-log note appended to the attached task on completion,
  * the read-only ``focus_summary`` agent tool (Rule 25 axis A).

State machine: running -> paused -> running -> completed | abandoned.
``completed`` counts toward daily totals / goal / streak; ``abandoned``
(user discarded, or a paused session that went stale) is kept on record
but excluded from the headline numbers — the user said "don't count this".

``task_sequence`` is the per-task ordinal ("your 4th session on Write the
report"), stamped at finalization and counting COMPLETED sessions only —
the same rule every other number here follows, so the task panel's "5
session(s)" can never sit next to a history row labelled "#8". It exists
because the numbered progress note it produces is the only durable,
retrieval-reachable, non-LLM-synthesized record of per-task focus history:
this database is neither in the vault nor the graph, so a wall of identical
``Focus session: 25 min.`` lines is precisely what daily memory synthesis
smears into narrative the agent can then confabulate counts from.

Sessions auto-complete at their planned end: reconciliation runs lazily on
every read, so a session whose timer ran out while nobody was watching is
finalized with exactly its planned focus time (the deterministic end the
user asked for when they started the timer).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import aiosqlite

from agntspace.infra.timezone import to_local

log = logging.getLogger(__name__)

STATES = ("running", "paused", "completed", "abandoned")

# Structural sanity bounds, not strategy: a session must be at least a
# minute and at most a day; the daily goal at most a day.
# arch:deterministic — schema-level input bounds
_MIN_MINUTES = 1
_MAX_MINUTES = 1440

# A paused session nobody resumed for a day is dead — finalize it as
# abandoned at its pause point instead of showing a zombie timer forever.
# arch:deterministic — staleness cutoff for orphaned sessions
_STALE_PAUSE_HOURS = 24

DEFAULT_DAILY_GOAL_MINUTES = 120

_SCHEMA = """
CREATE TABLE IF NOT EXISTS focus_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_slug TEXT NOT NULL DEFAULT '',
    task_title TEXT NOT NULL DEFAULT '',
    project TEXT NOT NULL DEFAULT '',
    planned_minutes INTEGER NOT NULL,
    started_at TEXT NOT NULL,
    ended_at TEXT,
    state TEXT NOT NULL DEFAULT 'running',
    paused_at TEXT,
    paused_seconds INTEGER NOT NULL DEFAULT 0,
    focus_seconds INTEGER,
    task_sequence INTEGER,
    note TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_focus_sessions_started ON focus_sessions(started_at);
CREATE INDEX IF NOT EXISTS idx_focus_sessions_state ON focus_sessions(state);
CREATE INDEX IF NOT EXISTS idx_focus_sessions_task ON focus_sessions(task_slug);
"""


class FocusService:
    """SQLite-backed focus-session tracker. All methods are async."""

    def __init__(
        self,
        db: aiosqlite.Connection,
        db_read: aiosqlite.Connection | None = None,
        activity_logger: object | None = None,
        settings_service: object | None = None,
        task_service: object | None = None,
        now_fn: Callable[[], datetime] | None = None,
    ) -> None:
        self._db = db
        self._db_read = db_read if db_read is not None else db
        self._activity = activity_logger
        self._settings = settings_service
        # Post-wired in main.py (constructed earlier in the lifespan than
        # TaskService) — lets completed sessions append a progress note to
        # the attached task.
        self._task_service = task_service
        # Injectable clock so tests drive the state machine deterministically.
        self._now = now_fn or (lambda: datetime.now(UTC))

    async def init_schema(self) -> None:
        await self._db.executescript(_SCHEMA)
        await self._db.commit()
        await self._migrate_task_sequence()

    async def _migrate_task_sequence(self) -> None:
        """Add + backfill ``task_sequence`` on vaults predating the ordinal.

        Idempotent and safe to run on every boot (the credential-migration
        convention): the ALTER is guarded on the column being absent, and the
        backfill only touches rows where the ordinal is still NULL. On a fresh
        vault both steps are no-ops.

        Backfill numbers each task's completed sessions in start order so
        history doesn't start at #1 today — the ordinal reads as the true
        count of times the user has sat down with that task.
        """
        async with self._db.execute("PRAGMA table_info(focus_sessions)") as cur:
            columns = {row["name"] for row in await cur.fetchall()}
        if "task_sequence" not in columns:
            await self._db.execute(
                "ALTER TABLE focus_sessions ADD COLUMN task_sequence INTEGER"
            )
            await self._db.commit()

        await self._db.execute(
            """UPDATE focus_sessions SET task_sequence = (
                   SELECT n FROM (
                       SELECT id, ROW_NUMBER() OVER (
                           PARTITION BY project, task_slug ORDER BY started_at, id
                       ) AS n
                       FROM focus_sessions
                       WHERE state = 'completed' AND task_slug != ''
                   ) AS seq WHERE seq.id = focus_sessions.id
               )
               WHERE state = 'completed' AND task_slug != ''
                 AND task_sequence IS NULL"""
        )
        await self._db.commit()

    # ── lifecycle ──

    async def start(
        self, planned_minutes: int, task_slug: str = "", note: str = "",
        project: str | None = None,
    ) -> dict:
        """Start a new session. Raises ValueError if one is already active."""
        try:
            planned_minutes = int(planned_minutes)
        except (TypeError, ValueError) as exc:
            raise ValueError("planned_minutes must be a whole number") from exc
        if not (_MIN_MINUTES <= planned_minutes <= _MAX_MINUTES):
            raise ValueError(
                f"planned_minutes must be between {_MIN_MINUTES} and {_MAX_MINUTES}"
            )
        await self._reconcile()
        active = await self._fetch_active_row()
        if active is not None:
            raise ValueError(
                "A focus session is already active — stop it before starting a new one"
            )

        task_slug = (task_slug or "").strip()
        task_title = ""
        project = (project or "").strip()
        if project and not task_slug:
            raise ValueError("Choose a task when specifying a project")
        if task_slug and self._task_service is not None:
            # Denormalize display fields at start time; the session record
            # stays readable even if the task is later renamed or deleted.
            # TaskService's legacy lookup picks the first match. Resolve an
            # unscoped request explicitly before allowing that lookup.
            if not project:
                tasks = await asyncio.to_thread(self._task_service.list_tasks)
                matches = [task for task in tasks if task["slug"] == task_slug]
                if len(matches) > 1:
                    raise ValueError("This task name exists in multiple projects; choose a project")
                if matches:
                    project = matches[0]["project"]
            doc = await asyncio.to_thread(
                self._task_service.get_task, task_slug, project=project or None,
            )
            if doc is None:
                raise ValueError("Task not found in the selected project; choose a current task")
            task_title = str(doc.metadata.get("title") or task_slug)
            project = str(doc.metadata.get("project") or project)

        now = self._now().isoformat()
        cur = await self._db.execute(
            """INSERT INTO focus_sessions
               (task_slug, task_title, project, planned_minutes, started_at, state, note)
               VALUES (?, ?, ?, ?, ?, 'running', ?)""",
            (task_slug, task_title, project, planned_minutes, now, note or ""),
        )
        await self._db.commit()
        session = await self._get_row(cur.lastrowid)
        self._emit(
            action="focus_session_started",
            summary=(
                f"Started a {planned_minutes}-minute focus session"
                + (f" on '{task_title or task_slug}'" if task_slug else "")
            ),
            details={"session_id": cur.lastrowid, "planned_minutes": planned_minutes,
                     "task_slug": task_slug, "project": project},
            importance="low",
        )
        return self._view(session)

    async def pause(self, session_id: int) -> dict:
        await self._reconcile()
        row = await self._require_row(session_id)
        if row["state"] != "running":
            raise ValueError(f"Cannot pause a session in state '{row['state']}'")
        await self._db.execute(
            "UPDATE focus_sessions SET state = 'paused', paused_at = ? WHERE id = ?",
            (self._now().isoformat(), session_id),
        )
        await self._db.commit()
        return self._view(await self._get_row(session_id))

    async def resume(self, session_id: int) -> dict:
        await self._reconcile()
        row = await self._require_row(session_id)
        if row["state"] != "paused":
            raise ValueError(f"Cannot resume a session in state '{row['state']}'")
        pause_span = self._seconds_between(row["paused_at"], self._now().isoformat())
        await self._db.execute(
            """UPDATE focus_sessions
               SET state = 'running', paused_at = NULL, paused_seconds = paused_seconds + ?
               WHERE id = ?""",
            (pause_span, session_id),
        )
        await self._db.commit()
        return self._view(await self._get_row(session_id))

    async def stop(self, session_id: int, outcome: str = "completed") -> dict:
        """Finalize a session. Idempotent: stopping a finalized session is a no-op.

        ``completed`` counts the elapsed focus time (capped at planned);
        ``abandoned`` records it but excludes it from daily totals.
        """
        if outcome not in ("completed", "abandoned"):
            raise ValueError(f"Invalid outcome: {outcome}")
        await self._reconcile()
        row = await self._require_row(session_id)
        if row["state"] in ("completed", "abandoned"):
            return self._view(row)

        now = self._now()
        elapsed = self._elapsed_seconds(row, now)
        focus_seconds = min(elapsed, int(row["planned_minutes"]) * 60)
        await self._db.execute(
            """UPDATE focus_sessions
               SET state = ?, ended_at = ?, paused_at = NULL, focus_seconds = ?
               WHERE id = ?""",
            (outcome, now.isoformat(), focus_seconds, session_id),
        )
        await self._db.commit()
        if outcome == "completed":
            await self._stamp_sequence(session_id, row["task_slug"], row["project"])
        row = await self._get_row(session_id)
        await self._on_finalized(row)
        return self._view(row)

    # ── reads ──

    async def get_active(self) -> dict | None:
        """The currently running/paused session, or None. Reconciles first.

        ``task_sequence`` on the returned session is PROVISIONAL — the number
        this session will carry if it completes. Abandoning releases it, so the
        next session on that task takes the same number. That's the ordinal
        being consistent with every other figure here, which counts completed
        work only.
        """
        await self._reconcile()
        row = await self._fetch_active_row()
        if row is None:
            return None
        view = self._view(row)
        if row["task_slug"]:
            view["task_sequence"] = await self._next_sequence(row["task_slug"], row["project"])
        return view

    async def history(
        self, limit: int = 20, offset: int = 0, task_slug: str | None = None,
        project: str | None = None,
    ) -> dict:
        """Finalized sessions, newest first — {items, total, has_more} (Rule 20)."""
        await self._reconcile()
        limit = max(1, min(int(limit), 500))
        offset = max(0, int(offset))
        where = "state IN ('completed', 'abandoned')"
        params: list = []
        if task_slug:
            where += " AND task_slug = ?"
            params.append(task_slug)
        if project is not None:
            where += " AND project = ?"
            params.append(project)
        # Rule 20: total from COUNT(*), never len() of the slice.
        async with self._db_read.execute(
            f"SELECT COUNT(*) AS n FROM focus_sessions WHERE {where}", params
        ) as cur:
            total = (await cur.fetchone())["n"]
        async with self._db_read.execute(
            f"""SELECT * FROM focus_sessions WHERE {where}
                ORDER BY started_at DESC LIMIT ? OFFSET ?""",
            [*params, limit, offset],
        ) as cur:
            rows = await cur.fetchall()
        return {
            "items": [self._view(r) for r in rows],
            "total": total,
            "has_more": offset + len(rows) < total,
        }

    async def stats(self) -> dict:
        """Daily-goal dashboard numbers: today/yesterday totals, streak, week."""
        await self._reconcile()
        goal_minutes = self.get_daily_goal()
        today = to_local(self._now()).date()

        # Bucket completed sessions by LOCAL start date. Volume is tiny
        # (a handful of rows per day), so Python-side bucketing beats
        # fighting timezone math in SQL over UTC-ISO text columns.
        horizon = (today - timedelta(days=400)).isoformat()
        day_seconds: dict[str, int] = {}
        async with self._db_read.execute(
            """SELECT started_at, focus_seconds FROM focus_sessions
               WHERE state = 'completed' AND focus_seconds IS NOT NULL
                 AND started_at >= ?""",
            (horizon,),
        ) as cur:
            async for row in cur:
                local_day = to_local(
                    datetime.fromisoformat(row["started_at"])
                ).date().isoformat()
                day_seconds[local_day] = day_seconds.get(local_day, 0) + int(
                    row["focus_seconds"]
                )

        goal_seconds = goal_minutes * 60
        streak = 0
        # Walk back from today; an unfinished today doesn't break the streak.
        probe = today
        if day_seconds.get(probe.isoformat(), 0) < goal_seconds:
            probe = probe - timedelta(days=1)
        while day_seconds.get(probe.isoformat(), 0) >= goal_seconds:
            streak += 1
            probe = probe - timedelta(days=1)

        week = []
        for i in range(6, -1, -1):
            d = (today - timedelta(days=i)).isoformat()
            week.append({"date": d, "seconds": day_seconds.get(d, 0)})

        async with self._db_read.execute(
            """SELECT COUNT(*) AS n FROM focus_sessions
               WHERE state = 'completed' AND started_at >= ?""",
            (self._local_day_start_utc(today).isoformat(),),
        ) as cur:
            sessions_today = (await cur.fetchone())["n"]

        active_row = await self._fetch_active_row()
        return {
            "daily_goal_minutes": goal_minutes,
            "today_seconds": day_seconds.get(today.isoformat(), 0),
            "yesterday_seconds": day_seconds.get(
                (today - timedelta(days=1)).isoformat(), 0
            ),
            "streak_days": streak,
            "sessions_today": sessions_today,
            "week": week,
            "active": self._view(active_row) if active_row is not None else None,
        }

    async def task_totals(self, task_slug: str, project: str | None = None) -> dict:
        """Focus effort attached to one task — true aggregates, both outcomes.

        ``sessions`` / ``seconds`` cover COMPLETED work and are what the
        headline numbers and the ordinal agree on. ``abandoned`` is the
        separate struggle signal — "sat down 8 times, finished 5" — kept as
        its own field rather than folded into the ordinal or the session
        count, so no number here ever carries two meanings (the reason
        `task_sequence` counts completions only; see decisions.md).

        Both counts are real `COUNT(*)`s over the filtered set, never a
        `len()` of a slice (Rule 20).
        Omitting project preserves the legacy cross-project aggregate; callers
        displaying one task must pass its project. Empty project selects only
        historical sessions whose project was not recorded.
        """
        where = "task_slug = ?"
        params = [task_slug]
        if project is not None:
            where += " AND project = ?"
            params.append(project)
        async with self._db_read.execute(
            f"""SELECT
                   COUNT(*) FILTER (WHERE state = 'completed') AS n,
                   COALESCE(SUM(focus_seconds) FILTER (WHERE state = 'completed'), 0) AS s,
                   COUNT(*) FILTER (WHERE state = 'abandoned') AS a
               FROM focus_sessions
               WHERE {where}""",
            params,
        ) as cur:
            row = await cur.fetchone()
        return {
            "task_slug": task_slug,
            "project": project,
            "sessions": row["n"],
            "seconds": row["s"],
            "abandoned": row["a"],
        }

    async def summary(self) -> dict:
        """Aggregate view for the focus_summary agent tool.

        Shares stats()/history()/task_totals() so the number the agent
        quotes and the number the UI shows can never disagree (Rule 25
        shared-path corollary).
        """
        stats = await self.stats()
        recent = await self.history(limit=5)
        # Top tasks by completed focus time, last 7 days (local).
        week_start = self._local_day_start_utc(
            to_local(self._now()).date() - timedelta(days=6)
        ).isoformat()
        async with self._db_read.execute(
            """SELECT project, task_slug, MAX(task_title) AS task_title,
                      COUNT(*) AS sessions, SUM(focus_seconds) AS seconds
               FROM focus_sessions
               WHERE state = 'completed' AND task_slug != '' AND started_at >= ?
               GROUP BY project, task_slug ORDER BY seconds DESC LIMIT 5""",
            (week_start,),
        ) as cur:
            top_tasks = [dict(r) for r in await cur.fetchall()]
        return {
            **stats,
            "top_tasks_7d": top_tasks,
            "recent_sessions": recent["items"],
            "total_sessions": recent["total"],
        }

    # ── daily goal (config.toml [focus], non-secret — Rule 7 compliant) ──

    def get_daily_goal(self) -> int:
        if self._settings is None:
            return DEFAULT_DAILY_GOAL_MINUTES
        try:
            value = int(
                self._settings.get_value(
                    "focus", "daily_goal_minutes", DEFAULT_DAILY_GOAL_MINUTES
                )
            )
        except (TypeError, ValueError):
            return DEFAULT_DAILY_GOAL_MINUTES
        return value if _MIN_MINUTES <= value <= _MAX_MINUTES else DEFAULT_DAILY_GOAL_MINUTES

    def set_daily_goal(self, minutes: int) -> int:
        minutes = int(minutes)
        if not (_MIN_MINUTES <= minutes <= _MAX_MINUTES):
            raise ValueError(
                f"daily_goal_minutes must be between {_MIN_MINUTES} and {_MAX_MINUTES}"
            )
        if self._settings is not None:
            self._settings.set_value("focus", "daily_goal_minutes", minutes)
        return minutes

    # ── internals ──

    async def _reconcile(self) -> None:
        """Lazily finalize sessions whose clock ran out while nobody watched.

        * running past its planned end → completed with exactly the planned
          focus time (the deterministic end of the timer the user started);
        * paused for > _STALE_PAUSE_HOURS → abandoned at its pause point.
        """
        now = self._now()
        async with self._db.execute(
            "SELECT * FROM focus_sessions WHERE state IN ('running', 'paused')"
        ) as cur:
            rows = await cur.fetchall()
        for row in rows:
            if row["state"] == "running":
                planned = int(row["planned_minutes"]) * 60
                elapsed = self._elapsed_seconds(row, now)
                if elapsed >= planned:
                    end = datetime.fromisoformat(row["started_at"]) + timedelta(
                        seconds=planned + int(row["paused_seconds"])
                    )
                    await self._db.execute(
                        """UPDATE focus_sessions
                           SET state = 'completed', ended_at = ?, focus_seconds = ?
                           WHERE id = ? AND state = 'running'""",
                        (end.isoformat(), planned, row["id"]),
                    )
                    await self._db.commit()
                    await self._stamp_sequence(row["id"], row["task_slug"], row["project"])
                    await self._on_finalized(await self._get_row(row["id"]))
            elif row["paused_at"] is not None:
                paused_for = self._seconds_between(row["paused_at"], now.isoformat())
                if paused_for >= _STALE_PAUSE_HOURS * 3600:
                    elapsed = self._elapsed_seconds(row, now)
                    await self._db.execute(
                        """UPDATE focus_sessions
                           SET state = 'abandoned', ended_at = ?, paused_at = NULL,
                               focus_seconds = ?
                           WHERE id = ? AND state = 'paused'""",
                        (row["paused_at"], min(elapsed, int(row["planned_minutes"]) * 60),
                         row["id"]),
                    )
                    await self._db.commit()
                    await self._on_finalized(await self._get_row(row["id"]))

    async def _on_finalized(self, row: aiosqlite.Row) -> None:
        """Platform-awareness seams for a finished session (Rule 13)."""
        minutes = round(int(row["focus_seconds"] or 0) / 60)
        task_bit = (
            f" on '{row['task_title'] or row['task_slug']}'" if row["task_slug"] else ""
        )
        completed = row["state"] == "completed"
        sequence = row["task_sequence"]
        seq_bit = f" (session #{sequence} on this task)" if sequence else ""
        self._emit(
            action=f"focus_session_{row['state']}",
            summary=(
                f"Focus session {row['state']}: {minutes} min{task_bit}{seq_bit}"
            ),
            details={
                "session_id": row["id"],
                "planned_minutes": row["planned_minutes"],
                "focus_seconds": row["focus_seconds"],
                "task_slug": row["task_slug"],
                "task_sequence": sequence,
                "project": row["project"],
            },
            importance="medium" if completed else "low",
        )
        if completed and row["task_slug"] and row["project"] and self._task_service is not None:
            # An old session without a recorded project stays in history. Do
            # not guess its owner and write into an unrelated current task.
            # Vault write — keep it off the event loop (sync-offload rule).

            try:
                # trust_reason: bookkeeping append — the user made the
                # decision when they started the timer, and finalization can
                # fire from GET-route reconciliation where no contract check
                # ran (same pattern as graph_persist).
                # The ordinal is the point of this note: without it the task
                # file accrues N identical lines that daily-memory synthesis
                # can only paraphrase, and the agent has no ground truth to
                # count from. Falls back to the unnumbered form if the stamp
                # somehow didn't land — a note is better than no note.
                label = (
                    f"Focus session #{sequence}: {minutes} min."
                    if sequence
                    else f"Focus session: {minutes} min."
                )
                await asyncio.to_thread(
                    self._task_service.add_progress,
                    row["task_slug"],
                    label,
                    project=row["project"],
                    trust_reason="focus_session_note",
                )
            except Exception:
                # Task may have been deleted/renamed since the session
                # started — the session record itself is the ledger.
                log.debug(
                    "Focus: progress note failed for task %s",
                    row["task_slug"],
                    exc_info=True,
                )

    def _emit(self, action: str, summary: str, details: dict, importance: str) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="user",
                action=action,
                summary=summary,
                details=details,
                importance=importance,
            )
        except Exception:
            log.debug("Focus: activity emit failed", exc_info=True)

    def _elapsed_seconds(self, row: aiosqlite.Row, now: datetime) -> int:
        """Focus time so far, excluding accumulated + current pause spans."""
        anchor = row["paused_at"] if row["state"] == "paused" else now.isoformat()
        raw = self._seconds_between(row["started_at"], anchor)
        return max(0, raw - int(row["paused_seconds"]))

    @staticmethod
    def _seconds_between(start_iso: str, end_iso: str) -> int:
        start = datetime.fromisoformat(start_iso)
        end = datetime.fromisoformat(end_iso)
        return max(0, int((end - start).total_seconds()))

    @staticmethod
    def _local_day_start_utc(local_day) -> datetime:  # noqa: ANN001
        """UTC instant when the given local calendar day began."""
        from agntspace.infra.timezone import get_tz

        return datetime.combine(local_day, datetime.min.time(), tzinfo=get_tz()).astimezone(UTC)

    async def _next_sequence(self, task_slug: str, project: str) -> int:
        """The ordinal the next completed session on ``task_slug`` will carry.

        ``MAX + 1`` rather than ``COUNT + 1`` so a number is never reused if a
        row is ever removed — a history row's "#4" has to stay true forever.
        Rows still in flight have a NULL ordinal and are ignored by MAX, so
        this is correct both as the stamp for a just-completed session and as
        the provisional number shown while one is running.
        """
        async with self._db_read.execute(
            """SELECT COALESCE(MAX(task_sequence), 0) + 1 AS n FROM focus_sessions
               WHERE task_slug = ? AND project = ? AND state = 'completed'
                 AND task_sequence IS NOT NULL""",
            (task_slug, project),
        ) as cur:
            return int((await cur.fetchone())["n"])

    async def _stamp_sequence(self, session_id: int, task_slug: str, project: str) -> None:
        """Assign the per-task ordinal to a session that just completed.

        No-op for sessions with no task attached — the ordinal answers "which
        session on THIS task", which is meaningless without one.

        Safe against races by construction rather than by locking: ``start()``
        refuses to open a session while any other is running or paused, so
        sessions on a task strictly serialize and two can never contend for
        the same number.
        """
        if not task_slug:
            return
        await self._db.execute(
            "UPDATE focus_sessions SET task_sequence = ? WHERE id = ?",
            (await self._next_sequence(task_slug, project), session_id),
        )
        await self._db.commit()

    async def _fetch_active_row(self) -> aiosqlite.Row | None:
        async with self._db_read.execute(
            """SELECT * FROM focus_sessions WHERE state IN ('running', 'paused')
               ORDER BY started_at DESC LIMIT 1"""
        ) as cur:
            return await cur.fetchone()

    async def _get_row(self, session_id: int) -> aiosqlite.Row:
        async with self._db.execute(
            "SELECT * FROM focus_sessions WHERE id = ?", (session_id,)
        ) as cur:
            return await cur.fetchone()

    async def _require_row(self, session_id: int) -> aiosqlite.Row:
        row = await self._get_row(session_id)
        if row is None:
            raise FileNotFoundError(f"Focus session not found: {session_id}")
        return row

    def _view(self, row: aiosqlite.Row) -> dict:
        """Serialize a row with server-computed elapsed/remaining seconds."""
        now = self._now()
        elapsed = (
            int(row["focus_seconds"])
            if row["focus_seconds"] is not None
            else self._elapsed_seconds(row, now)
        )
        planned_seconds = int(row["planned_minutes"]) * 60
        return {
            "id": row["id"],
            "task_slug": row["task_slug"],
            "task_title": row["task_title"],
            "project": row["project"],
            "planned_minutes": row["planned_minutes"],
            "started_at": row["started_at"],
            "ended_at": row["ended_at"],
            "state": row["state"],
            "paused_seconds": row["paused_seconds"],
            "elapsed_seconds": elapsed,
            "remaining_seconds": max(0, planned_seconds - elapsed),
            # Per-task ordinal. Stamped for completed sessions; NULL for
            # abandoned ones (they never consumed a number) and for sessions
            # with no task. ``get_active`` overlays the provisional number on
            # a running session.
            "task_sequence": row["task_sequence"],
            "note": row["note"],
        }

    async def retag_project(
        self,
        old_project: str,
        new_project: str,
        task_renames: dict[str, str] | None = None,
    ) -> dict[str, int]:
        """Move focus sessions off a project that was merged away.

        ``task_renames`` maps an old task slug to the slug it received
        when two task files collided. Those sessions are updated first,
        so the bulk project update does not leave them pointing at a
        file that no longer has that name. Returns measured counts.
        """
        if not old_project or not new_project or old_project == new_project:
            return {"sessions": 0, "tasks_renamed": 0}
        renames = {
            old: new for old, new in (task_renames or {}).items() if old and new and old != new
        }
        sessions = 0
        tasks_renamed = 0
        for old_task, new_task in renames.items():
            cursor = await self._db.execute(
                "UPDATE focus_sessions SET project = ?, task_slug = ? "
                "WHERE project = ? AND task_slug = ?",
                (new_project, new_task, old_project, old_task),
            )
            changed = max(0, cursor.rowcount)
            await cursor.close()
            tasks_renamed += changed
            sessions += changed
        cursor = await self._db.execute(
            "UPDATE focus_sessions SET project = ? WHERE project = ?",
            (new_project, old_project),
        )
        sessions += max(0, cursor.rowcount)
        await cursor.close()
        await self._db.commit()
        return {"sessions": sessions, "tasks_renamed": tasks_renamed}
