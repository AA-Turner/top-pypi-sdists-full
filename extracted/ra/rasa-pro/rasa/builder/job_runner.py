"""Builder jobs that persist their events, so any number of readers can replay them.

Each event goes to the ``job_events`` log first and to live readers second,
under one lock for each job, so a reader that replays the log and then follows
the live events sees every ``seq`` once and in order. The tables live in the
Copilot history database next to the thread and plan stores.
"""

from __future__ import annotations

import asyncio
import json
import os
import sqlite3
import uuid
from collections import Counter, defaultdict
from contextlib import asynccontextmanager, contextmanager, suppress
from datetime import datetime, timezone
from enum import Enum
from typing import (
    TYPE_CHECKING,
    Any,
    AsyncGenerator,
    AsyncIterator,
    Awaitable,
    Callable,
    Generator,
    Optional,
    Protocol,
    TypeVar,
)

import structlog
from pydantic import BaseModel, ConfigDict

from rasa.builder.sqlite_connection import open_sqlite_connection

if TYPE_CHECKING:
    from rasa.builder.copilot.pydantic_ai.custom_events import CustomEventOutput

structlogger = structlog.get_logger()

_Result = TypeVar("_Result")

WorkspaceKey = tuple[str, str]
TransactionHook = Callable[[sqlite3.Connection, "JobRecord"], None]

JOB_FAILED_EVENT = "job_failed"
JOB_INTERRUPTED_EVENT = "job_interrupted"
HEARTBEAT_EVENT = "heartbeat"
HEARTBEAT_INTERVAL_SECONDS = 15.0
_RUNNING_JOB_CONSTRAINT = "jobs.agent_id, jobs.branch"


class JobRunStatus(str, Enum):
    """Lifecycle status of a persisted job."""

    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    INTERRUPTED = "interrupted"


class JobRecord(BaseModel):
    """A persisted job row."""

    model_config = ConfigDict(frozen=True)

    id: str
    kind: str
    agent_id: str
    branch: str
    thread_id: Optional[str]
    status: JobRunStatus
    payload: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class JobEvent(BaseModel):
    """One event of a job; ``seq`` is its position in the log, ``None`` if live-only."""

    model_config = ConfigDict(frozen=True)

    seq: Optional[int]
    name: str
    data: dict[str, Any]

    def wire_data(self) -> dict[str, Any]:
        """Return the data readers receive, with ``seq`` inside it when logged."""
        if self.seq is None:
            return dict(self.data)
        return {**self.data, "seq": self.seq}


class JobRunningError(Exception):
    """Raised when a workspace already has a running job."""

    def __init__(self, workspace: WorkspaceKey) -> None:
        """Name the busy ``workspace`` in the message."""
        super().__init__(f"Workspace {workspace!r} already has a running job.")


class JobFailedError(Exception):
    """Raised by a job kind for an expected failure, reported with its own code."""

    def __init__(self, code: str, message: str) -> None:
        """Keep the ``code`` and ``message`` that the ``job_failed`` event carries."""
        super().__init__(message)
        self.code = code
        self.message = message


async def run_with_timeout(
    call: Awaitable[_Result], seconds: float, timeout_error: JobFailedError
) -> _Result:
    """Return the result of ``call``, or raise ``timeout_error`` after ``seconds``."""
    try:
        async with asyncio.timeout(seconds):
            return await call
    except TimeoutError as exc:
        raise timeout_error from exc


class JobKind(Protocol):
    """A registered handler for one kind of job.

    ``writes_workspace`` is true for a kind that writes files in its
    workspace, so a chat run must not commit there while it runs.
    """

    kind: str
    writes_workspace: bool

    async def run(self, ctx: JobContext) -> None:
        """Do the job's work, emitting events through ``ctx``."""

    async def recover(self, ctx: JobContext) -> None:
        """Repair state left behind by a job the service stopped mid-run."""


class SQLiteJobStore:
    """SQLite-backed job rows and their append-only event log."""

    def __init__(self, db_path: str) -> None:
        """Create the tables in ``db_path`` if they do not exist.

        Raises:
            ValueError: If ``db_path`` is empty.
        """
        if not db_path or not db_path.strip():
            raise ValueError(
                f"SQLiteJobStore requires a non-empty database path; got {db_path!r}."
            )
        self._db_path = db_path
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        self._init_db()

    async def create_job(
        self,
        kind: str,
        workspace: WorkspaceKey,
        thread_id: Optional[str],
        payload: dict[str, Any],
        in_transaction: Optional[TransactionHook] = None,
    ) -> JobRecord:
        """Insert a running job, and run ``in_transaction`` in the same commit.

        The insert and the hook share one ``BEGIN IMMEDIATE`` transaction on
        a worker thread, so the hook's writes commit only with the job row.

        Raises:
            JobRunningError: If the workspace already has a running job.
            Exception: Whatever ``in_transaction`` raises. Nothing is committed.
        """
        return await asyncio.to_thread(
            self._create_job, kind, workspace, thread_id, payload, in_transaction
        )

    async def get_job(self, job_id: str) -> Optional[JobRecord]:
        """Return the job, or ``None`` if it does not exist."""
        return await asyncio.to_thread(self._get_job, job_id)

    async def active_job(self, workspace: WorkspaceKey) -> Optional[JobRecord]:
        """Return the workspace's running job, or ``None``."""
        return await asyncio.to_thread(self._active_job, workspace)

    async def set_status(self, job_id: str, status: JobRunStatus) -> None:
        """Set the job's status."""
        await asyncio.to_thread(self._set_status, job_id, status)

    async def append_event(self, job_id: str, name: str, data: dict[str, Any]) -> int:
        """Append an event to the job's log and return its ``seq``."""
        return await asyncio.to_thread(self._append_event, job_id, name, data)

    async def running_jobs(self) -> list[JobRecord]:
        """Return every job whose status is still ``running``."""
        return await asyncio.to_thread(self._running_jobs)

    async def update_payload(self, job_id: str, values: dict[str, Any]) -> None:
        """Merge ``values`` into the job's stored payload."""
        await asyncio.to_thread(self._update_payload, job_id, values)

    async def events_after(self, job_id: str, after_seq: int) -> list[JobEvent]:
        """Return the job's events after ``after_seq``, in ``seq`` order."""
        return await asyncio.to_thread(self._events_after, job_id, after_seq)

    async def last_seq(self, job_id: str) -> int:
        """Return the ``seq`` of the job's last logged event, or 0 if it has none."""
        return await asyncio.to_thread(self._last_seq, job_id)

    @contextmanager
    def _immediate_transaction(self) -> Generator[sqlite3.Connection, None, None]:
        # IMMEDIATE takes the write lock up front, so the reads and writes of
        # one transaction cannot interleave with another writer's.
        with open_sqlite_connection(self._db_path) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def _insert_job(
        self,
        conn: sqlite3.Connection,
        kind: str,
        workspace: WorkspaceKey,
        thread_id: Optional[str],
        payload: dict[str, Any],
    ) -> JobRecord:
        now = datetime.now(timezone.utc)
        record = JobRecord(
            id=uuid.uuid4().hex,
            kind=kind,
            agent_id=workspace[0],
            branch=workspace[1],
            thread_id=thread_id,
            status=JobRunStatus.RUNNING,
            payload=payload,
            created_at=now,
            updated_at=now,
        )
        try:
            conn.execute(
                """
                INSERT INTO jobs (id, kind, agent_id, branch, thread_id,
                                  status, payload_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.id,
                    record.kind,
                    record.agent_id,
                    record.branch,
                    record.thread_id,
                    record.status.value,
                    json.dumps(record.payload),
                    now.isoformat(),
                    now.isoformat(),
                ),
            )
        except sqlite3.IntegrityError as exc:
            if _RUNNING_JOB_CONSTRAINT not in str(exc):
                raise
            raise JobRunningError(workspace) from exc
        return record

    def _init_db(self) -> None:
        with open_sqlite_connection(self._db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id           TEXT PRIMARY KEY,
                    kind         TEXT NOT NULL,
                    agent_id     TEXT NOT NULL,
                    branch       TEXT NOT NULL,
                    thread_id    TEXT,
                    status       TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at   TEXT NOT NULL,
                    updated_at   TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS jobs_one_running_per_workspace
                ON jobs (agent_id, branch) WHERE status = 'running'
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS job_events (
                    job_id     TEXT NOT NULL,
                    seq        INTEGER NOT NULL,
                    event_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE (job_id, seq)
                )
                """
            )
            conn.commit()

    def _create_job(
        self,
        kind: str,
        workspace: WorkspaceKey,
        thread_id: Optional[str],
        payload: dict[str, Any],
        in_transaction: Optional[TransactionHook],
    ) -> JobRecord:
        with self._immediate_transaction() as conn:
            job = self._insert_job(conn, kind, workspace, thread_id, payload)
            if in_transaction is not None:
                in_transaction(conn, job)
        return job

    def _get_job(self, job_id: str) -> Optional[JobRecord]:
        with open_sqlite_connection(self._db_path) as conn:
            row = conn.execute(
                f"SELECT {_JOB_COLUMNS} FROM jobs WHERE id = ?", (job_id,)
            ).fetchone()
        return _job_from_row(row) if row else None

    def _active_job(self, workspace: WorkspaceKey) -> Optional[JobRecord]:
        with open_sqlite_connection(self._db_path) as conn:
            row = conn.execute(
                f"SELECT {_JOB_COLUMNS} FROM jobs "
                f"WHERE agent_id = ? AND branch = ? AND status = ?",
                (*workspace, JobRunStatus.RUNNING.value),
            ).fetchone()
        return _job_from_row(row) if row else None

    def _set_status(self, job_id: str, status: JobRunStatus) -> None:
        with open_sqlite_connection(self._db_path) as conn:
            conn.execute(
                "UPDATE jobs SET status = ?, updated_at = ? WHERE id = ?",
                (status.value, datetime.now(timezone.utc).isoformat(), job_id),
            )
            conn.commit()

    def _running_jobs(self) -> list[JobRecord]:
        with open_sqlite_connection(self._db_path) as conn:
            rows = conn.execute(
                f"SELECT {_JOB_COLUMNS} FROM jobs WHERE status = ?",
                (JobRunStatus.RUNNING.value,),
            ).fetchall()
        return [_job_from_row(row) for row in rows]

    def _update_payload(self, job_id: str, values: dict[str, Any]) -> None:
        with open_sqlite_connection(self._db_path) as conn:
            conn.execute(
                "UPDATE jobs SET payload_json = json_patch(payload_json, ?), "
                "updated_at = ? WHERE id = ?",
                (
                    json.dumps(values),
                    datetime.now(timezone.utc).isoformat(),
                    job_id,
                ),
            )
            conn.commit()

    def _append_event(self, job_id: str, name: str, data: dict[str, Any]) -> int:
        with open_sqlite_connection(self._db_path) as conn:
            # One statement reads MAX(seq) and inserts under SQLite's write
            # lock, so writers on other connections cannot take the same seq.
            row = conn.execute(
                """
                INSERT INTO job_events (job_id, seq, event_json, created_at)
                SELECT ?, COALESCE(MAX(seq), 0) + 1, ?, ?
                FROM job_events WHERE job_id = ?
                RETURNING seq
                """,
                (
                    job_id,
                    json.dumps({"event": name, "data": data}),
                    datetime.now(timezone.utc).isoformat(),
                    job_id,
                ),
            ).fetchone()
            conn.commit()
        return row[0]

    def _events_after(self, job_id: str, after_seq: int) -> list[JobEvent]:
        with open_sqlite_connection(self._db_path) as conn:
            rows = conn.execute(
                "SELECT seq, event_json FROM job_events "
                "WHERE job_id = ? AND seq > ? ORDER BY seq",
                (job_id, after_seq),
            ).fetchall()
        return [_event_from_row(seq, event_json) for seq, event_json in rows]

    def _last_seq(self, job_id: str) -> int:
        with open_sqlite_connection(self._db_path) as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(seq), 0) FROM job_events WHERE job_id = ?",
                (job_id,),
            ).fetchone()
        return row[0]


class JobContext:
    """What a running job uses to report progress and write rows in its thread."""

    def __init__(self, job: JobRecord, runner: JobRunner) -> None:
        """Bind the context to ``job`` and the runner that publishes its events."""
        self.job = job
        self._runner = runner

    async def emit(self, name: str, value: dict[str, Any]) -> int:
        """Log and publish an event for this job and return its ``seq``."""
        return await self._runner.emit(self.job.id, name, value)

    async def update_payload(self, values: dict[str, Any]) -> None:
        """Merge ``values`` into the stored payload, for ``recover`` to read."""
        await self._runner.update_payload(self.job.id, values)

    async def publish_live(self, name: str, value: dict[str, Any]) -> None:
        """Send an event to the current readers only, without logging it."""
        self._runner.publish_live(self.job.id, name, value)

    async def has_emitted(self, name: str) -> bool:
        """Return whether the job already logged an event called ``name``."""
        return await self._runner.has_emitted(self.job.id, name)

    @asynccontextmanager
    async def heartbeat(
        self, interval: float = HEARTBEAT_INTERVAL_SECONDS
    ) -> AsyncIterator[None]:
        """Send a live ``heartbeat`` event every *interval* seconds inside the block.

        A heartbeat only keeps live connections open, so it stays out of the
        log that every reload replays. A failed heartbeat is logged and never
        replaces the block's own error.
        """
        task = asyncio.create_task(self._send_heartbeats(interval))
        try:
            yield
        finally:
            task.cancel()
            try:
                with suppress(asyncio.CancelledError):
                    await task
            except Exception as exc:
                structlogger.warning(
                    "job_runner.heartbeat_failed", job_id=self.job.id, error=str(exc)
                )

    async def _send_heartbeats(self, interval: float) -> None:
        while True:
            await asyncio.sleep(interval)
            await self.publish_live(HEARTBEAT_EVENT, {})

    async def write_thread_row(self, output: "CustomEventOutput") -> dict[str, Any]:
        """Save the row of a job result's custom event, so the chat and Copilot see it.

        The event's value carries the job's ``agent_id`` and the output's text,
        which Copilot reads as the row's history, and the row stores that value
        as its flat payload. A job without a thread writes nothing.

        Returns:
            The event's value, for a job event that carries the same data.
        """
        # Local import keeps the Copilot modules out of this module's
        # import-time dependencies, as in ``open_job_runner``.
        from rasa.builder.copilot.thread_history import persist_custom_event_to_thread

        event = output.event(self.job.agent_id)
        if self.job.thread_id is not None:
            await persist_custom_event_to_thread(self.job.thread_id, event)
        return event["value"]

    async def announce(self, output: "CustomEventOutput") -> None:
        """Write the row of a job result, then send it as the output's event."""
        row_value = await self.write_thread_row(output)
        await self.emit(output.event_name, row_value)


class JobRunner:
    """Runs registered job kinds, one asyncio task for each job."""

    def __init__(self, store: SQLiteJobStore) -> None:
        """Create a runner with no registered kinds that persists to ``store``."""
        self._store = store
        self._kinds: dict[str, JobKind] = {}
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._readers: dict[str, set[asyncio.Queue]] = defaultdict(set)
        self._tasks: set[asyncio.Task] = set()
        self._live_job_ids: set[str] = set()
        self._claimed: set[WorkspaceKey] = set()
        self._chat_runs: Counter[WorkspaceKey] = Counter()
        # Workspaces whose job is being inserted. The insert is shielded, so it
        # goes on after a cancelled caller released its claim.
        self._starting: set[WorkspaceKey] = set()

    def register(self, kind: JobKind) -> None:
        """Register the handler for a job kind."""
        self._kinds[kind.kind] = kind

    def writes_workspace(self, kind: str) -> bool:
        """Return whether jobs of ``kind`` write files in their workspace."""
        return self._kinds[kind].writes_workspace

    async def start(
        self,
        kind: str,
        workspace: WorkspaceKey,
        thread_id: Optional[str],
        payload: dict[str, Any],
        in_transaction: Optional[TransactionHook] = None,
    ) -> JobRecord:
        """Insert a running job and run it in a background task.

        ``in_transaction`` runs on a worker thread, in the transaction that
        inserts the job row. It lets a caller commit its own write together
        with the job, for example a plan's approval, or refuse the job by
        raising. The job runs only after that commit.

        Raises:
            KeyError: If no handler is registered for ``kind``.
            JobRunningError: If the workspace already has a running job.
            Exception: Whatever ``in_transaction`` raises. No job is created.
        """
        if kind not in self._kinds:
            raise KeyError(kind)
        # Until the job row exists, no claim sees the job, so the workspace
        # stays busy until the shielded insert ends, also for a cancelled caller.
        self._starting.add(workspace)
        # The insert commits on a worker thread even when the caller is
        # cancelled, so the launch must finish with it or the row never runs.
        return await asyncio.shield(
            self._create_and_launch(kind, workspace, thread_id, payload, in_transaction)
        )

    async def _create_and_launch(
        self,
        kind: str,
        workspace: WorkspaceKey,
        thread_id: Optional[str],
        payload: dict[str, Any],
        in_transaction: Optional[TransactionHook],
    ) -> JobRecord:
        try:
            job = await self._store.create_job(
                kind, workspace, thread_id, payload, in_transaction
            )
            self._launch(job)
        finally:
            self._starting.discard(workspace)
        return job

    def _launch(self, job: JobRecord) -> None:
        task = asyncio.create_task(self._run(job))
        self._live_job_ids.add(job.id)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def recover_after_restart(self) -> None:
        """Recover and interrupt every job a stopped service left ``running``.

        Call this once at startup, before any job starts. Each job's kind
        repairs what the job left behind; then the job gets a
        ``job_interrupted`` event and the ``interrupted`` status, also when
        its kind is unknown or its recovery fails.
        """
        for job in await self._store.running_jobs():
            await self._recover(job)

    @asynccontextmanager
    async def claim_workspace(self, workspace: WorkspaceKey) -> AsyncIterator[None]:
        """Hold ``workspace`` while a caller checks and starts its one job.

        The claim is taken before the first ``await``, so two callers
        that enter at the same time cannot both pass. It is released on any
        exit. The running-job index still refuses a second job at insert.

        Raises:
            JobRunningError: If the workspace is claimed, a chat runs in it, or
                it has a job that is starting or running.
        """
        if self._is_held(workspace) or self._chat_runs[workspace]:
            raise JobRunningError(workspace)
        self._claimed.add(workspace)
        try:
            if await self._store.active_job(workspace) is not None:
                raise JobRunningError(workspace)
            yield
        finally:
            self._claimed.discard(workspace)

    @asynccontextmanager
    async def claim_chat_run(self, workspace: WorkspaceKey) -> AsyncIterator[None]:
        """Hold ``workspace`` for a chat run, which may write any file in it.

        Chat runs share the workspace with each other and with jobs that only
        read it. While one holds it, :meth:`claim_workspace` refuses, so no job
        can start. The run is counted before the first ``await``, so a caller
        that claims the workspace at the same time cannot also pass.

        Raises:
            JobRunningError: If the workspace is claimed, a job is starting in
                it, or a job that writes it runs.
        """
        if self._is_held(workspace):
            raise JobRunningError(workspace)
        self._chat_runs[workspace] += 1
        try:
            job = await self._store.active_job(workspace)
            if job is not None and self.writes_workspace(job.kind):
                raise JobRunningError(workspace)
            yield
        finally:
            self._chat_runs[workspace] -= 1
            if not self._chat_runs[workspace]:
                del self._chat_runs[workspace]

    @asynccontextmanager
    async def claim_workspace_from_chat_run(
        self, workspace: WorkspaceKey
    ) -> AsyncIterator[None]:
        """Hold ``workspace`` while the one chat run in it checks and starts a job.

        The caller must hold :meth:`claim_chat_run` for ``workspace``. Other
        chat runs may write any file until their turn ends, and a job that
        writes the workspace would commit or discard those files, so the claim
        is refused unless the caller's run is the only one. While it is held,
        new chat runs and :meth:`claim_workspace` are refused too. Like
        :meth:`claim_workspace`, the claim is taken before the first ``await``
        and released on any exit, and once the job runs, :meth:`claim_chat_run`
        refuses because of it.

        Raises:
            JobRunningError: If the workspace is claimed, another chat runs in
                it, or it has a job that is starting or running.
        """
        if self._is_held(workspace) or self._chat_runs[workspace] != 1:
            raise JobRunningError(workspace)
        self._claimed.add(workspace)
        try:
            if await self._store.active_job(workspace) is not None:
                raise JobRunningError(workspace)
            yield
        finally:
            self._claimed.discard(workspace)

    async def get_job(self, job_id: str) -> Optional[JobRecord]:
        """Return the job, or ``None`` if it does not exist."""
        return await self._store.get_job(job_id)

    async def active_job(self, workspace: WorkspaceKey) -> Optional[JobRecord]:
        """Return the workspace's running job, or ``None``."""
        return await self._store.active_job(workspace)

    async def last_seq(self, job_id: str) -> int:
        """Return the ``seq`` of the job's last logged event, or 0 if it has none."""
        return await self._store.last_seq(job_id)

    async def has_emitted(self, job_id: str, name: str) -> bool:
        """Return whether the job already logged an event called ``name``."""
        events = await self._store.events_after(job_id, 0)
        return any(event.name == name for event in events)

    async def update_payload(self, job_id: str, values: dict[str, Any]) -> None:
        """Merge ``values`` into the job's stored payload."""
        await self._store.update_payload(job_id, values)

    async def emit(self, job_id: str, name: str, value: dict[str, Any]) -> int:
        """Log an event, then publish it to live readers, and return its ``seq``."""
        data = dict(value)
        async with self._locks[job_id]:
            seq = await self._store.append_event(job_id, name, data)
            self._publish(job_id, JobEvent(seq=seq, name=name, data=data))
        return seq

    @asynccontextmanager
    async def subscribe(
        self, job_id: str, after_seq: int
    ) -> AsyncIterator[AsyncIterator[JobEvent]]:
        """Open the job's events after ``after_seq``, then the live ones until it ends.

        Use it as ``async with runner.subscribe(job_id, after_seq) as events:``. On
        exit the events are closed and the reader is removed, also when the
        caller stops early or is cancelled. An unknown job has no events.
        """
        queue: asyncio.Queue = asyncio.Queue()
        # Subscribe before the status read and the replay: an event published
        # in between is then in the queue, and the seq check drops duplicates.
        self._readers[job_id].add(queue)
        events = self._events(job_id, after_seq, queue)
        try:
            yield events
        finally:
            await events.aclose()
            self._readers[job_id].discard(queue)
            if not self._readers[job_id]:
                del self._readers[job_id]

    async def _events(
        self, job_id: str, after_seq: int, queue: asyncio.Queue
    ) -> AsyncGenerator[JobEvent, None]:
        job = await self._store.get_job(job_id)
        if job is None:
            return
        # A running row without a live task here (cancelled, or its final
        # status write failed) never gets the end signal, so only replay it.
        follow = job.status == JobRunStatus.RUNNING and job_id in self._live_job_ids
        last_seq = after_seq
        for event in await self._store.events_after(job_id, after_seq):
            if event.seq is not None:
                last_seq = event.seq
            yield event
        if not follow:
            return
        while (event := await queue.get()) is not None:
            if event.seq is None:
                yield event
            elif event.seq > last_seq:
                last_seq = event.seq
                yield event

    def _is_held(self, workspace: WorkspaceKey) -> bool:
        """Return whether a claim or a job start holds ``workspace``."""
        return workspace in self._claimed or workspace in self._starting

    async def _recover(self, job: JobRecord) -> None:
        kind = self._kinds.get(job.kind)
        try:
            if kind is not None:
                await kind.recover(JobContext(job, self))
        except Exception:
            structlogger.exception(
                "job_runner.recover_failed", job_id=job.id, kind=job.kind
            )
        finally:
            await self._interrupt(job)

    async def _interrupt(self, job: JobRecord) -> None:
        # One job's failed write must not stop startup or the other jobs.
        try:
            await self.emit(job.id, JOB_INTERRUPTED_EVENT, {})
        except Exception:
            structlogger.exception("job_runner.interrupt_event_failed", job_id=job.id)
        try:
            await self._store.set_status(job.id, JobRunStatus.INTERRUPTED)
            structlogger.info(
                "job_runner.job_interrupted", job_id=job.id, kind=job.kind
            )
        except Exception:
            structlogger.exception("job_runner.status_write_failed", job_id=job.id)
        finally:
            self._locks.pop(job.id, None)

    async def _run(self, job: JobRecord) -> None:
        status: Optional[JobRunStatus] = JobRunStatus.FAILED
        try:
            await self._kinds[job.kind].run(JobContext(job, self))
            status = JobRunStatus.SUCCEEDED
        except asyncio.CancelledError:
            # A cancelled job keeps its running row, so recovery after the
            # restart settles what it left behind.
            status = None
            raise
        except JobFailedError as exc:
            structlogger.info(
                "job_runner.job_failed", job_id=job.id, kind=job.kind, code=exc.code
            )
            await self.emit(
                job.id, JOB_FAILED_EVENT, {"code": exc.code, "message": exc.message}
            )
        except Exception:
            structlogger.exception(
                "job_runner.job_failed", job_id=job.id, kind=job.kind
            )
            await self.emit(
                job.id,
                JOB_FAILED_EVENT,
                {"code": "internal_error", "message": "The job failed unexpectedly."},
            )
        finally:
            await self._finish(job.id, status)

    async def _finish(self, job_id: str, status: Optional[JobRunStatus]) -> None:
        try:
            if status is not None:
                await self._store.set_status(job_id, status)
        except Exception:
            structlogger.exception("job_runner.status_write_failed", job_id=job_id)
        finally:
            self._live_job_ids.discard(job_id)
            self._publish(job_id, None)
            self._locks.pop(job_id, None)

    def publish_live(self, job_id: str, name: str, value: dict[str, Any]) -> None:
        """Send an event to the job's current readers only, without a ``seq``."""
        self._publish(job_id, JobEvent(seq=None, name=name, data=dict(value)))

    def _publish(self, job_id: str, event: Optional[JobEvent]) -> None:
        for queue in self._readers.get(job_id, ()):
            queue.put_nowait(event)


def open_job_runner() -> JobRunner:
    """Open a job runner against the shared Copilot history database.

    Local import keeps the config module (and its env-var reads) out of this
    module's import-time dependencies, mirroring ``open_agent_plan_store``.
    """
    from rasa.builder import config as builder_config

    return JobRunner(SQLiteJobStore(builder_config.COPILOT_HISTORY_SQLITE_PATH))


_JOB_COLUMNS = (
    "id, kind, agent_id, branch, thread_id, status, payload_json, "
    "created_at, updated_at"
)


def _job_from_row(row: tuple) -> JobRecord:
    (
        job_id,
        kind,
        agent_id,
        branch,
        thread_id,
        status,
        payload_json,
        created,
        updated,
    ) = row
    return JobRecord(
        id=job_id,
        kind=kind,
        agent_id=agent_id,
        branch=branch,
        thread_id=thread_id,
        status=JobRunStatus(status),
        payload=json.loads(payload_json),
        created_at=datetime.fromisoformat(created),
        updated_at=datetime.fromisoformat(updated),
    )


def _event_from_row(seq: int, event_json: str) -> JobEvent:
    stored = json.loads(event_json)
    return JobEvent(seq=seq, name=stored["event"], data=stored["data"])
