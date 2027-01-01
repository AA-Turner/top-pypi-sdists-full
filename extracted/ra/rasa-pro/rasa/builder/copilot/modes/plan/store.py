"""Durable storage for agent build plans.

Mirrors :mod:`rasa.builder.copilot.pydantic_ai.thread_store`: SQLite with WAL
mode plus conservative pragmas so this store's writers share the Copilot
history database file without tripping over v1/v2's own locks. Revisions are
insert-only — a plan is never overwritten, only appended to — so the full
edit history (planner runs and direct user edits alike) survives a restart.
"""

from __future__ import annotations

import asyncio
import os
import sqlite3
import uuid
from datetime import datetime, timezone

from rasa.builder.copilot.modes.plan.models import (
    PLANNER_REVISION_SOURCE,
    AgentPlanRecord,
    PlanRevision,
    PlanStatus,
)
from rasa.builder.copilot.subagents.agent_build_plan import AgentBuildPlan
from rasa.builder.sqlite_connection import open_sqlite_connection

# The one place that says which status moves exist: ``set_status`` refuses any
# move not listed here. Approve and the build job each take one edge; discard
# also clears an approved or building plan once its build stopped (actions.py).
# ``BUILT`` and ``DISCARDED`` have no outgoing edges — once there, a plan is done.
_ALLOWED_TRANSITIONS: dict[PlanStatus, set[PlanStatus]] = {
    PlanStatus.DRAFT: {PlanStatus.APPROVED, PlanStatus.DISCARDED},
    PlanStatus.APPROVED: {PlanStatus.BUILDING, PlanStatus.FAILED, PlanStatus.DISCARDED},
    PlanStatus.BUILDING: {PlanStatus.BUILT, PlanStatus.FAILED, PlanStatus.DISCARDED},
    PlanStatus.BUILT: set(),
    PlanStatus.FAILED: {PlanStatus.DISCARDED},
    PlanStatus.DISCARDED: set(),
}

# `_build_record` reads the plan columns first, then the revision columns.
_PLAN_COLUMNS = (
    "p.plan_id, p.agent_id, p.status, p.prompt, p.job_id, p.thread_id, "
    "p.created_at, p.updated_at"
)
_REVISION_COLUMNS = "r.revision, r.source, r.plan_json, r.created_at"

# A plan in a thread stays unfinished, and holds its thread and agent, until it
# is built or discarded. ``OPEN_PLAN_STATUSES`` is narrower: what the user can
# still act on.
_UNFINISHED_WITH_THREAD = (
    f"status NOT IN ('{PlanStatus.BUILT.value}', "
    f"'{PlanStatus.DISCARDED.value}') AND thread_id IS NOT NULL"
)


def _check_transition_allowed(current: PlanStatus, target: PlanStatus) -> None:
    if target not in _ALLOWED_TRANSITIONS[current]:
        raise InvalidPlanTransitionError(
            f"Cannot transition plan from {current.value!r} to {target.value!r}."
        )


class InvalidPlanTransitionError(ValueError):
    """Raised when a status transition isn't in the allowed-transitions map."""


class PlanNotFoundError(KeyError):
    """Raised when a plan id has no record in the store."""


class OpenPlanExistsError(ValueError):
    """Raised when the thread or the agent already has an open plan."""


class StaleRevisionError(ValueError):
    """Raised when a new revision is based on one that is no longer the latest."""


class SQLitePlanStore:
    """SQLite-backed agent plan store.

    Two tables: ``agent_plans`` holds the mutable record (status, prompt,
    message history, job id), ``agent_plan_revisions`` is an insert-only log
    of every plan snapshot. All synchronous DB work runs via
    ``asyncio.to_thread``.
    """

    _PLANS_TABLE = "agent_plans"
    _REVISIONS_TABLE = "agent_plan_revisions"
    _PLAN_THREADS_TABLE = "agent_plan_threads"

    def __init__(self, db_path: str) -> None:
        if not db_path or not db_path.strip():
            raise ValueError(
                f"SQLitePlanStore requires a non-empty database path; got "
                f"{db_path!r}."
            )
        self._db_path = db_path
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with open_sqlite_connection(self._db_path) as conn:
            conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self._PLANS_TABLE} (
                    plan_id      TEXT PRIMARY KEY,
                    agent_id     TEXT NOT NULL DEFAULT '',
                    status       TEXT NOT NULL,
                    prompt       TEXT NOT NULL,
                    messages_json TEXT,
                    job_id       TEXT,
                    thread_id    TEXT,
                    created_at   TEXT NOT NULL,
                    updated_at   TEXT NOT NULL
                )
                """
            )
            conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self._REVISIONS_TABLE} (
                    plan_id    TEXT NOT NULL,
                    revision   INTEGER NOT NULL,
                    source     TEXT NOT NULL,
                    plan_json  TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (plan_id, revision)
                )
                """
            )
            conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self._PLAN_THREADS_TABLE} (
                    agent_id  TEXT NOT NULL,
                    user_id   TEXT NOT NULL,
                    thread_id TEXT NOT NULL,
                    PRIMARY KEY (agent_id, user_id)
                )
                """
            )
            # Older databases do not have these columns yet.
            columns = {
                row[1]
                for row in conn.execute(f"PRAGMA table_info({self._PLANS_TABLE})")
            }
            for column, definition in (
                ("agent_id", "TEXT NOT NULL DEFAULT ''"),
                ("thread_id", "TEXT"),
            ):
                if column not in columns:
                    conn.execute(
                        f"ALTER TABLE {self._PLANS_TABLE} "
                        f"ADD COLUMN {column} {definition}"
                    )
            conn.execute(
                f"CREATE UNIQUE INDEX IF NOT EXISTS agent_plans_one_open_per_thread "
                f"ON {self._PLANS_TABLE} (thread_id) WHERE {_UNFINISHED_WITH_THREAD}"
            )
            conn.execute(
                f"CREATE UNIQUE INDEX IF NOT EXISTS agent_plans_one_open_per_agent "
                f"ON {self._PLANS_TABLE} (agent_id) WHERE {_UNFINISHED_WITH_THREAD}"
            )
            conn.commit()

    def _create_plan(
        self,
        plan_id: str,
        agent_id: str,
        prompt: str,
        plan: AgentBuildPlan,
        thread_id: str | None,
    ) -> AgentPlanRecord:
        now = _now_iso()
        with open_sqlite_connection(self._db_path) as conn:
            try:
                conn.execute(
                    f"""
                    INSERT INTO {self._PLANS_TABLE}
                        (plan_id, agent_id, status, prompt, messages_json,
                         job_id, thread_id, created_at, updated_at)
                    VALUES (?, ?, ?, ?, NULL, NULL, ?, ?, ?)
                    """,
                    (
                        plan_id,
                        agent_id,
                        PlanStatus.DRAFT.value,
                        prompt,
                        thread_id,
                        now,
                        now,
                    ),
                )
                conn.execute(
                    f"""
                    INSERT INTO {self._REVISIONS_TABLE}
                        (plan_id, revision, source, plan_json, created_at)
                    VALUES (?, 1, ?, ?, ?)
                    """,
                    (plan_id, PLANNER_REVISION_SOURCE, plan.model_dump_json(), now),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                conn.rollback()
                if thread_id is None or not self._open_plan_exists(
                    conn, agent_id, thread_id
                ):
                    raise
                raise OpenPlanExistsError(
                    "The thread or the agent already has an open plan."
                ) from exc
            except Exception:
                conn.rollback()
                raise
        record = self._get_plan(plan_id)
        if record is None:
            raise PlanNotFoundError(plan_id)
        return record

    def _open_plan_exists(
        self, conn: sqlite3.Connection, agent_id: str, thread_id: str
    ) -> bool:
        row = conn.execute(
            f"SELECT 1 FROM {self._PLANS_TABLE} WHERE {_UNFINISHED_WITH_THREAD} "
            f"AND (thread_id = ? OR agent_id = ?) LIMIT 1",
            (thread_id, agent_id),
        ).fetchone()
        return row is not None

    def _get_plan(self, plan_id: str) -> AgentPlanRecord | None:
        with open_sqlite_connection(self._db_path) as conn:
            plan_row = conn.execute(
                f"SELECT {_PLAN_COLUMNS} FROM {self._PLANS_TABLE} p "
                f"WHERE p.plan_id = ?",
                (plan_id,),
            ).fetchone()
            if plan_row is None:
                return None
            revision_row = conn.execute(
                f"SELECT {_REVISION_COLUMNS} FROM {self._REVISIONS_TABLE} r "
                f"WHERE r.plan_id = ? ORDER BY r.revision DESC LIMIT 1",
                (plan_id,),
            ).fetchone()
        if revision_row is None:
            return None
        return _build_record(*plan_row, *revision_row)

    def _get_revision(self, plan_id: str, revision: int) -> PlanRevision | None:
        with open_sqlite_connection(self._db_path) as conn:
            row = conn.execute(
                f"""
                SELECT revision, source, plan_json, created_at
                FROM {self._REVISIONS_TABLE}
                WHERE plan_id = ? AND revision = ?
                """,
                (plan_id, revision),
            ).fetchone()
        if row is None:
            return None
        revision_number, source, plan_json, created_at = row
        return PlanRevision(
            revision=revision_number,
            source=source,
            plan=AgentBuildPlan.model_validate_json(plan_json),
            created_at=datetime.fromisoformat(created_at),
        )

    def _list_plans(self, agent_id: str) -> list[AgentPlanRecord]:
        return self._agent_plans(
            agent_id, "p.status != ?", (PlanStatus.DISCARDED.value,)
        )

    def _list_unfinished_plans(self, agent_id: str) -> list[AgentPlanRecord]:
        return self._agent_plans(agent_id, _UNFINISHED_WITH_THREAD, ())

    def _get_thread_plan(self, agent_id: str, thread_id: str) -> AgentPlanRecord | None:
        records = self._agent_plans(
            agent_id, f"{_UNFINISHED_WITH_THREAD} AND p.thread_id = ?", (thread_id,)
        )
        return records[0] if records else None

    def _agent_plans(
        self, agent_id: str, condition: str, parameters: tuple[str, ...]
    ) -> list[AgentPlanRecord]:
        """Return the agent's plans that meet ``condition``, newest updated first."""
        with open_sqlite_connection(self._db_path) as conn:
            rows = conn.execute(
                f"""
                SELECT {_PLAN_COLUMNS}, {_REVISION_COLUMNS}
                FROM {self._PLANS_TABLE} p
                JOIN {self._REVISIONS_TABLE} r ON r.plan_id = p.plan_id
                WHERE p.agent_id = ?
                  AND {condition}
                  AND r.revision = (
                      SELECT MAX(revision) FROM {self._REVISIONS_TABLE}
                      WHERE plan_id = p.plan_id
                  )
                ORDER BY p.updated_at DESC
                """,
                (agent_id, *parameters),
            ).fetchall()
        return [_build_record(*row) for row in rows]

    def _add_revision(
        self,
        plan_id: str,
        plan: AgentBuildPlan,
        source: str,
        base_revision: int | None,
    ) -> AgentPlanRecord:
        now = _now_iso()
        with open_sqlite_connection(self._db_path) as conn:
            # Claiming the write lock with this UPDATE before the MAX(revision)
            # read below is what makes the next-revision number race-free: a
            # concurrent add_revision blocks on this row until we commit or
            # roll back, instead of both readers computing the same number.
            cursor = conn.execute(
                f"UPDATE {self._PLANS_TABLE} SET updated_at = ? "
                f"WHERE plan_id = ? AND status = ?",
                (now, plan_id, PlanStatus.DRAFT.value),
            )
            if cursor.rowcount == 0:
                conn.rollback()
                exists = conn.execute(
                    f"SELECT 1 FROM {self._PLANS_TABLE} WHERE plan_id = ?",
                    (plan_id,),
                ).fetchone()
                if exists is None:
                    raise PlanNotFoundError(plan_id)
                raise InvalidPlanTransitionError(f"Plan {plan_id!r} is not a draft.")
            try:
                row = conn.execute(
                    f"SELECT MAX(revision) FROM {self._REVISIONS_TABLE} "
                    f"WHERE plan_id = ?",
                    (plan_id,),
                ).fetchone()
                if row is None or row[0] is None:
                    raise PlanNotFoundError(plan_id)
                latest_revision = row[0]
                if base_revision is not None and latest_revision != base_revision:
                    raise StaleRevisionError(
                        f"Plan {plan_id!r} is at revision {latest_revision}, "
                        f"not {base_revision}."
                    )
                next_revision = latest_revision + 1
                conn.execute(
                    f"""
                    INSERT INTO {self._REVISIONS_TABLE}
                        (plan_id, revision, source, plan_json, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (plan_id, next_revision, source, plan.model_dump_json(), now),
                )
                conn.commit()
            except Exception:
                conn.rollback()
                raise
        record = self._get_plan(plan_id)
        if record is None:
            raise PlanNotFoundError(plan_id)
        return record

    def _set_status(
        self, plan_id: str, status: PlanStatus, expected: PlanStatus | None
    ) -> AgentPlanRecord:
        with open_sqlite_connection(self._db_path) as conn:
            row = conn.execute(
                f"SELECT status FROM {self._PLANS_TABLE} WHERE plan_id = ?",
                (plan_id,),
            ).fetchone()
            if row is None:
                raise PlanNotFoundError(plan_id)
            current_status = PlanStatus(row[0])
            if expected is not None and current_status != expected:
                raise InvalidPlanTransitionError(
                    f"Plan {plan_id!r} is {current_status.value}, "
                    f"not {expected.value}."
                )
            _check_transition_allowed(current_status, status)
            cursor = conn.execute(
                f"UPDATE {self._PLANS_TABLE} SET status = ?, updated_at = ? "
                f"WHERE plan_id = ? AND status = ?",
                (status.value, _now_iso(), plan_id, current_status.value),
            )
            if cursor.rowcount == 0:
                # Another writer moved the plan between the read and the write.
                conn.rollback()
                raise InvalidPlanTransitionError(
                    f"Plan {plan_id!r} changed status concurrently."
                )
            conn.commit()
        record = self._get_plan(plan_id)
        if record is None:
            raise PlanNotFoundError(plan_id)
        return record

    def approve_draft(
        self, conn: sqlite3.Connection, plan_id: str, revision: int, job_id: str
    ) -> None:
        """Approve a draft plan at ``revision`` for ``job_id``, on one connection.

        Meant as the job runner's ``in_transaction`` hook, so the approval
        commits only together with the build job's row, and only while
        ``revision`` is still the plan's latest.

        Raises:
            InvalidPlanTransitionError: If the plan is not a draft.
            StaleRevisionError: If the plan has a newer revision.
        """
        latest_revision = (
            f"(SELECT MAX(revision) FROM {self._REVISIONS_TABLE} WHERE plan_id = ?)"
        )
        cursor = conn.execute(
            f"UPDATE {self._PLANS_TABLE} SET status = ?, job_id = ?, updated_at = ? "
            f"WHERE plan_id = ? AND status = ? AND ? = {latest_revision}",
            (
                PlanStatus.APPROVED.value,
                job_id,
                _now_iso(),
                plan_id,
                PlanStatus.DRAFT.value,
                revision,
                plan_id,
            ),
        )
        if cursor.rowcount == 0:
            raise self._approval_refusal(conn, plan_id, revision)

    def _approval_refusal(
        self, conn: sqlite3.Connection, plan_id: str, revision: int
    ) -> ValueError:
        row = conn.execute(
            f"SELECT p.status, (SELECT MAX(revision) FROM {self._REVISIONS_TABLE} "
            f"WHERE plan_id = p.plan_id) FROM {self._PLANS_TABLE} p "
            f"WHERE p.plan_id = ?",
            (plan_id,),
        ).fetchone()
        if row is not None and row[0] == PlanStatus.DRAFT.value:
            return StaleRevisionError(
                f"Plan {plan_id!r} is at revision {row[1]}, not {revision}."
            )
        return InvalidPlanTransitionError(f"Plan {plan_id!r} is not a draft.")

    def _set_messages(self, plan_id: str, messages_json: bytes) -> None:
        with open_sqlite_connection(self._db_path) as conn:
            cursor = conn.execute(
                f"UPDATE {self._PLANS_TABLE} SET messages_json = ? WHERE plan_id = ?",
                (messages_json.decode("utf-8"), plan_id),
            )
            if cursor.rowcount == 0:
                conn.rollback()
                raise PlanNotFoundError(plan_id)
            conn.commit()

    def _get_messages(self, plan_id: str) -> bytes | None:
        with open_sqlite_connection(self._db_path) as conn:
            row = conn.execute(
                f"SELECT messages_json FROM {self._PLANS_TABLE} WHERE plan_id = ?",
                (plan_id,),
            ).fetchone()
        if row is None:
            raise PlanNotFoundError(plan_id)
        return row[0].encode("utf-8") if row[0] is not None else None

    def _set_plan_thread(self, agent_id: str, user_id: str, thread_id: str) -> None:
        with open_sqlite_connection(self._db_path) as conn:
            conn.execute(
                f"INSERT INTO {self._PLAN_THREADS_TABLE} "
                f"(agent_id, user_id, thread_id) VALUES (?, ?, ?) "
                f"ON CONFLICT (agent_id, user_id) "
                f"DO UPDATE SET thread_id = excluded.thread_id",
                (agent_id, user_id, thread_id),
            )
            conn.commit()

    def _get_plan_thread(self, agent_id: str, user_id: str) -> str | None:
        with open_sqlite_connection(self._db_path) as conn:
            row = conn.execute(
                f"SELECT thread_id FROM {self._PLAN_THREADS_TABLE} "
                f"WHERE agent_id = ? AND user_id = ?",
                (agent_id, user_id),
            ).fetchone()
        return row[0] if row else None

    def _clear_plan_thread(self, agent_id: str, user_id: str, thread_id: str) -> None:
        with open_sqlite_connection(self._db_path) as conn:
            conn.execute(
                f"DELETE FROM {self._PLAN_THREADS_TABLE} "
                f"WHERE agent_id = ? AND user_id = ? AND thread_id = ?",
                (agent_id, user_id, thread_id),
            )
            conn.commit()

    async def create_plan(
        self,
        plan_id: str,
        agent_id: str,
        prompt: str,
        plan: AgentBuildPlan,
        thread_id: str | None = None,
    ) -> AgentPlanRecord:
        """Create a new plan, writing revision 1 with source ``"planner"``.

        Raises:
            OpenPlanExistsError: If ``thread_id`` already has an open plan, or
                the agent already has an open new-agent plan in a thread.
        """
        return await asyncio.to_thread(
            self._create_plan, plan_id, agent_id, prompt, plan, thread_id
        )

    async def get_plan(self, plan_id: str) -> AgentPlanRecord | None:
        """Return the plan joined with its latest revision, or ``None``."""
        return await asyncio.to_thread(self._get_plan, plan_id)

    async def list_plans(self, agent_id: str) -> list[AgentPlanRecord]:
        """Return the agent's non-discarded plans, newest updated first."""
        return await asyncio.to_thread(self._list_plans, agent_id)

    async def list_unfinished_plans(self, agent_id: str) -> list[AgentPlanRecord]:
        """Return the agent's plans in threads that are not built or discarded."""
        return await asyncio.to_thread(self._list_unfinished_plans, agent_id)

    async def get_thread_plan(
        self, agent_id: str, thread_id: str
    ) -> AgentPlanRecord | None:
        """Return the thread's plan that is not built or discarded, or ``None``.

        A thread holds at most one such plan, which the unique index enforces.
        """
        return await asyncio.to_thread(self._get_thread_plan, agent_id, thread_id)

    async def get_revision(self, plan_id: str, revision: int) -> PlanRevision | None:
        """Return one specific revision of a plan, or ``None`` if missing."""
        return await asyncio.to_thread(self._get_revision, plan_id, revision)

    async def add_revision(
        self,
        plan_id: str,
        plan: AgentBuildPlan,
        source: str,
        base_revision: int | None = None,
    ) -> AgentPlanRecord:
        """Insert a new revision row and return the updated record.

        Args:
            plan_id: The plan to revise.
            plan: The new revision's plan.
            source: Who made the revision, for example ``"planner"``.
            base_revision: The revision ``plan`` was made from. When given,
                the write fails unless it is still the latest revision, so a
                slow writer cannot replace a newer edit.

        Raises:
            PlanNotFoundError: If no plan exists for ``plan_id``.
            InvalidPlanTransitionError: If the plan is not a draft. Only draft
                plans accept new revisions, since an approved or building plan
                is already pinned to a specific revision for its build.
            StaleRevisionError: If ``base_revision`` is not the latest revision.
        """
        return await asyncio.to_thread(
            self._add_revision, plan_id, plan, source, base_revision
        )

    async def set_status(
        self, plan_id: str, status: PlanStatus, expected: PlanStatus | None = None
    ) -> AgentPlanRecord:
        """Move the plan to ``status`` along one edge of the transition map.

        The read of the current status and the write happen together, so a
        caller that read the status earlier cannot overwrite a newer one.
        ``expected`` is the status the caller read: the move is refused if the
        plan has moved on since.

        Raises:
            InvalidPlanTransitionError: If the move is not in the map, or the
                plan is no longer at ``expected``.
        """
        return await asyncio.to_thread(self._set_status, plan_id, status, expected)

    async def set_messages(self, plan_id: str, messages_json: bytes) -> None:
        """Store the serialized pydantic-ai message history for a plan."""
        await asyncio.to_thread(self._set_messages, plan_id, messages_json)

    async def get_messages(self, plan_id: str) -> bytes | None:
        """Return the stored serialized message history, or ``None``."""
        return await asyncio.to_thread(self._get_messages, plan_id)

    async def set_plan_thread(
        self, agent_id: str, user_id: str, thread_id: str
    ) -> None:
        """Record ``thread_id`` as the user's plan thread for the agent."""
        await asyncio.to_thread(self._set_plan_thread, agent_id, user_id, thread_id)

    async def get_plan_thread(self, agent_id: str, user_id: str) -> str | None:
        """Return the user's plan thread for the agent, or ``None``."""
        return await asyncio.to_thread(self._get_plan_thread, agent_id, user_id)

    async def clear_plan_thread(
        self, agent_id: str, user_id: str, thread_id: str
    ) -> None:
        """Forget the user's plan thread, but only if it is still ``thread_id``."""
        await asyncio.to_thread(self._clear_plan_thread, agent_id, user_id, thread_id)


def new_plan_id() -> str:
    """Return a fresh random plan id."""
    return uuid.uuid4().hex


def open_agent_plan_store() -> SQLitePlanStore:
    """Open the agent plan store against the shared Copilot history database.

    Local import keeps the config module (and its env-var reads) out of this
    module's import-time dependencies, mirroring
    ``thread_history.open_copilot_thread_store``.
    """
    from rasa.builder import config as builder_config

    return SQLitePlanStore(builder_config.COPILOT_HISTORY_SQLITE_PATH)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _build_record(
    plan_id: str,
    agent_id: str,
    status: str,
    prompt: str,
    job_id: str | None,
    thread_id: str | None,
    created_at: str,
    updated_at: str,
    revision: int,
    source: str,
    plan_json: str,
    revision_created_at: str,
) -> AgentPlanRecord:
    return AgentPlanRecord(
        plan_id=plan_id,
        agent_id=agent_id,
        status=PlanStatus(status),
        prompt=prompt,
        latest_revision=PlanRevision(
            revision=revision,
            source=source,
            plan=AgentBuildPlan.model_validate_json(plan_json),
            created_at=datetime.fromisoformat(revision_created_at),
        ),
        job_id=job_id,
        thread_id=thread_id,
        created_at=datetime.fromisoformat(created_at),
        updated_at=datetime.fromisoformat(updated_at),
    )
