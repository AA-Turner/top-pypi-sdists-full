"""Conversation history persistence for Copilot v2.

Hosts the ``ThreadStore`` protocol plus an in-memory implementation (tests) and
a SQLite-backed implementation (production). Each stored record follows the
AG-UI Message shape and is keyed by ``thread_id``, so a turn can be rehydrated
verbatim from what was streamed to the client.

The SQLite store writes to the same database file as the v1 history store but in
its own ``thread_messages`` table, next to a ``copilot_threads`` table holding
per-thread metadata (owner, title, timestamps). WAL mode plus conservative
pragmas let the v1 and v2 writers share the file without tripping over each
other's locks.
"""

from __future__ import annotations

import asyncio
import json
import os
import sqlite3
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import (
    Any,
    Callable,
    Optional,
    Protocol,
    TypeVar,
    runtime_checkable,
)

import structlog
from pydantic import BaseModel, ConfigDict

from rasa.builder.sqlite_connection import open_sqlite_connection

structlogger = structlog.get_logger()

_T = TypeVar("_T")

_TITLE_MAX_CHARS = 60
_TITLE_ELLIPSIS = "..."


class ThreadInfo(BaseModel):
    """Metadata of one conversation thread.

    Every thread belongs to exactly one user, one agent and one branch.
    ``title`` stays ``None`` until the first user message arrives, and
    ``closed_at`` stays ``None`` until the thread's branch is discarded.
    """

    model_config = ConfigDict(frozen=True)

    id: str
    user_id: str
    agent_id: str
    title: Optional[str]
    branch: str
    created_at: float
    updated_at: float
    closed_at: Optional[float] = None


def can_use_thread(
    thread: ThreadInfo, caller_user_id: str, caller_agent_id: str
) -> bool:
    """Return whether the caller may read or run the thread.

    Only its owner may, and only on the agent the thread belongs to.
    """
    return thread.user_id == caller_user_id and thread.agent_id == caller_agent_id


def _now() -> float:
    """Return the current time in the same unit as ``thread_messages.created_at``."""
    return datetime.now(timezone.utc).timestamp()


def title_from_text(text: str) -> Optional[str]:
    """Derive a thread title from the first user message.

    Whitespace is collapsed and the result truncated to ``_TITLE_MAX_CHARS``
    characters, with an ellipsis appended when anything was cut. Returns
    ``None`` for blank text.
    """
    collapsed = " ".join(text.split())
    if not collapsed:
        return None
    if len(collapsed) <= _TITLE_MAX_CHARS:
        return collapsed
    return collapsed[:_TITLE_MAX_CHARS] + _TITLE_ELLIPSIS


@runtime_checkable
class ThreadStore(Protocol):
    """Async protocol for thread message stores.

    Implementations persist AG-UI messages keyed by ``thread_id``. Each message
    follows the AG-UI Message shape and may carry any combination of ``id``,
    ``role``, ``content``, ``toolCalls``, and ``toolCallId``.
    """

    async def get_messages(self, thread_id: str) -> list[dict[str, Any]]:
        """Return all stored messages for the given thread in insertion order."""
        ...

    async def append_message(self, thread_id: str, message: dict[str, Any]) -> None:
        """Append a single message, assigning an id if absent."""
        ...

    async def append_messages(
        self, thread_id: str, messages: list[dict[str, Any]]
    ) -> None:
        """Append multiple messages to the thread in order."""
        ...

    async def clear_thread(self, thread_id: str) -> None:
        """Remove all messages for a thread."""
        ...

    async def create_thread(
        self, user_id: str, agent_id: str, branch: str
    ) -> ThreadInfo:
        """Mint a new thread id and register it under ``user_id`` and ``agent_id``."""
        ...

    async def get_thread(self, thread_id: str) -> Optional[ThreadInfo]:
        """Return the thread's metadata, or ``None`` when it is unknown."""
        ...

    async def ensure_thread(
        self, thread_id: str, user_id: str, agent_id: str, branch: str
    ) -> ThreadInfo:
        """Register a client-chosen thread id if missing and return its metadata.

        An existing thread keeps its owner, agent and branch; the arguments
        only apply on insert. Appending messages never registers a
        thread, so callers claim one here.
        """
        ...

    async def list_threads(self, user_id: str, agent_id: str) -> list[ThreadInfo]:
        """Return ``user_id``'s open threads on ``agent_id``, newest first."""
        ...

    async def set_thread_branch(self, thread_id: str, branch: str) -> None:
        """Record the branch an existing thread works on; unknown ids are ignored."""
        ...

    async def close_branch_threads(self, agent_id: str, branch: str) -> None:
        """Close every open thread of ``agent_id`` on ``branch``, for all users.

        A closed thread keeps its history but is no longer listed.
        """
        ...

    async def move_branch_threads(
        self, agent_id: str, from_branch: str, to_branch: str
    ) -> None:
        """Move every open thread of ``agent_id`` from one branch to another.

        Applies to all users and leaves ``updated_at`` untouched.
        """
        ...


class InMemoryThreadStore:
    """In-memory message store keyed by ``thread_id``.

    Intentionally simple — use :class:`SQLiteThreadStore` for history that
    survives a restart. Handy as a test double and as a default when no durable
    store is configured.
    """

    def __init__(self) -> None:
        self._store: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self._threads: dict[str, ThreadInfo] = {}

    async def get_messages(self, thread_id: str) -> list[dict[str, Any]]:
        """Return a copy of all stored messages for the given thread."""
        return list(self._store[thread_id])

    async def append_message(self, thread_id: str, message: dict[str, Any]) -> None:
        """Append a single message to the thread, assigning an id if absent."""
        stored = _with_id(message)
        self._store[thread_id].append(stored)
        self._touch_thread(thread_id, [stored])

    async def append_messages(
        self, thread_id: str, messages: list[dict[str, Any]]
    ) -> None:
        """Append multiple messages to the thread in order."""
        for message in messages:
            await self.append_message(thread_id, message)

    async def clear_thread(self, thread_id: str) -> None:
        """Remove all messages for a thread."""
        self._store.pop(thread_id, None)

    async def create_thread(
        self, user_id: str, agent_id: str, branch: str
    ) -> ThreadInfo:
        """Mint a new thread id and register it under ``user_id`` and ``agent_id``."""
        thread = _new_thread(str(uuid.uuid4()), user_id, agent_id, branch)
        self._threads[thread.id] = thread
        return thread

    async def get_thread(self, thread_id: str) -> Optional[ThreadInfo]:
        """Return the thread's metadata, or ``None`` when it is unknown."""
        return self._threads.get(thread_id)

    async def ensure_thread(
        self, thread_id: str, user_id: str, agent_id: str, branch: str
    ) -> ThreadInfo:
        """Register a client-chosen thread id if missing, keeping its metadata."""
        existing = self._threads.get(thread_id)
        if existing is not None:
            return existing
        thread = _new_thread(thread_id, user_id, agent_id, branch)
        self._threads[thread_id] = thread
        return thread

    async def list_threads(self, user_id: str, agent_id: str) -> list[ThreadInfo]:
        """Return ``user_id``'s open threads on ``agent_id``, newest first."""
        owned = [
            thread
            for thread in self._threads.values()
            if thread.user_id == user_id
            and thread.agent_id == agent_id
            and thread.closed_at is None
        ]
        return sorted(owned, key=lambda thread: thread.updated_at, reverse=True)

    async def set_thread_branch(self, thread_id: str, branch: str) -> None:
        """Record the branch an existing thread works on; unknown ids are ignored."""
        thread = self._threads.get(thread_id)
        if thread is not None:
            self._threads[thread_id] = thread.model_copy(update={"branch": branch})

    async def close_branch_threads(self, agent_id: str, branch: str) -> None:
        """Close every open thread of ``agent_id`` on ``branch``, for all users."""
        self._update_open_threads(agent_id, branch, {"closed_at": _now()})

    async def move_branch_threads(
        self, agent_id: str, from_branch: str, to_branch: str
    ) -> None:
        """Move every open thread of ``agent_id`` from one branch to another."""
        self._update_open_threads(agent_id, from_branch, {"branch": to_branch})

    def _update_open_threads(
        self, agent_id: str, branch: str, update: dict[str, Any]
    ) -> None:
        for thread_id, thread in self._threads.items():
            if (
                thread.agent_id == agent_id
                and thread.branch == branch
                and thread.closed_at is None
            ):
                self._threads[thread_id] = thread.model_copy(update=update)

    def _touch_thread(self, thread_id: str, messages: list[dict[str, Any]]) -> None:
        """Bump ``updated_at`` and fill the title of an existing thread.

        A thread nobody registered stays unregistered: saving messages never
        creates one.
        """
        thread = self._threads.get(thread_id)
        if thread is None:
            return
        title = thread.title or _title_from_messages(messages)
        self._threads[thread_id] = thread.model_copy(
            update={"title": title, "updated_at": _now()}
        )


class SQLiteThreadStore:
    """SQLite-backed thread message store.

    Each AG-UI message is stored as a JSON blob in a single ``thread_messages``
    table, which preserves arbitrary fields (``toolCalls``, ``toolCallId``, ...)
    without schema migrations. All synchronous DB work runs via
    ``asyncio.to_thread`` so the event loop is never blocked.

    The store shares its database file with the v1 history store, so every
    connection opts into WAL mode plus conservative pragmas (``synchronous`` and
    ``busy_timeout``) to keep concurrent v1/v2 writers from colliding.
    """

    _TABLE = "thread_messages"
    _THREADS_TABLE = "copilot_threads"

    def __init__(self, db_path: str) -> None:
        # Fail fast on a missing/empty path: sqlite3.connect("") silently opens a
        # throwaway temp database and None raises an opaque TypeError deeper in,
        # so a misconfiguration would otherwise surface as "history vanished".
        if not db_path or not db_path.strip():
            raise ValueError(
                f"SQLiteThreadStore requires a non-empty database path; got "
                f"{db_path!r}."
            )
        self._db_path = db_path
        # A bare filename (no directory component) is valid — it resolves against
        # the cwd — so only create the parent directory when there is one.
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        self._init_db()

    def _drop_outdated_threads_table(self, conn: sqlite3.Connection) -> None:
        """Drop a threads table from before ``agent_id`` existed."""
        columns = conn.execute(f"PRAGMA table_info({self._THREADS_TABLE})").fetchall()
        if columns and "agent_id" not in {column[1] for column in columns}:
            conn.execute(f"DROP TABLE {self._THREADS_TABLE}")
            structlogger.info(
                "builder.copilot.thread_store.outdated_threads_table_dropped"
            )

    def _add_closed_at_column(self, conn: sqlite3.Connection) -> None:
        """Add ``closed_at`` to a threads table created before it existed."""
        columns = conn.execute(f"PRAGMA table_info({self._THREADS_TABLE})").fetchall()
        if "closed_at" not in {column[1] for column in columns}:
            conn.execute(f"ALTER TABLE {self._THREADS_TABLE} ADD COLUMN closed_at REAL")

    def _init_db(self) -> None:
        with open_sqlite_connection(self._db_path) as conn:
            self._drop_outdated_threads_table(conn)
            conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self._TABLE} (
                    id           INTEGER PRIMARY KEY AUTOINCREMENT,
                    thread_id    TEXT    NOT NULL,
                    message_id   TEXT    NOT NULL,
                    role         TEXT    NOT NULL,
                    message_json TEXT    NOT NULL,
                    created_at   REAL    NOT NULL
                )
                """
            )
            conn.execute(
                f"""
                CREATE INDEX IF NOT EXISTS idx_thread_time
                ON {self._TABLE}(thread_id, created_at, id)
                """
            )
            conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self._THREADS_TABLE} (
                    id         TEXT PRIMARY KEY,
                    user_id    TEXT NOT NULL,
                    agent_id   TEXT NOT NULL,
                    title      TEXT,
                    branch     TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    closed_at  REAL
                )
                """
            )
            conn.execute(
                f"""
                CREATE INDEX IF NOT EXISTS idx_threads_user_agent_updated
                ON {self._THREADS_TABLE}(user_id, agent_id, updated_at)
                """
            )
            self._add_closed_at_column(conn)
            conn.commit()

    def _read(self, thread_id: str) -> list[dict[str, Any]]:
        with open_sqlite_connection(self._db_path) as conn:
            cursor = conn.execute(
                f"""
                SELECT message_json
                FROM {self._TABLE}
                WHERE thread_id = ?
                ORDER BY created_at, id
                """,
                (thread_id,),
            )
            return [json.loads(row[0]) for row in cursor.fetchall()]

    def _write(self, thread_id: str, message: dict[str, Any]) -> None:
        self._write_many(thread_id, [message])

    def _write_many(self, thread_id: str, messages: list[dict[str, Any]]) -> None:
        """Insert every message for a turn in a single transaction.

        Writing the whole turn atomically means a mid-turn failure rolls back the
        earlier rows too, so the store never holds a truncated turn that no longer
        matches what was streamed to the client.
        """
        stored = [_with_id(message) for message in messages]
        rows = [
            (
                thread_id,
                str(msg["id"]),
                str(msg.get("role", "")),
                json.dumps(msg, ensure_ascii=False),
                _now(),
            )
            for msg in stored
        ]
        with open_sqlite_connection(self._db_path) as conn:
            try:
                conn.executemany(
                    f"""
                    INSERT INTO {self._TABLE}
                        (thread_id, message_id, role, message_json, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    rows,
                )
                self._touch_thread(conn, thread_id, _title_from_messages(stored))
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def _touch_thread(
        self, conn: sqlite3.Connection, thread_id: str, title: Optional[str]
    ) -> None:
        """Bump ``updated_at`` inside the caller's transaction.

        Only touches a thread that already has a row: saving messages never
        registers one. Fills the title once; a title that is already set is
        never overwritten.
        """
        conn.execute(
            f"""
            UPDATE {self._THREADS_TABLE}
            SET updated_at = ?, title = COALESCE(title, ?)
            WHERE id = ?
            """,
            (_now(), title, thread_id),
        )

    def _ensure_thread(
        self, thread_id: str, user_id: str, agent_id: str, branch: str
    ) -> ThreadInfo:
        self._insert_thread(thread_id, user_id, agent_id, branch)
        thread = self._select_thread(thread_id)
        if thread is None:
            raise RuntimeError(f"Thread {thread_id} vanished right after creation.")
        return thread

    def _insert_thread(
        self, thread_id: str, user_id: str, agent_id: str, branch: str
    ) -> None:
        now = _now()
        with open_sqlite_connection(self._db_path) as conn:
            conn.execute(
                f"""
                INSERT OR IGNORE INTO {self._THREADS_TABLE}
                    (id, user_id, agent_id, title, branch, created_at, updated_at)
                VALUES (?, ?, ?, NULL, ?, ?, ?)
                """,
                (thread_id, user_id, agent_id, branch, now, now),
            )
            conn.commit()

    def _select_thread(self, thread_id: str) -> Optional[ThreadInfo]:
        with open_sqlite_connection(self._db_path) as conn:
            row = conn.execute(
                f"""
                SELECT id, user_id, agent_id, title, branch, created_at, updated_at,
                       closed_at
                FROM {self._THREADS_TABLE}
                WHERE id = ?
                """,
                (thread_id,),
            ).fetchone()
        return _thread_from_row(row) if row is not None else None

    def _select_threads(self, user_id: str, agent_id: str) -> list[ThreadInfo]:
        with open_sqlite_connection(self._db_path) as conn:
            rows = conn.execute(
                f"""
                SELECT id, user_id, agent_id, title, branch, created_at, updated_at,
                       closed_at
                FROM {self._THREADS_TABLE}
                WHERE user_id = ? AND agent_id = ? AND closed_at IS NULL
                ORDER BY updated_at DESC
                """,
                (user_id, agent_id),
            ).fetchall()
        return [_thread_from_row(row) for row in rows]

    def _update_branch(self, thread_id: str, branch: str) -> None:
        with open_sqlite_connection(self._db_path) as conn:
            conn.execute(
                f"UPDATE {self._THREADS_TABLE} SET branch = ? WHERE id = ?",
                (branch, thread_id),
            )
            conn.commit()

    def _close_branch(self, agent_id: str, branch: str) -> None:
        with open_sqlite_connection(self._db_path) as conn:
            conn.execute(
                f"""
                UPDATE {self._THREADS_TABLE}
                SET closed_at = ?
                WHERE agent_id = ? AND branch = ? AND closed_at IS NULL
                """,
                (_now(), agent_id, branch),
            )
            conn.commit()

    def _move_branch(self, agent_id: str, from_branch: str, to_branch: str) -> None:
        with open_sqlite_connection(self._db_path) as conn:
            conn.execute(
                f"""
                UPDATE {self._THREADS_TABLE}
                SET branch = ?
                WHERE agent_id = ? AND branch = ? AND closed_at IS NULL
                """,
                (to_branch, agent_id, from_branch),
            )
            conn.commit()

    def _delete(self, thread_id: str) -> None:
        with open_sqlite_connection(self._db_path) as conn:
            conn.execute(
                f"DELETE FROM {self._TABLE} WHERE thread_id = ?",
                (thread_id,),
            )
            conn.commit()

    def _handle_missing_table(self, exc: sqlite3.OperationalError) -> bool:
        """Recreate the table when a read/write hit a dropped/wiped database."""
        if "no such table" in str(exc).lower():
            self._init_db()
            return True
        return False

    async def get_messages(self, thread_id: str) -> list[dict[str, Any]]:
        """Return all stored messages for the given thread in insertion order."""
        try:
            return await asyncio.to_thread(self._read, thread_id)
        except sqlite3.OperationalError as exc:
            if self._handle_missing_table(exc):
                return []
            raise

    async def append_message(self, thread_id: str, message: dict[str, Any]) -> None:
        """Append a single message to the thread."""
        try:
            await asyncio.to_thread(self._write, thread_id, message)
        except sqlite3.OperationalError as exc:
            if self._handle_missing_table(exc):
                await asyncio.to_thread(self._write, thread_id, message)
                return
            raise

    async def append_messages(
        self, thread_id: str, messages: list[dict[str, Any]]
    ) -> None:
        """Append all messages for a turn atomically (single transaction)."""
        if not messages:
            return
        try:
            await asyncio.to_thread(self._write_many, thread_id, messages)
        except sqlite3.OperationalError as exc:
            if self._handle_missing_table(exc):
                await asyncio.to_thread(self._write_many, thread_id, messages)
                return
            raise

    async def clear_thread(self, thread_id: str) -> None:
        """Remove all messages for a thread."""
        try:
            await asyncio.to_thread(self._delete, thread_id)
        except sqlite3.OperationalError as exc:
            if self._handle_missing_table(exc):
                return
            raise

    async def create_thread(
        self, user_id: str, agent_id: str, branch: str
    ) -> ThreadInfo:
        """Mint a new thread id and register it under ``user_id`` and ``agent_id``."""
        return await self._run_recovering(
            self._ensure_thread, str(uuid.uuid4()), user_id, agent_id, branch
        )

    async def get_thread(self, thread_id: str) -> Optional[ThreadInfo]:
        """Return the thread's metadata, or ``None`` when it is unknown."""
        return await self._run_recovering(self._select_thread, thread_id)

    async def ensure_thread(
        self, thread_id: str, user_id: str, agent_id: str, branch: str
    ) -> ThreadInfo:
        """Register a client-chosen thread id if missing, keeping its metadata."""
        return await self._run_recovering(
            self._ensure_thread, thread_id, user_id, agent_id, branch
        )

    async def list_threads(self, user_id: str, agent_id: str) -> list[ThreadInfo]:
        """Return ``user_id``'s open threads on ``agent_id``, newest first."""
        return await self._run_recovering(self._select_threads, user_id, agent_id)

    async def set_thread_branch(self, thread_id: str, branch: str) -> None:
        """Record the branch an existing thread works on; unknown ids are ignored."""
        await self._run_recovering(self._update_branch, thread_id, branch)

    async def close_branch_threads(self, agent_id: str, branch: str) -> None:
        """Close every open thread of ``agent_id`` on ``branch``, for all users."""
        await self._run_recovering(self._close_branch, agent_id, branch)

    async def move_branch_threads(
        self, agent_id: str, from_branch: str, to_branch: str
    ) -> None:
        """Move every open thread of ``agent_id`` from one branch to another."""
        await self._run_recovering(self._move_branch, agent_id, from_branch, to_branch)

    async def _run_recovering(self, func: Callable[..., _T], *args: Any) -> _T:
        """Run blocking DB work off the loop, retrying once after table recovery."""
        try:
            return await asyncio.to_thread(func, *args)
        except sqlite3.OperationalError as exc:
            if self._handle_missing_table(exc):
                return await asyncio.to_thread(func, *args)
            raise


def _new_thread(thread_id: str, user_id: str, agent_id: str, branch: str) -> ThreadInfo:
    """Return the metadata of a thread created now, still without a title."""
    now = _now()
    return ThreadInfo(
        id=thread_id,
        user_id=user_id,
        agent_id=agent_id,
        title=None,
        branch=branch,
        created_at=now,
        updated_at=now,
    )


def _thread_from_row(row: tuple[Any, ...]) -> ThreadInfo:
    """Build thread metadata from a row selected in ``ThreadInfo`` field order."""
    (
        thread_id,
        user_id,
        agent_id,
        title,
        branch,
        created_at,
        updated_at,
        closed_at,
    ) = row
    return ThreadInfo(
        id=thread_id,
        user_id=user_id,
        agent_id=agent_id,
        title=title,
        branch=branch,
        created_at=created_at,
        updated_at=updated_at,
        closed_at=closed_at,
    )


def _title_from_messages(messages: list[dict[str, Any]]) -> Optional[str]:
    """Return the title derived from the first non-blank user text, if any."""
    for message in messages:
        content = message.get("content")
        if message.get("role") == "user" and isinstance(content, str):
            title = title_from_text(content)
            if title is not None:
                return title
    return None


def _with_id(message: dict[str, Any]) -> dict[str, Any]:
    """Return a shallow copy of ``message`` with an ``id`` guaranteed to be set."""
    msg = dict(message)
    if not msg.get("id"):
        msg["id"] = uuid.uuid4().hex
    return msg
