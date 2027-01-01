"""The ledger: runs, their event logs, step launches, materializations and check results.

Two implementations: :class:`MemoryLedger` for tests and :class:`PostgresLedger` for the
workspace database. A run's writers take turns: :meth:`Ledger.exclusive` holds the run's lock
while its log is read, folded and appended, so concurrent attempts of one run never race. The
append still names the sequence it read and fails when the log moved on, as a defence against
a writer that did not take the lock.

The log is the truth. Beside it the ledger keeps each run's snapshot (:meth:`Run.snapshot`),
written with the events of every append in the same transaction, so it is never ahead of the
log; a reader folds the snapshot and only the events after it (:meth:`Ledger.run_state`), so
reading and appending cost the same however long the log grows. A snapshot can only lag (an
append that wrote none, from a release before snapshots, say), which costs the reader the
longer tail and nothing else. A run without one, recorded before snapshots, is folded from its
whole log until its next append writes one.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Callable, Collection, Mapping, Sequence
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING, Any, Protocol

from segmentstream.engine.core import (
    CheckResult,
    DictIndex,
    Event,
    Run,
    RunCreated,
    Selection,
    StepStarted,
    event_from_dict,
    event_to_dict,
    snapshot_seq,
)
from segmentstream.engine.limits import TRANSACTION_LIMIT_SECONDS

if TYPE_CHECKING:
    from psycopg import AsyncConnection

SCHEMA = "pipeline_engine"
#: The runs whose plans a Postgres ledger keeps in memory (see :func:`_read_run`).
REMEMBERED_PLANS = 32
#: The denormalized states of a finished run; every other run is still active.
TERMINAL_STATES = ("succeeded", "failed", "cancelled")
TERMINAL_SQL = "(" + ", ".join(f"'{state}'" for state in TERMINAL_STATES) + ")"

# Creating the schema needs CREATE on the database, which a hosted runtime role
# usually lacks; the platform creates the schema for sessions and owns it to that role.
# Postgres checks the privilege before honouring IF NOT EXISTS, so the schema is
# created only when it is missing and the tables are created on their own.
CREATE_SCHEMA_SQL = f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"

SCHEMA_SQL = f"""
CREATE TABLE IF NOT EXISTS {SCHEMA}.runs (
    id text PRIMARY KEY,
    job text,
    selection jsonb NOT NULL,
    state text NOT NULL DEFAULT 'running',
    workflow_run_id text,
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL,
    started_at timestamptz,
    schedule text,
    scheduled_for timestamptz
);
CREATE INDEX IF NOT EXISTS runs_newest ON {SCHEMA}.runs (created_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS runs_active_newest ON {SCHEMA}.runs (created_at DESC, id DESC)
    WHERE state NOT IN {TERMINAL_SQL};
CREATE TABLE IF NOT EXISTS {SCHEMA}.run_events (
    run_id text NOT NULL REFERENCES {SCHEMA}.runs (id) ON DELETE CASCADE,
    seq integer NOT NULL,
    event jsonb NOT NULL,
    recorded_at timestamptz NOT NULL,
    PRIMARY KEY (run_id, seq)
);
CREATE TABLE IF NOT EXISTS {SCHEMA}.launches (
    run_id text NOT NULL REFERENCES {SCHEMA}.runs (id) ON DELETE CASCADE,
    step_id text NOT NULL,
    attempt integer NOT NULL,
    launched_at timestamptz NOT NULL,
    workflow_run_id text,
    PRIMARY KEY (run_id, step_id, attempt)
);
CREATE TABLE IF NOT EXISTS {SCHEMA}.publish_jobs (
    run_id text NOT NULL REFERENCES {SCHEMA}.runs (id) ON DELETE CASCADE,
    step_id text NOT NULL,
    attempt integer NOT NULL,
    ordinal integer NOT NULL,
    job_id text NOT NULL,
    location text NOT NULL,
    submitted_at timestamptz NOT NULL,
    PRIMARY KEY (run_id, step_id, attempt, ordinal)
);
CREATE TABLE IF NOT EXISTS {SCHEMA}.pool_leases (
    pool text NOT NULL,
    run_id text NOT NULL,
    step_id text NOT NULL,
    attempt integer NOT NULL,
    expires_at timestamptz NOT NULL,
    PRIMARY KEY (run_id, step_id, attempt)
);
CREATE INDEX IF NOT EXISTS pool_leases_pool ON {SCHEMA}.pool_leases (pool, expires_at);
CREATE TABLE IF NOT EXISTS {SCHEMA}.publication_leases (
    pool text NOT NULL,
    run_id text NOT NULL,
    step_id text NOT NULL,
    attempt integer NOT NULL,
    expires_at timestamptz NOT NULL,
    PRIMARY KEY (run_id, step_id, attempt)
);
CREATE INDEX IF NOT EXISTS publication_leases_pool
    ON {SCHEMA}.publication_leases (pool, expires_at);
CREATE TABLE IF NOT EXISTS {SCHEMA}.step_logs (
    run_id text NOT NULL REFERENCES {SCHEMA}.runs (id) ON DELETE CASCADE,
    step_id text NOT NULL,
    attempt integer NOT NULL,
    tail text NOT NULL,
    recorded_at timestamptz NOT NULL,
    PRIMARY KEY (run_id, step_id, attempt)
);
CREATE TABLE IF NOT EXISTS {SCHEMA}.materializations (
    asset text NOT NULL,
    partition_key text NOT NULL,
    run_id text NOT NULL,
    step_id text NOT NULL,
    recorded_at timestamptz NOT NULL,
    PRIMARY KEY (asset, partition_key)
);
CREATE INDEX IF NOT EXISTS materializations_newest
    ON {SCHEMA}.materializations (asset, recorded_at DESC, partition_key DESC);
CREATE TABLE IF NOT EXISTS {SCHEMA}.partition_attempts (
    asset text NOT NULL,
    partition_key text NOT NULL,
    run_id text NOT NULL,
    step_id text NOT NULL,
    attempt integer NOT NULL,
    state text NOT NULL,
    started_at timestamptz NOT NULL,
    recorded_at timestamptz NOT NULL,
    PRIMARY KEY (asset, partition_key)
);
CREATE INDEX IF NOT EXISTS partition_attempts_newest
    ON {SCHEMA}.partition_attempts (asset, started_at DESC, partition_key DESC);
CREATE TABLE IF NOT EXISTS {SCHEMA}.check_results (
    asset text NOT NULL,
    check_name text NOT NULL,
    partition_key text NOT NULL,
    run_id text NOT NULL,
    step_id text NOT NULL,
    attempt integer NOT NULL,
    passed boolean NOT NULL,
    severity text,
    description text,
    metadata jsonb NOT NULL,
    truncated boolean NOT NULL,
    evaluated_at timestamptz NOT NULL,
    PRIMARY KEY (asset, check_name, partition_key)
);
CREATE INDEX IF NOT EXISTS check_results_newest
    ON {SCHEMA}.check_results (asset, check_name, evaluated_at DESC, partition_key DESC);
"""

#: Every start-up takes this transaction-scoped advisory lock first, so concurrent service
#: instances migrate one after another: index creation and table alteration take locks that
#: deadlock when interleaved, and IF NOT EXISTS does not serialize them.
MIGRATION_LOCK_SQL = "SELECT pg_advisory_xact_lock(hashtext(%s))"

#: The step count of each run, added after the first runs were recorded; a run recorded before
#: it reads its count off its plan. The column is missing exactly once per database, so the
#: other one-time changes ride with it: runs recorded with microseconds are truncated to the
#: milliseconds every later run is written with, and the indexes that ordered by `created_at`
#: alone give way to the ones that order the way the queries do.
# @legacy pipeline-engine.ledger-in-place-upgrades
STEPS_UPGRADE_SQL = f"""
ALTER TABLE {SCHEMA}.runs ADD COLUMN IF NOT EXISTS steps integer;
UPDATE {SCHEMA}.runs SET created_at = date_trunc('milliseconds', created_at)
    WHERE created_at <> date_trunc('milliseconds', created_at);
DROP INDEX IF EXISTS {SCHEMA}.runs_created_at, {SCHEMA}.runs_active;
"""

#: The attempt workflow each launch claims before it starts it, added after the first launches
#: were recorded; a launch recorded before then has none.
# @legacy pipeline-engine.ledger-in-place-upgrades
LAUNCHES_UPGRADE_SQL = (
    f"ALTER TABLE {SCHEMA}.launches ADD COLUMN IF NOT EXISTS workflow_run_id text"
)

#: When each run's first step started, and the schedule tick a scheduled run was started for,
#: added after the first runs were recorded. A run recorded before them reads its start off its
#: log (see :func:`run_columns`) and its trigger as manual: the ledger never knew its tick.
# @legacy pipeline-engine.runs-before-start-and-schedule
RUN_START_AND_SCHEDULE_UPGRADE_SQL = f"""
ALTER TABLE {SCHEMA}.runs
    ADD COLUMN IF NOT EXISTS started_at timestamptz,
    ADD COLUMN IF NOT EXISTS schedule text,
    ADD COLUMN IF NOT EXISTS scheduled_for timestamptz
"""
#: The columns that upgrade adds, all at once.
RUN_START_AND_SCHEDULE_COLUMNS = ("started_at", "schedule", "scheduled_for")

#: Each run's snapshot: its state after its first `seq` events (see `Run.snapshot`), rewritten
#: with every append in the append's transaction. Added after the first runs were recorded: a
#: run recorded before it has none, is folded from its whole log, and gets one with its next
#: append. The log's first event carries the plan, which the snapshot leaves out.
SNAPSHOTS_UPGRADE_SQL = f"""
CREATE TABLE IF NOT EXISTS {SCHEMA}.run_snapshots (
    run_id text PRIMARY KEY REFERENCES {SCHEMA}.runs (id) ON DELETE CASCADE,
    seq integer NOT NULL,
    snapshot jsonb NOT NULL,
    recorded_at timestamptz NOT NULL
)
"""

#: A pool's claimants take this transaction-scoped lock before they count its seats; so do a
#: table's publication pool's, under their own key.
POOL_LOCK_SQL = "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))"

#: Every attempt of a step holds this transaction-scoped lock, keyed by its run and step, while
#: it checks the run expects it and commits its output, so attempts of a step commit one at a time.
PUBLISH_LOCK_SQL = "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))"

#: Upgrades a `publish_jobs` table from before job locations. Only unreleased earlier versions
#: of this change made one: no released version ever wrote the table, so no deployment holds a
#: row in it. A row without a location names a job that can be neither found nor fenced, so its
#: rows are deleted before the column is added NOT NULL.
# @legacy pipeline-engine.ledger-in-place-upgrades
PUBLISH_JOBS_UPGRADE_SQL = (
    f"DELETE FROM {SCHEMA}.publish_jobs",
    f"ALTER TABLE {SCHEMA}.publish_jobs ADD COLUMN location text NOT NULL",
)

#: A run's writers take this transaction-scoped lock before they read its log, and hold it until
#: their append commits, so each one appends after the last instead of racing it.
RUN_LOCK_SQL = "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))"

#: An append that records an asset's materializations or check results takes this
#: transaction-scoped lock, keyed by the asset, before its first statement on either table, and
#: holds it until it commits. A check result's upsert reads which run made each partition's
#: newest materialization (``NEWEST_BUILD_SQL``) in its statement's snapshot; without the lock, a
#: write that waited on a row could resume over a newer build committed while it waited, and
#: replace that build's own result. Under the lock no other append writes the asset's rows in
#: either table, so a check result's statement never waits on one of theirs, and at READ
#: COMMITTED, which every ledger connection sets (see ``PostgresLedger._connect``), each
#: statement after the lock is granted sees everything the previous holder committed.
#:
#: The lock is in the two-integer advisory lock space, its first key fixed for asset locks and
#: its second a 32-bit hash of the asset key. Every other advisory lock in the workspace's
#: database (the engine's run, pool, publication and migration locks, the ontology's) uses the
#: one-integer space, which PostgreSQL keeps apart, so an asset lock never shares a key with one
#: of them; two assets whose keys hash alike only wait for one another.
#:
#: Deadlock-free: an append records one step's success, so it locks one asset (several would be
#: locked in sorted order). It takes the lock after writing its own run's events and snapshot,
#: rows no other holder of the lock touches, and takes no other advisory lock after it. Under
#: the lock it locks only rows: the asset's check results, which only holders write; its
#: materializations, which holders write and so does the start-up fold of a Dagster import; and
#: the asset's partition attempts and its own run's row, which other appends write. None of the
#: others waits on an advisory lock after writing those rows, so no wait for this lock closes a
#: cycle.
#:
#: The fold (@legacy pipeline-engine.dagster-materialization-import) writes materializations
#: under the migration lock without this one, and needs none: the runs it records are
#: Dagster's, which recorded no check results here, so a check write that raced it could at
#: worst order two results that are both no longer current, never keep one that is.
ASSET_LOCK_SQL = "SELECT pg_advisory_xact_lock(hashtext('pipeline_engine.asset'), hashtext(%s))"

# @legacy pipeline-engine.dagster-materialization-import
#: What Dagster materialized, copied here by the platform when it activates a deployment on the
#: engine:
#: one snapshot of Dagster's record, the newest materialization of each asset key and partition.
#: The platform owns both tables and replaces them whole, header and rows in one transaction under
#: an
#: ACCESS EXCLUSIVE lock; the engine only reads them, at start-up (see
#: :func:`_fold_dagster_import`). The header is one row naming the snapshot.
DAGSTER_IMPORT_TABLE = "dagster_materializations"
# @legacy pipeline-engine.dagster-materialization-import
DAGSTER_IMPORT_HEADER = "dagster_import"
#: The engine's receipts of the snapshots it folded, so it folds each snapshot once.
# @legacy pipeline-engine.dagster-materialization-import
FOLDED_IMPORTS_TABLE = "dagster_imports_folded"
# @legacy pipeline-engine.dagster-materialization-import
FOLDED_IMPORTS_SQL = f"""
CREATE TABLE IF NOT EXISTS {SCHEMA}.{FOLDED_IMPORTS_TABLE} (
    snapshot_id text PRIMARY KEY,
    deployment_id text NOT NULL,
    rows integer NOT NULL,
    folded_at timestamptz NOT NULL
)
"""
#: The snapshot's rows into ``materializations``. A row the engine holds already is replaced only
#: by a newer fact, so a partition the engine built after Dagster keeps the engine's record.
# @legacy pipeline-engine.dagster-materialization-import
FOLD_IMPORT_SQL = f"""
INSERT INTO {SCHEMA}.materializations AS kept (asset, partition_key, run_id, step_id, recorded_at)
SELECT imported.asset, imported.partition_key, imported.run_id, imported.step_id,
    imported.recorded_at
FROM {SCHEMA}.{DAGSTER_IMPORT_TABLE} AS imported
ON CONFLICT (asset, partition_key) DO UPDATE SET run_id = EXCLUDED.run_id,
    step_id = EXCLUDED.step_id, recorded_at = EXCLUDED.recorded_at
WHERE kept.recorded_at < EXCLUDED.recorded_at
"""


@dataclass(frozen=True)
class RunSchedule:
    """The schedule tick a run was started for: the schedule's name and when the tick fell."""

    name: str
    scheduled_for: datetime


@dataclass(frozen=True)
class RunRecord:
    id: str
    selection: Selection
    created_at: datetime
    job: str | None = None
    state: str = "running"
    #: The run's coordinator workflow, claimed with the run before it is started; replaced
    #: only when the runtime says it ended while the run had not (see
    #: :meth:`Ledger.replace_coordinator`). None for a run recorded before it was claimed.
    workflow_run_id: str | None = None
    #: When the run was recorded, its coordinator last replaced or its terminal state recorded;
    #: its start does not change it.
    updated_at: datetime | None = None
    #: How many steps the run's plan has; the ledger records it with the run.
    steps: int | None = None
    #: When the run's first step started, the earliest ``step_started`` of its log, as the run's
    #: views report it; None until a step started. Each append that records a start keeps it.
    started_at: datetime | None = None
    #: The schedule tick the run was started for; None for a run started any other way.
    schedule: RunSchedule | None = None


@dataclass(frozen=True)
class RunPage:
    """Which runs a list reads: newest first, after a ``(created_at, id)`` keyset position."""

    limit: int = 50
    before: tuple[datetime, str] | None = None
    #: Only runs of this job.
    job: str | None = None
    #: ``job`` for job runs, ``assets`` for runs of an asset selection.
    kind: str | None = None


@dataclass(frozen=True)
class MaterializationRecord:
    """The latest materialization of one partition of an asset; ``""`` keys an unpartitioned one."""

    asset: str
    partition_key: str
    run_id: str
    step_id: str
    recorded_at: datetime


@dataclass(frozen=True)
class AttemptState:
    """A step attempt's new state, which the ledger records for every partition the step covers.

    ``running`` is a started attempt: it takes each of its partitions from any attempt that
    started before it. ``retrying``, ``failed`` and ``succeeded`` only update the partitions the
    attempt still holds, except for an attempt that failed without ever starting
    (``started=False``): it takes its partitions as a start would, ordered by when it was
    launched, so it never overwrites an attempt that started after that. ``keys`` is ``("",)``
    for an unpartitioned asset.
    """

    asset: str
    keys: tuple[str, ...]
    step_id: str
    attempt: int
    state: str
    at: datetime
    started: bool = True


#: A claim's outcomes: the attempt is launched now; it was launched already (no seat taken);
#: its pool is full (nothing recorded); the run moved on since the caller's snapshot of it
#: touched the step or the run (nothing recorded).
CLAIMED, LAUNCHED, FULL, STALE = "claimed", "launched", "full", "stale"


@dataclass(frozen=True)
class Claim:
    """What a launch claim found, and the attempt workflow's run id it recorded or found."""

    outcome: str
    #: None when nothing was recorded, or for a launch recorded before ids were claimed.
    workflow_run_id: str | None = None

    @property
    def claimed(self) -> bool:
        return self.outcome == CLAIMED


@dataclass(frozen=True)
class PartitionAttempt:
    """The newest step attempt that covered one partition of an asset, and what became of it."""

    asset: str
    partition_key: str
    run_id: str
    step_id: str
    attempt: int
    #: ``running``, ``retrying`` (it failed and the next attempt is scheduled), ``failed`` or
    #: ``succeeded``.
    state: str
    started_at: datetime
    recorded_at: datetime


@dataclass(frozen=True)
class CheckEvaluation:
    """A check step's success: the result its check gave, for every partition the step covers.

    ``keys`` is ``("",)`` for an unpartitioned asset; ``at`` is when the step succeeded.
    """

    asset: str
    check: str
    keys: tuple[str, ...]
    step_id: str
    attempt: int
    result: CheckResult
    at: datetime


@dataclass(frozen=True)
class CheckRecord:
    """The newest result of one check over one partition of its asset; ``""`` keys an
    unpartitioned one. The newest is the one whose step succeeded last."""

    asset: str
    check: str
    partition_key: str
    run_id: str
    step_id: str
    attempt: int
    passed: bool
    severity: str | None
    evaluated_at: datetime
    #: The whole result, description and metadata included, in the reads that ask for it.
    result: CheckResult | None = None


@dataclass(frozen=True)
class TailRead:
    """A tail read for a caller that budgeted a size for it: its text, or None when it has grown
    past that size since it was indexed (a later leg of the attempt rewrote it), and its size
    now, in the UTF-8 bytes :class:`StepLogEntry` counts."""

    tail: str | None
    size: int


@dataclass(frozen=True)
class StepLogEntry:
    """That one step attempt left an output tail, when, and its size in UTF-8 bytes: what a
    read of a run's logs knows before it reads any tail (see :meth:`Ledger.read_logs_of`)."""

    step_id: str
    attempt: int
    recorded_at: datetime
    size: int


def selection_to_dict(selection: Selection) -> dict[str, object]:
    return {
        "assets": list(selection.assets),
        "start": None if selection.start is None else selection.start.isoformat(),
        "end": None if selection.end is None else selection.end.isoformat(),
        "checks": selection.checks,
    }


def selection_from_dict(value: dict[str, object]) -> Selection:
    assets = value.get("assets")
    start = value.get("start")
    end = value.get("end")
    checks = value.get("checks", True)
    if not isinstance(assets, list) or type(checks) is not bool:
        raise ValueError("Invalid selection.")
    return Selection(
        tuple(str(key) for key in assets),
        None if start is None else date.fromisoformat(str(start)),
        None if end is None else date.fromisoformat(str(end)),
        checks,
    )


class Publishing(Protocol):
    """A step's publication lock, owned by its holder, and what may be read and written under it."""

    async def run_state(self) -> Run:
        """The run as its log stands, read afresh under the lock (see :meth:`Ledger.run_state`)."""
        ...

    async def publish_jobs(self) -> list[tuple[int, str, str]]:
        """The jobs the step's attempts registered, as ``(attempt, job id, location)``."""
        ...

    async def register_job(
        self,
        attempt: int,
        ordinal: int,
        job_id: str,
        location: str,
        at: datetime,
        expected: Callable[[Run], bool],
    ) -> bool:
        """Registers a job before its submission, if the run still expects the attempt.

        ``expected`` judges the run, read afresh under this lock first. The registration
        is made durable before this returns, and the lock is held again, and the log judged
        again, before it returns True; the caller submits the job under the lock then. False
        means it may not, and registered nothing if the first judgment refused. A lock that
        is gone (its connection dropped) raises: an earlier entry never authorizes this.
        """
        ...


class RunLog(Protocol):
    """One run's log while its writer holds the run's lock; see :meth:`Ledger.exclusive`."""

    async def run_state(self) -> Run:
        """The run as its log stands: its snapshot and the events after it, folded."""
        ...

    async def launch_of(self, step_id: str, attempt: int) -> str | None:
        """The attempt workflow the attempt's launch records now; None when there is none."""
        ...

    async def coordinator(self) -> str | None:
        """The coordinator workflow the run's record names now; None when it names none.

        Read under the run's lock, which :meth:`Ledger.replace_coordinator` takes too, so it
        stays true until the append commits.
        """
        ...

    async def append(
        self,
        expected_seq: int,
        events: Sequence[Event],
        *,
        materialized: Sequence[tuple[str, str, str]] = (),
        attempts: Sequence[AttemptState] = (),
        checked: Sequence[CheckEvaluation] = (),
        state: str | None = None,
        snapshot: Run | None = None,
    ) -> bool:
        """As :meth:`Ledger.append`; the lock is released when the append commits."""
        ...


class Ledger(Protocol):
    async def migrate(self, *, adopt_dagster: bool = True) -> None:
        """Creates and upgrades the ledger's tables; once each start-up, before anything else.

        With ``adopt_dagster``, also folds the snapshot of Dagster's materializations the platform
        left in the ledger schema into ``materializations``, once per snapshot, so that tables
        Dagster built count as materialized. A development session passes False: its database
        branched from production's, import included, but its runs write datasets of their own.
        """
        ...

    async def create_run(self, record: RunRecord, events: Sequence[Event]) -> None:
        """Records the run with its first events, in one write, and the snapshot they fold to."""
        ...

    async def get_run(self, run_id: str) -> RunRecord | None: ...

    async def list_runs(self, page: RunPage = RunPage()) -> list[RunRecord]: ...

    async def events(self, run_id: str) -> list[Event]:
        """The run's whole log, for reads that need its timeline; folds use :meth:`run_state`."""
        ...

    async def run_state(self, run_id: str) -> Run:
        """The run as its log stands: its snapshot with the events after it folded in.

        Reads the log's first event, which carries the plan, the snapshot, and the events after
        it; a run without a snapshot this version reads is folded from its whole log. Equal to
        ``Run.replay`` of the whole log, at the cost of the tail alone.
        """
        ...

    async def append(
        self,
        run_id: str,
        expected_seq: int,
        events: Sequence[Event],
        *,
        materialized: Sequence[tuple[str, str, str]] = (),
        attempts: Sequence[AttemptState] = (),
        checked: Sequence[CheckEvaluation] = (),
        state: str | None = None,
        snapshot: Run | None = None,
    ) -> bool:
        """Appends after ``expected_seq`` events, in one statement; False when the log moved on.

        ``materialized`` lists ``(asset, partition key, step id)`` rows to record; ``attempts``
        the step attempts whose state the events changed; ``checked`` the check steps that
        succeeded, whose results replace older ones of their partitions; ``state`` updates the run's
        denormalized state; ``snapshot`` is the run as the events leave it, whose snapshot is
        written in the same transaction (its ``seq`` must be the log's length after them).
        Without one the snapshot stays where it was, and readers fold the longer tail.
        """
        ...

    def exclusive(self, run_id: str) -> AbstractAsyncContextManager[RunLog]:
        """The run's log, read and appended while no other writer of the run holds it.

        Hold it only around one read and its append, never around a step's work.
        """
        ...

    async def replace_coordinator(
        self, run_id: str, observed: str | None, workflow_run_id: str
    ) -> bool:
        """Records ``workflow_run_id`` as the run's coordinator in place of ``observed``.

        A compare-and-set under the run's lock: it lands only while the run still records
        ``observed`` (None for a run recorded before coordinators were claimed with it) and
        has not ended, so of several callers that observed one lost coordinator exactly one
        replaces it. True when it landed.
        """
        ...

    async def claim_launch(
        self,
        run_id: str,
        step_id: str,
        attempt: int,
        workflow_run_id: str,
        *,
        as_of: int,
        at: datetime,
        pool: str | None = None,
        limit: int | None = None,
        ttl_seconds: float = 0.0,
        replacing: str | None = None,
    ) -> Claim:
        """Records the attempt's launch under ``workflow_run_id`` and its pool seat, at once.

        Under the pool's lock and then the run's, and only while the attempt is as the caller
        saw it in the log's first ``as_of`` events: nothing after them may touch the step or
        the run, else the claim is ``STALE``. A first launch of an attempt launched already is
        ``LAUNCHED`` and takes no seat. ``replacing`` dispatches a launched attempt again: it
        swaps the launch's workflow from ``replacing``, the one the caller observed, to
        ``workflow_run_id`` and renews or retakes the seat, and is ``STALE``, doing nothing,
        when the launch records another workflow by then. A full pool is ``FULL``. ``at`` is the
        claim's time, on the clock the run's events use; the seat lives ``ttl_seconds`` from it.
        """
        ...

    def publishing(self, run_id: str, step_id: str) -> AbstractAsyncContextManager[Publishing]:
        """Holds the step's publication lock and yields its handle.

        Every attempt of a step commits its output inside this lock, after checking the log
        read in it, and registers every warehouse job it commits by through the handle, so no
        attempt commits while another does. It is released on leaving, and by the database if
        the holder dies.
        """
        ...

    async def admit(
        self,
        run_id: str,
        step_id: str,
        attempt: int,
        *,
        at: datetime,
        pool: str,
        limit: int,
        ttl_seconds: float,
    ) -> bool:
        """Renews the attempt's seat, or takes a free one; False when the pool is full."""
        ...

    async def seat_publication(
        self,
        run_id: str,
        step_id: str,
        attempt: int,
        *,
        at: datetime,
        pool: str,
        limit: int,
        ttl_seconds: float,
    ) -> bool:
        """Renews the attempt's seat in a table's publication pool, or takes a free one.

        False when the pool is full. These seats are counted apart from the asset pools' seats,
        which the attempt holds at the same time, and live by the same rules: a seat lives
        ``ttl_seconds`` from ``at`` and is freed early only by :meth:`release_publication`,
        which only the worker that holds it calls, once every commit job it submitted is known
        to have ended; never by the run's end.
        """
        ...

    async def renew_publication(
        self, run_id: str, step_id: str, attempt: int, *, at: datetime, ttl_seconds: float
    ) -> bool:
        """Renews the attempt's live publication seat, in whichever table's pool it is.

        Under that pool's lock, as every seat's renewal, and only while the seat lives at
        ``at``: it never takes a seat, which only entering the table's fence does (see
        :meth:`seat_publication`). False when the attempt holds none.
        """
        ...

    async def release_publication(self, run_id: str, step_id: str, attempt: int) -> None:
        """Frees the attempt's publication seat; its worker's own word that no commit job it
        submitted may still run."""
        ...

    async def launches(self, run_id: str) -> dict[tuple[str, int], str | None]:
        """The run's launched step attempts, ``(step id, attempt)``, each with its workflow."""
        ...

    async def materializations(self, assets: Collection[str]) -> DictIndex:
        """What the warehouse holds of these assets: the planner's index for their reads."""
        ...

    async def latest_materializations(
        self, assets: Sequence[str]
    ) -> dict[str, MaterializationRecord]:
        """Each of these assets' newest materialization, of any partition; one probe per asset."""
        ...

    async def asset_materializations(
        self, asset: str, keys: Sequence[str]
    ) -> list[MaterializationRecord]:
        """The asset's materializations of these partition keys."""
        ...

    async def materializations_of(
        self, partitions: Sequence[tuple[str, str]]
    ) -> dict[tuple[str, str], MaterializationRecord]:
        """The newest materialization of each of these ``(asset, partition key)``s that has one,
        each read through the table's primary key."""
        ...

    async def partition_attempts(self, asset: str, keys: Sequence[str]) -> list[PartitionAttempt]:
        """The newest attempt at each of these partitions of the asset that any attempt covered."""
        ...

    async def check_results(
        self, asset: str, checks: Sequence[str], keys: Sequence[str]
    ) -> list[CheckRecord]:
        """The newest result of each of these checks over each of these partitions that has one,
        without its description and metadata; one index range per check."""
        ...

    async def latest_check_results(
        self, checks: Sequence[tuple[str, str]], *, whole: bool = False
    ) -> dict[tuple[str, str], CheckRecord]:
        """Each of these ``(asset, check)``'s newest result, of any partition; one probe each.

        ``whole`` reads each result's description and metadata too.
        """
        ...

    async def active_runs(self, limit: int) -> list[RunRecord]:
        """Runs not yet terminal, newest first."""
        ...

    async def latest_runs(self, assets: Sequence[str]) -> dict[str, RunRecord]:
        """For each asset, the run of its newest step attempt, by when the attempt started.

        One probe per asset; an asset no attempt covered yet has none.
        """
        ...

    async def events_of(self, run_ids: Sequence[str]) -> dict[str, list[Event]]:
        """The logs of several runs, read at once."""
        ...

    async def release_lease(self, run_id: str, step_id: str, attempt: int) -> None: ...

    async def write_log(self, run_id: str, step_id: str, attempt: int, tail: str) -> None: ...

    async def read_log(self, run_id: str, step_id: str, attempt: int) -> str | None: ...

    async def log_index(self, run_id: str) -> list[StepLogEntry]:
        """Every log tail the run's step attempts left, without their text."""
        ...

    async def read_logs_of(
        self, run_id: str, attempts: Sequence[tuple[str, int, int]]
    ) -> dict[tuple[str, int], TailRead]:
        """The log tails of these ``(step, attempt, size)`` of the run, in one read, each with its
        text only while it is at most the ``size`` bytes the caller budgeted for it, so a read
        never returns more than its caller budgeted; an attempt that left none is missing."""
        ...


class MemoryLedger:
    """An in-memory ledger; one process, one event loop."""

    def __init__(self) -> None:
        self._runs: dict[str, RunRecord] = {}
        self._events: dict[str, list[Event]] = {}
        #: Each run's snapshot, as the JSON a database would hold.
        self._snapshots: dict[str, str] = {}
        #: How many events the ledger has handed out to readers; for tests.
        self.events_read = 0
        self._launched: dict[tuple[str, str, int], tuple[str | None, datetime]] = {}
        self._materialized: dict[tuple[str, str], MaterializationRecord] = {}
        self._attempts: dict[tuple[str, str], PartitionAttempt] = {}
        self._checks: dict[tuple[str, str, str], CheckRecord] = {}
        self._leases: dict[tuple[str, str, int], tuple[str, datetime]] = {}
        self._publication_leases: dict[tuple[str, str, int], tuple[str, datetime]] = {}
        self._logs: dict[tuple[str, str, int], tuple[str, datetime]] = {}
        self._lock = asyncio.Lock()
        self._run_locks: dict[str, asyncio.Lock] = {}
        self._publish_locks: dict[tuple[str, str], asyncio.Lock] = {}
        self._publish_jobs: dict[tuple[str, str, int, int], tuple[str, str]] = {}
        # @legacy pipeline-engine.dagster-materialization-import
        self._dagster_import: tuple[str, str, tuple[MaterializationRecord, ...]] | None = None
        #: Each folded snapshot and the rows it wrote; for tests.
        self.folded_imports: dict[str, int] = {}
        #: How many imported rows folds have read; for tests.
        self.imported_rows_read = 0

    # @legacy pipeline-engine.dagster-materialization-import
    def stage_dagster_import(
        self, snapshot_id: str, rows: Sequence[MaterializationRecord], deployment_id: str = ""
    ) -> None:
        """Replaces the import with a new snapshot as the platform does on activation; for tests."""
        self._dagster_import = (snapshot_id, deployment_id, tuple(rows))

    async def migrate(self, *, adopt_dagster: bool = True) -> None:
        # @legacy pipeline-engine.dagster-materialization-import
        if not adopt_dagster or self._dagster_import is None:
            return
        async with self._lock:
            snapshot_id, _, rows = self._dagster_import
            if snapshot_id in self.folded_imports:
                return
            written = 0
            for row in rows:
                self.imported_rows_read += 1
                kept = self._materialized.get((row.asset, row.partition_key))
                if kept is None or kept.recorded_at < row.recorded_at:
                    self._materialized[(row.asset, row.partition_key)] = row
                    written += 1
            self.folded_imports[snapshot_id] = written

    @asynccontextmanager
    async def exclusive(self, run_id: str) -> AsyncIterator[RunLog]:
        async with self._run_locks.setdefault(run_id, asyncio.Lock()):
            yield _MemoryRunLog(self, run_id)

    @asynccontextmanager
    async def publishing(self, run_id: str, step_id: str) -> AsyncIterator[Publishing]:
        async with self._publish_locks.setdefault((run_id, step_id), asyncio.Lock()):
            yield _MemoryPublishing(self, run_id, step_id)

    async def create_run(self, record: RunRecord, events: Sequence[Event]) -> None:
        async with self._lock:
            if record.id in self._runs:
                raise ValueError(f"Run {record.id} already exists.")
            snapshot = _initial_snapshot(record.id, events)
            self._runs[record.id] = replace(
                record,
                created_at=to_milliseconds(record.created_at),
                steps=planned_steps(record, events),
                started_at=_earliest(record.started_at, first_start(events)),
            )
            self._events[record.id] = list(events)
            if snapshot is not None:
                self._snapshots[record.id] = snapshot

    async def get_run(self, run_id: str) -> RunRecord | None:
        return self._runs.get(run_id)

    async def list_runs(self, page: RunPage = RunPage()) -> list[RunRecord]:
        records = sorted(
            self._runs.values(),
            key=lambda record: (to_milliseconds(record.created_at), record.id),
            reverse=True,
        )
        return [record for record in records if _on_page(record, page)][: page.limit]

    async def events(self, run_id: str) -> list[Event]:
        events = list(self._events.get(run_id, []))
        self.events_read += len(events)
        return events

    async def run_state(self, run_id: str) -> Run:
        log = self._events.get(run_id, [])
        stored = self._snapshots.get(run_id)
        snapshot = None if stored is None else json.loads(stored)
        since = snapshot_seq(snapshot) or 0
        first = [(1, log[0])] if since and log else []
        rows = first + list(enumerate(log[since:], start=since + 1))
        self.events_read += len(rows)
        return fold(run_id, snapshot if since else None, rows)

    async def append(
        self,
        run_id: str,
        expected_seq: int,
        events: Sequence[Event],
        *,
        materialized: Sequence[tuple[str, str, str]] = (),
        attempts: Sequence[AttemptState] = (),
        checked: Sequence[CheckEvaluation] = (),
        state: str | None = None,
        snapshot: Run | None = None,
    ) -> bool:
        async with self._lock:
            log = self._events.get(run_id)
            if log is None or len(log) != expected_seq:
                return False
            written = None if snapshot is None else _snapshot_json(snapshot, len(log) + len(events))
            log.extend(events)
            if written is not None:
                self._snapshots[run_id] = written
            now = datetime.now(UTC)
            for asset, key, step_id in materialized:
                self._materialized[(asset, key)] = MaterializationRecord(
                    asset, key, run_id, step_id, now
                )
            for change in attempts:
                self._record_attempt(run_id, change)
            for evaluation in checked:
                self._record_check(run_id, evaluation)
            started = first_start(events)
            if started is not None:
                held = self._runs[run_id]
                self._runs[run_id] = replace(held, started_at=_earliest(held.started_at, started))
            if state is not None:
                self._runs[run_id] = replace(
                    self._runs[run_id], state=state, updated_at=datetime.now(UTC)
                )
            return True

    def _record_check(self, run_id: str, evaluation: CheckEvaluation) -> None:
        result = evaluation.result
        for key in evaluation.keys:
            index = (evaluation.asset, evaluation.check, key)
            kept = self._checks.get(index)
            built = self._materialized.get((evaluation.asset, key))
            newest = None if built is None else built.run_id
            if kept is not None and not _replaces(run_id, evaluation.at, kept, newest):
                continue
            self._checks[index] = CheckRecord(
                evaluation.asset,
                evaluation.check,
                key,
                run_id,
                evaluation.step_id,
                evaluation.attempt,
                result.passed,
                result.severity,
                evaluation.at,
                result,
            )

    def _record_attempt(self, run_id: str, change: AttemptState) -> None:
        launched = self._launched.get((run_id, change.step_id, change.attempt))
        # An attempt that never started is ordered by its launch.
        started_at = change.at if change.started or launched is None else launched[1]
        for key in change.keys:
            held = self._attempts.get((change.asset, key))
            if change.state == "running" or not change.started:
                if held is None or started_at >= held.started_at:
                    self._attempts[(change.asset, key)] = PartitionAttempt(
                        change.asset,
                        key,
                        run_id,
                        change.step_id,
                        change.attempt,
                        change.state,
                        started_at,
                        change.at,
                    )
            elif held is not None and (held.run_id, held.step_id, held.attempt) == (
                run_id,
                change.step_id,
                change.attempt,
            ):
                self._attempts[(change.asset, key)] = replace(
                    held, state=change.state, recorded_at=change.at
                )

    async def replace_coordinator(
        self, run_id: str, observed: str | None, workflow_run_id: str
    ) -> bool:
        # The run's lock, then the ledger's: the order its writers take them in.
        async with self._run_locks.setdefault(run_id, asyncio.Lock()), self._lock:
            record = self._runs.get(run_id)
            if (
                record is None
                or record.workflow_run_id != observed
                or record.state in TERMINAL_STATES
            ):
                return False
            self._runs[run_id] = replace(
                record, workflow_run_id=workflow_run_id, updated_at=datetime.now(UTC)
            )
            return True

    async def claim_launch(
        self,
        run_id: str,
        step_id: str,
        attempt: int,
        workflow_run_id: str,
        *,
        as_of: int,
        at: datetime,
        pool: str | None = None,
        limit: int | None = None,
        ttl_seconds: float = 0.0,
        replacing: str | None = None,
    ) -> Claim:
        # The run's lock, then the ledger's: the order its writers take them in.
        async with self._run_locks.setdefault(run_id, asyncio.Lock()), self._lock:
            key = (run_id, step_id, attempt)
            recorded = self._launched.get(key)
            if recorded is not None and replacing is None:
                return Claim(LAUNCHED, recorded[0])
            if replacing is not None and (recorded is None or recorded[0] != replacing):
                return Claim(STALE)
            if _touched(self._events.get(run_id, [])[as_of:], step_id):
                return Claim(STALE)
            if pool is not None and limit is not None:
                if not self._seat(key, pool, limit, at, ttl_seconds):
                    return Claim(FULL)
            launched_at = at if recorded is None else recorded[1]
            self._launched[key] = (workflow_run_id, launched_at)
            return Claim(CLAIMED, workflow_run_id)

    async def admit(
        self,
        run_id: str,
        step_id: str,
        attempt: int,
        *,
        at: datetime,
        pool: str,
        limit: int,
        ttl_seconds: float,
    ) -> bool:
        async with self._lock:
            return self._seat((run_id, step_id, attempt), pool, limit, at, ttl_seconds)

    async def seat_publication(
        self,
        run_id: str,
        step_id: str,
        attempt: int,
        *,
        at: datetime,
        pool: str,
        limit: int,
        ttl_seconds: float,
    ) -> bool:
        async with self._lock:
            return self._seat(
                (run_id, step_id, attempt),
                pool,
                limit,
                at,
                ttl_seconds,
                leases=self._publication_leases,
            )

    async def renew_publication(
        self, run_id: str, step_id: str, attempt: int, *, at: datetime, ttl_seconds: float
    ) -> bool:
        async with self._lock:
            key = (run_id, step_id, attempt)
            held = self._publication_leases.get(key)
            if held is None or held[1] <= at:
                return False
            self._publication_leases[key] = (held[0], at + timedelta(seconds=ttl_seconds))
            return True

    async def release_publication(self, run_id: str, step_id: str, attempt: int) -> None:
        async with self._lock:
            self._publication_leases.pop((run_id, step_id, attempt), None)

    def _seat(
        self,
        key: tuple[str, str, int],
        pool: str,
        limit: int,
        at: datetime,
        ttl: float,
        *,
        leases: dict[tuple[str, str, int], tuple[str, datetime]] | None = None,
    ) -> bool:
        """Renews the attempt's live seat, or takes one if the pool has room."""
        leases = self._leases if leases is None else leases
        held = leases.get(key)
        others = sum(
            1
            for other, (name, expires) in leases.items()
            if name == pool and expires > at and other != key
        )
        if (held is None or held[1] <= at) and others >= limit:
            return False
        leases[key] = (pool, at + timedelta(seconds=ttl))
        return True

    async def launches(self, run_id: str) -> dict[tuple[str, int], str | None]:
        return {
            (step_id, attempt): workflow_run_id
            for (run, step_id, attempt), (workflow_run_id, _) in self._launched.items()
            if run == run_id
        }

    # @legacy pipeline-engine.ledger-in-place-upgrades
    def record_legacy_launch(self, run_id: str, step_id: str, attempt: int) -> None:
        """A launch as releases before claimed ids recorded it; for tests."""
        self._launched[(run_id, step_id, attempt)] = (None, datetime.now(UTC))

    def leases(self, at: datetime) -> dict[tuple[str, str, int], str]:
        """The pool seats live at ``at``, by attempt; for tests."""
        return {key: pool for key, (pool, expires) in self._leases.items() if expires > at}

    def publication_leases(self, at: datetime) -> dict[tuple[str, str, int], str]:
        """The publication seats live at ``at``, by attempt; for tests."""
        return {
            key: pool for key, (pool, expires) in self._publication_leases.items() if expires > at
        }

    def drop_snapshot(self, run_id: str) -> None:
        """Forgets the run's snapshot, as for a run recorded before snapshots; for tests."""
        self._snapshots.pop(run_id, None)

    def snapshot_of(self, run_id: str) -> Mapping[str, object] | None:
        """The run's stored snapshot; for tests."""
        stored = self._snapshots.get(run_id)
        return None if stored is None else json.loads(stored)

    async def materializations(self, assets: Collection[str]) -> DictIndex:
        wanted = set(assets)
        partitions: dict[str, set[str]] = {}
        for asset, key in self._materialized:
            if asset in wanted:
                partitions.setdefault(asset, set()).add(key)
        return DictIndex(
            frozenset(asset for asset, keys in partitions.items() if "" in keys),
            {asset: frozenset(keys - {""}) for asset, keys in partitions.items()},
        )

    async def latest_materializations(
        self, assets: Sequence[str]
    ) -> dict[str, MaterializationRecord]:
        wanted = set(assets)
        latest: dict[str, MaterializationRecord] = {}
        for row in self._materialized.values():
            if row.asset not in wanted:
                continue
            known = latest.get(row.asset)
            if known is None or (row.recorded_at, row.partition_key) > (
                known.recorded_at,
                known.partition_key,
            ):
                latest[row.asset] = row
        return latest

    async def asset_materializations(
        self, asset: str, keys: Sequence[str]
    ) -> list[MaterializationRecord]:
        return [row for key in keys if (row := self._materialized.get((asset, key))) is not None]

    async def materializations_of(
        self, partitions: Sequence[tuple[str, str]]
    ) -> dict[tuple[str, str], MaterializationRecord]:
        return {
            partition: row
            for partition in partitions
            if (row := self._materialized.get(partition)) is not None
        }

    async def partition_attempts(self, asset: str, keys: Sequence[str]) -> list[PartitionAttempt]:
        return [row for key in keys if (row := self._attempts.get((asset, key))) is not None]

    async def check_results(
        self, asset: str, checks: Sequence[str], keys: Sequence[str]
    ) -> list[CheckRecord]:
        return [
            replace(row, result=None)
            for check in checks
            for key in keys
            if (row := self._checks.get((asset, check, key))) is not None
        ]

    async def latest_check_results(
        self, checks: Sequence[tuple[str, str]], *, whole: bool = False
    ) -> dict[tuple[str, str], CheckRecord]:
        wanted = set(checks)
        latest: dict[tuple[str, str], CheckRecord] = {}
        for row in self._checks.values():
            pair = (row.asset, row.check)
            known = latest.get(pair)
            if pair in wanted and (
                known is None
                or (row.evaluated_at, row.partition_key) > (known.evaluated_at, known.partition_key)
            ):
                latest[pair] = row
        return {pair: row if whole else replace(row, result=None) for pair, row in latest.items()}

    async def active_runs(self, limit: int) -> list[RunRecord]:
        return [
            record
            for record in await self.list_runs(RunPage(len(self._runs) or 1))
            if record.state not in TERMINAL_STATES
        ][:limit]

    async def latest_runs(self, assets: Sequence[str]) -> dict[str, RunRecord]:
        wanted = set(assets)
        newest: dict[str, PartitionAttempt] = {}
        for row in self._attempts.values():
            known = newest.get(row.asset)
            if row.asset in wanted and (
                known is None
                or (row.started_at, row.partition_key) > (known.started_at, known.partition_key)
            ):
                newest[row.asset] = row
        return {
            asset: self._runs[row.run_id]
            for asset, row in newest.items()
            if row.run_id in self._runs
        }

    async def events_of(self, run_ids: Sequence[str]) -> dict[str, list[Event]]:
        logs = {run_id: list(self._events[run_id]) for run_id in run_ids if run_id in self._events}
        self.events_read += sum(len(events) for events in logs.values())
        return logs

    async def release_lease(self, run_id: str, step_id: str, attempt: int) -> None:
        async with self._lock:
            self._leases.pop((run_id, step_id, attempt), None)

    async def write_log(self, run_id: str, step_id: str, attempt: int, tail: str) -> None:
        async with self._lock:
            self._logs[(run_id, step_id, attempt)] = (tail, datetime.now(UTC))

    async def read_log(self, run_id: str, step_id: str, attempt: int) -> str | None:
        entry = self._logs.get((run_id, step_id, attempt))
        return None if entry is None else entry[0]

    async def log_index(self, run_id: str) -> list[StepLogEntry]:
        return [
            StepLogEntry(step_id, attempt, recorded_at, len(tail.encode("utf-8", "surrogatepass")))
            for (run, step_id, attempt), (tail, recorded_at) in sorted(self._logs.items())
            if run == run_id
        ]

    async def read_logs_of(
        self, run_id: str, attempts: Sequence[tuple[str, int, int]]
    ) -> dict[tuple[str, int], TailRead]:
        read: dict[tuple[str, int], TailRead] = {}
        for step_id, attempt, budgeted in attempts:
            entry = self._logs.get((run_id, step_id, attempt))
            if entry is None:
                continue
            size = len(entry[0].encode("utf-8", "surrogatepass"))
            read[(step_id, attempt)] = TailRead(entry[0] if size <= budgeted else None, size)
        return read


class _MemoryPublishing:
    def __init__(self, ledger: MemoryLedger, run_id: str, step_id: str) -> None:
        self._ledger = ledger
        self._run_id = run_id
        self._step_id = step_id

    async def run_state(self) -> Run:
        return await self._ledger.run_state(self._run_id)

    async def publish_jobs(self) -> list[tuple[int, str, str]]:
        return [
            (attempt, job_id, location)
            for (run, step, attempt, _), (job_id, location) in sorted(
                self._ledger._publish_jobs.items()
            )
            if (run, step) == (self._run_id, self._step_id)
        ]

    async def register_job(
        self,
        attempt: int,
        ordinal: int,
        job_id: str,
        location: str,
        at: datetime,
        expected: Callable[[Run], bool],
    ) -> bool:
        # One process holds the lock throughout, so one judgment covers registration and submission.
        if not expected(await self.run_state()):
            return False
        key = (self._run_id, self._step_id, attempt, ordinal)
        self._ledger._publish_jobs.setdefault(key, (job_id, location))
        return True


class _MemoryRunLog:
    def __init__(self, ledger: MemoryLedger, run_id: str) -> None:
        self._ledger = ledger
        self._run_id = run_id

    async def run_state(self) -> Run:
        return await self._ledger.run_state(self._run_id)

    async def launch_of(self, step_id: str, attempt: int) -> str | None:
        launch = self._ledger._launched.get((self._run_id, step_id, attempt))
        return None if launch is None else launch[0]

    async def coordinator(self) -> str | None:
        record = self._ledger._runs.get(self._run_id)
        return None if record is None else record.workflow_run_id

    async def append(
        self,
        expected_seq: int,
        events: Sequence[Event],
        *,
        materialized: Sequence[tuple[str, str, str]] = (),
        attempts: Sequence[AttemptState] = (),
        checked: Sequence[CheckEvaluation] = (),
        state: str | None = None,
        snapshot: Run | None = None,
    ) -> bool:
        return await self._ledger.append(
            self._run_id,
            expected_seq,
            events,
            materialized=materialized,
            attempts=attempts,
            checked=checked,
            state=state,
            snapshot=snapshot,
        )


class PostgresLedger:
    """The ledger in the workspace database, schema ``pipeline_engine``."""

    def __init__(self, url: str) -> None:
        self._url = url
        self._plans: dict[str, RunCreated] = {}

    async def _connect(self) -> AsyncConnection[Any]:
        import psycopg

        connection = await psycopg.AsyncConnection.connect(self._url)
        # READ COMMITTED whatever the database's or role's default: the asset lock relies on each
        # statement seeing what was committed while it waited (see ASSET_LOCK_SQL).
        await connection.set_isolation_level(psycopg.IsolationLevel.READ_COMMITTED)
        return connection

    async def migrate(self, *, adopt_dagster: bool = True) -> None:
        async with await self._connect() as connection:
            await _allow_waits(connection)
            await connection.execute(MIGRATION_LOCK_SQL, (f"{SCHEMA}.migrate",))
            cursor = await connection.execute(
                "SELECT 1 FROM pg_namespace WHERE nspname = %s", (SCHEMA,)
            )
            if await cursor.fetchone() is None:
                await connection.execute(CREATE_SCHEMA_SQL)
            await connection.execute(SCHEMA_SQL)
            # Altering a table locks it against every reader, even when IF NOT EXISTS makes it
            # change nothing, so it is altered only when the column is missing.
            # @legacy pipeline-engine.ledger-in-place-upgrades
            if not await _has_column(connection, "runs", "steps"):
                await connection.execute(STEPS_UPGRADE_SQL)
            if not await _has_column(connection, "launches", "workflow_run_id"):
                await connection.execute(LAUNCHES_UPGRADE_SQL)
            if not await _has_column(connection, "publish_jobs", "location"):
                for statement in PUBLISH_JOBS_UPGRADE_SQL:
                    await connection.execute(statement)
            if not await _has_table(connection, "run_snapshots"):
                await connection.execute(SNAPSHOTS_UPGRADE_SQL)
            # @legacy pipeline-engine.runs-before-start-and-schedule
            for column in RUN_START_AND_SCHEDULE_COLUMNS:
                if not await _has_column(connection, "runs", column):
                    await connection.execute(RUN_START_AND_SCHEDULE_UPGRADE_SQL)
                    break
            # @legacy pipeline-engine.dagster-materialization-import
            if adopt_dagster:
                await _fold_dagster_import(connection)
            await connection.commit()

    @asynccontextmanager
    async def exclusive(self, run_id: str) -> AsyncIterator[RunLog]:
        # The connection's transaction holds the lock from the read to the append's commit; a
        # writer that reads and refuses commits on leaving, which releases it too.
        async with await self._connect() as connection:
            await _allow_waits(connection)
            await connection.execute(RUN_LOCK_SQL, (f"{SCHEMA}.run.{run_id}",))
            yield _PostgresRunLog(connection, run_id, self._plans)

    @asynccontextmanager
    async def publishing(self, run_id: str, step_id: str) -> AsyncIterator[Publishing]:
        # The handle owns this connection: its transactions hold the lock, and every read and
        # registration under the lock goes through it. A holder that dies drops the connection,
        # which ends its transaction and releases the lock. Leaving ends the last transaction,
        # which holds only the lock and reads; leaving on an error rolls it back and never hides
        # that error behind a connection that is gone.
        async with await self._connect() as connection:
            handle = _PostgresPublishing(connection, run_id, step_id, self._plans)
            await handle.lock()
            yield handle

    async def create_run(self, record: RunRecord, events: Sequence[Event]) -> None:
        snapshot = _initial_snapshot(record.id, events)
        async with await self._connect() as connection:
            await connection.execute(
                f"INSERT INTO {SCHEMA}.runs (id, job, selection, state, workflow_run_id, "
                "created_at, updated_at, steps, started_at, schedule, scheduled_for) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    record.id,
                    record.job,
                    json.dumps(selection_to_dict(record.selection)),
                    record.state,
                    record.workflow_run_id,
                    to_milliseconds(record.created_at),
                    to_milliseconds(record.created_at),
                    planned_steps(record, events),
                    _earliest(record.started_at, first_start(events)),
                    None if record.schedule is None else record.schedule.name,
                    None if record.schedule is None else record.schedule.scheduled_for,
                ),
            )
            await self._insert_events(connection, record.id, 0, events)
            if snapshot is not None:
                await _write_snapshot(connection, record.id, len(events), snapshot)
            await connection.commit()

    async def get_run(self, run_id: str) -> RunRecord | None:
        async with await self._connect() as connection:
            cursor = await connection.execute(
                f"SELECT {RUN_COLUMNS} FROM {SCHEMA}.runs WHERE id = %s",
                (run_id,),
            )
            row = await cursor.fetchone()
        return None if row is None else _record(row)

    async def list_runs(self, page: RunPage = RunPage()) -> list[RunRecord]:
        conditions: list[str] = []
        parameters: list[object] = []
        if page.before is not None:
            conditions.append("(created_at, id) < (%s, %s)")
            parameters.extend(page.before)
        if page.job is not None:
            conditions.append("job = %s")
            parameters.append(page.job)
        if page.kind == "job":
            conditions.append("job IS NOT NULL")
        elif page.kind == "assets":
            conditions.append("job IS NULL")
        where = f"WHERE {' AND '.join(conditions)} " if conditions else ""
        async with await self._connect() as connection:
            cursor = await connection.execute(
                f"SELECT {RUN_COLUMNS} FROM {SCHEMA}.runs {where}"
                "ORDER BY created_at DESC, id DESC LIMIT %s",
                (*parameters, page.limit),
            )
            rows = await cursor.fetchall()
        return [_record(row) for row in rows]

    async def events(self, run_id: str) -> list[Event]:
        async with await self._connect() as connection:
            return await _read_events(connection, run_id)

    async def run_state(self, run_id: str) -> Run:
        async with await self._connect() as connection:
            return await _read_run(connection, run_id, self._plans)

    async def append(
        self,
        run_id: str,
        expected_seq: int,
        events: Sequence[Event],
        *,
        materialized: Sequence[tuple[str, str, str]] = (),
        attempts: Sequence[AttemptState] = (),
        checked: Sequence[CheckEvaluation] = (),
        state: str | None = None,
        snapshot: Run | None = None,
    ) -> bool:
        async with await self._connect() as connection:
            return await self._append(
                connection,
                run_id,
                expected_seq,
                events,
                materialized=materialized,
                attempts=attempts,
                checked=checked,
                state=state,
                snapshot=snapshot,
            )

    @classmethod
    async def _append(
        cls,
        connection: AsyncConnection[Any],
        run_id: str,
        expected_seq: int,
        events: Sequence[Event],
        *,
        materialized: Sequence[tuple[str, str, str]],
        attempts: Sequence[AttemptState],
        checked: Sequence[CheckEvaluation],
        state: str | None,
        snapshot: Run | None,
    ) -> bool:
        import psycopg

        seq = expected_seq + len(events)
        written = None if snapshot is None else _snapshot_json(snapshot, seq)
        try:
            await cls._insert_events(connection, run_id, expected_seq, events)
        except psycopg.errors.UniqueViolation:
            await connection.rollback()
            return False
        if written is not None:
            await _write_snapshot(connection, run_id, seq, written)
        # Each asset's lock before the first statement that reads or writes its
        # materializations or check results: see ASSET_LOCK_SQL.
        for asset in sorted({row[0] for row in materialized} | {e.asset for e in checked}):
            await connection.execute(ASSET_LOCK_SQL, (asset,))
        now = datetime.now(UTC)
        # One statement for every row: a step may cover years of days. A row named twice
        # keeps its last step, as one upsert per row would.
        rows = {(asset, key): step_id for asset, key, step_id in materialized}
        if rows:
            await connection.execute(
                f"INSERT INTO {SCHEMA}.materializations (asset, partition_key, run_id, "
                "step_id, recorded_at) SELECT made.asset, made.partition_key, %s, "
                "made.step_id, %s FROM unnest(%s::text[], %s::text[], %s::text[]) "
                "AS made(asset, partition_key, step_id) "
                "ON CONFLICT (asset, partition_key) DO UPDATE SET run_id = EXCLUDED.run_id, "
                "step_id = EXCLUDED.step_id, recorded_at = EXCLUDED.recorded_at",
                (
                    run_id,
                    now,
                    [asset for asset, _ in rows],
                    [key for _, key in rows],
                    list(rows.values()),
                ),
            )
        for change in attempts:
            await cls._record_attempt(connection, run_id, change)
        for evaluation in checked:
            await cls._record_check(connection, run_id, evaluation)
        started = first_start(events)
        if started is not None:
            # The run's start is its earliest step start, so a later one leaves the row alone. A
            # run without one recorded takes its log's earliest too: it may have started before
            # the column was added (@legacy pipeline-engine.runs-before-start-and-schedule).
            await connection.execute(
                f"UPDATE {SCHEMA}.runs SET started_at = LEAST(%s, COALESCE(started_at, ("
                "SELECT min((logged.event ->> 'at')::timestamptz) "
                f"FROM {SCHEMA}.run_events AS logged WHERE logged.run_id = {SCHEMA}.runs.id "
                "AND logged.seq > 1 AND logged.event ->> 'type' = 'step_started'))) "
                "WHERE id = %s AND (started_at IS NULL OR started_at > %s)",
                (started, run_id, started),
            )
        if state is not None:
            await connection.execute(
                f"UPDATE {SCHEMA}.runs SET state = %s, updated_at = %s WHERE id = %s",
                (state, now, run_id),
            )
        await connection.commit()
        return True

    @staticmethod
    async def _record_check(
        connection: AsyncConnection[Any], run_id: str, evaluation: CheckEvaluation
    ) -> None:
        """One statement per check step, however many partitions it covers, by the rule of
        :func:`_replaces`, the run that made each partition's newest materialization read in the
        same statement."""
        result = evaluation.result
        await connection.execute(
            f"INSERT INTO {SCHEMA}.check_results AS kept (asset, check_name, partition_key, "
            "run_id, step_id, attempt, passed, severity, description, metadata, truncated, "
            "evaluated_at) SELECT %s, %s, covered.partition_key, %s, %s, %s, %s, %s, %s, "
            "%s::jsonb, %s, %s FROM unnest(%s::text[]) AS covered(partition_key) "
            "ON CONFLICT (asset, check_name, partition_key) DO UPDATE SET "
            "run_id = EXCLUDED.run_id, step_id = EXCLUDED.step_id, attempt = EXCLUDED.attempt, "
            "passed = EXCLUDED.passed, severity = EXCLUDED.severity, "
            "description = EXCLUDED.description, metadata = EXCLUDED.metadata, "
            "truncated = EXCLUDED.truncated, evaluated_at = EXCLUDED.evaluated_at "
            f"WHERE EXCLUDED.run_id = ({NEWEST_BUILD_SQL}) OR (kept.run_id IS DISTINCT FROM "
            f"({NEWEST_BUILD_SQL}) AND kept.evaluated_at <= EXCLUDED.evaluated_at)",
            (
                evaluation.asset,
                evaluation.check,
                run_id,
                evaluation.step_id,
                evaluation.attempt,
                result.passed,
                result.severity,
                result.description,
                json.dumps(dict(result.metadata), ensure_ascii=False, separators=(",", ":")),
                result.truncated,
                evaluation.at,
                list(evaluation.keys),
            ),
        )

    @staticmethod
    async def _record_attempt(
        connection: AsyncConnection[Any], run_id: str, change: AttemptState
    ) -> None:
        """One statement per step attempt, however many partitions the step covers."""
        if change.state == "running" or not change.started:
            # A start takes its partitions from older attempts; an attempt that failed without
            # starting takes them as of its launch.
            await connection.execute(
                f"INSERT INTO {SCHEMA}.partition_attempts AS held (asset, partition_key, run_id, "
                "step_id, attempt, state, started_at, recorded_at) "
                "SELECT %s, covered.partition_key, %s, %s, %s, %s, "
                f"COALESCE((SELECT launched_at FROM {SCHEMA}.launches WHERE NOT %s "
                "AND run_id = %s AND step_id = %s AND attempt = %s), %s), %s "
                "FROM unnest(%s::text[]) AS covered(partition_key) "
                "ON CONFLICT (asset, partition_key) DO UPDATE SET run_id = EXCLUDED.run_id, "
                "step_id = EXCLUDED.step_id, attempt = EXCLUDED.attempt, state = EXCLUDED.state, "
                "started_at = EXCLUDED.started_at, recorded_at = EXCLUDED.recorded_at "
                "WHERE EXCLUDED.started_at >= held.started_at",
                (
                    change.asset,
                    run_id,
                    change.step_id,
                    change.attempt,
                    change.state,
                    change.started,
                    run_id,
                    change.step_id,
                    change.attempt,
                    change.at,
                    change.at,
                    list(change.keys),
                ),
            )
            return
        await connection.execute(
            f"UPDATE {SCHEMA}.partition_attempts SET state = %s, recorded_at = %s "
            "WHERE asset = %s AND partition_key = ANY(%s) AND run_id = %s AND step_id = %s "
            "AND attempt = %s",
            (
                change.state,
                change.at,
                change.asset,
                list(change.keys),
                run_id,
                change.step_id,
                change.attempt,
            ),
        )

    async def replace_coordinator(
        self, run_id: str, observed: str | None, workflow_run_id: str
    ) -> bool:
        async with await self._connect() as connection:
            # Under the run's lock, which every append that ends the run holds too.
            await _allow_waits(connection)
            await connection.execute(RUN_LOCK_SQL, (f"{SCHEMA}.run.{run_id}",))
            cursor = await connection.execute(
                f"UPDATE {SCHEMA}.runs SET workflow_run_id = %s, updated_at = %s "
                "WHERE id = %s AND workflow_run_id IS NOT DISTINCT FROM %s::text "
                f"AND state NOT IN {TERMINAL_SQL}",
                (workflow_run_id, datetime.now(UTC), run_id, observed),
            )
            replaced = cursor.rowcount == 1
            await connection.commit()
            return replaced

    async def claim_launch(
        self,
        run_id: str,
        step_id: str,
        attempt: int,
        workflow_run_id: str,
        *,
        as_of: int,
        at: datetime,
        pool: str | None = None,
        limit: int | None = None,
        ttl_seconds: float = 0.0,
        replacing: str | None = None,
    ) -> Claim:
        async with await self._connect() as connection:
            await _allow_waits(connection)
            # The pool's lock before the run's, everywhere both are taken.
            if pool is not None and limit is not None:
                await connection.execute(POOL_LOCK_SQL, (f"{SCHEMA}.pool.{pool}",))
            await connection.execute(RUN_LOCK_SQL, (f"{SCHEMA}.run.{run_id}",))
            cursor = await connection.execute(
                f"SELECT workflow_run_id FROM {SCHEMA}.launches "
                "WHERE run_id = %s AND step_id = %s AND attempt = %s",
                (run_id, step_id, attempt),
            )
            row = await cursor.fetchone()
            recorded = None if row is None or row[0] is None else str(row[0])
            if row is not None and replacing is None:
                await connection.rollback()
                return Claim(LAUNCHED, recorded)
            if (replacing is not None and recorded != replacing) or await _touched_since(
                connection, run_id, as_of, step_id
            ):
                await connection.rollback()
                return Claim(STALE)
            if (
                pool is not None
                and limit is not None
                and not await _take_seat(
                    connection, (run_id, step_id, attempt), pool, limit, at, ttl_seconds
                )
            ):
                await connection.rollback()
                return Claim(FULL)
            if row is None:
                await connection.execute(
                    f"INSERT INTO {SCHEMA}.launches (run_id, step_id, attempt, launched_at, "
                    "workflow_run_id) VALUES (%s, %s, %s, %s, %s)",
                    (run_id, step_id, attempt, at, workflow_run_id),
                )
            else:
                await connection.execute(
                    f"UPDATE {SCHEMA}.launches SET workflow_run_id = %s "
                    "WHERE run_id = %s AND step_id = %s AND attempt = %s",
                    (workflow_run_id, run_id, step_id, attempt),
                )
            await connection.commit()
            return Claim(CLAIMED, workflow_run_id)

    async def admit(
        self,
        run_id: str,
        step_id: str,
        attempt: int,
        *,
        at: datetime,
        pool: str,
        limit: int,
        ttl_seconds: float,
    ) -> bool:
        async with await self._connect() as connection:
            await _allow_waits(connection)
            await connection.execute(POOL_LOCK_SQL, (f"{SCHEMA}.pool.{pool}",))
            seated = await _take_seat(
                connection, (run_id, step_id, attempt), pool, limit, at, ttl_seconds
            )
            await connection.commit()
            return seated

    async def seat_publication(
        self,
        run_id: str,
        step_id: str,
        attempt: int,
        *,
        at: datetime,
        pool: str,
        limit: int,
        ttl_seconds: float,
    ) -> bool:
        async with await self._connect() as connection:
            await _allow_waits(connection)
            await connection.execute(POOL_LOCK_SQL, (f"{SCHEMA}.publication.{pool}",))
            seated = await _take_seat(
                connection,
                (run_id, step_id, attempt),
                pool,
                limit,
                at,
                ttl_seconds,
                leases="publication_leases",
            )
            await connection.commit()
            return seated

    async def renew_publication(
        self, run_id: str, step_id: str, attempt: int, *, at: datetime, ttl_seconds: float
    ) -> bool:
        async with await self._connect() as connection:
            await _allow_waits(connection)
            key = (run_id, step_id, attempt)
            cursor = await connection.execute(
                f"SELECT pool FROM {SCHEMA}.publication_leases WHERE run_id = %s "
                "AND step_id = %s AND attempt = %s AND expires_at > %s",
                (*key, at),
            )
            row = await cursor.fetchone()
            if row is None:
                await connection.commit()
                return False
            pool = str(row[0])
            await connection.execute(POOL_LOCK_SQL, (f"{SCHEMA}.publication.{pool}",))
            # Judged again under the pool's lock: a seat that expired meanwhile stays expired.
            cursor = await connection.execute(
                f"UPDATE {SCHEMA}.publication_leases SET expires_at = %s WHERE run_id = %s "
                "AND step_id = %s AND attempt = %s AND pool = %s AND expires_at > %s",
                (at + timedelta(seconds=ttl_seconds), *key, pool, at),
            )
            renewed = cursor.rowcount == 1
            await connection.commit()
            return renewed

    async def release_publication(self, run_id: str, step_id: str, attempt: int) -> None:
        async with await self._connect() as connection:
            await connection.execute(
                f"DELETE FROM {SCHEMA}.publication_leases WHERE run_id = %s AND step_id = %s "
                "AND attempt = %s",
                (run_id, step_id, attempt),
            )
            await connection.commit()

    async def launches(self, run_id: str) -> dict[tuple[str, int], str | None]:
        async with await self._connect() as connection:
            cursor = await connection.execute(
                f"SELECT step_id, attempt, workflow_run_id FROM {SCHEMA}.launches "
                "WHERE run_id = %s",
                (run_id,),
            )
            rows = await cursor.fetchall()
        return {
            (str(step_id), int(attempt)): None if workflow_run_id is None else str(workflow_run_id)
            for step_id, attempt, workflow_run_id in rows
        }

    async def materializations(self, assets: Collection[str]) -> DictIndex:
        if not assets:
            return DictIndex()
        async with await self._connect() as connection:
            cursor = await connection.execute(
                f"SELECT asset, partition_key FROM {SCHEMA}.materializations WHERE asset = ANY(%s)",
                (sorted(assets),),
            )
            rows = await cursor.fetchall()
        partitions: dict[str, set[str]] = {}
        for asset, key in rows:
            partitions.setdefault(asset, set()).add(key)
        return DictIndex(
            frozenset(asset for asset, keys in partitions.items() if "" in keys),
            {asset: frozenset(keys - {""}) for asset, keys in partitions.items()},
        )

    async def latest_materializations(
        self, assets: Sequence[str]
    ) -> dict[str, MaterializationRecord]:
        if not assets:
            return {}
        async with await self._connect() as connection:
            # Per asset, the first entry of the newest-first index.
            cursor = await connection.execute(
                f"SELECT newest.* FROM unnest(%s::text[]) AS wanted(asset) CROSS JOIN LATERAL ("
                f"SELECT {MATERIALIZATION_COLUMNS} FROM {SCHEMA}.materializations "
                "WHERE asset = wanted.asset ORDER BY recorded_at DESC, partition_key DESC "
                "LIMIT 1) AS newest",
                (list(assets),),
            )
            rows = await cursor.fetchall()
        return {row.asset: row for row in (_materialization(values) for values in rows)}

    async def asset_materializations(
        self, asset: str, keys: Sequence[str]
    ) -> list[MaterializationRecord]:
        if not keys:
            return []
        async with await self._connect() as connection:
            cursor = await connection.execute(
                f"SELECT {MATERIALIZATION_COLUMNS} FROM {SCHEMA}.materializations "
                "WHERE asset = %s AND partition_key = ANY(%s)",
                (asset, list(keys)),
            )
            rows = await cursor.fetchall()
        return [_materialization(values) for values in rows]

    async def materializations_of(
        self, partitions: Sequence[tuple[str, str]]
    ) -> dict[tuple[str, str], MaterializationRecord]:
        if not partitions:
            return {}
        async with await self._connect() as connection:
            cursor = await connection.execute(
                f"SELECT {MATERIALIZATION_COLUMNS} FROM {SCHEMA}.materializations "
                "WHERE (asset, partition_key) IN (SELECT * FROM unnest(%s::text[], %s::text[]))",
                ([asset for asset, _ in partitions], [key for _, key in partitions]),
            )
            rows = await cursor.fetchall()
        return {
            (row.asset, row.partition_key): row
            for row in (_materialization(values) for values in rows)
        }

    async def partition_attempts(self, asset: str, keys: Sequence[str]) -> list[PartitionAttempt]:
        if not keys:
            return []
        async with await self._connect() as connection:
            cursor = await connection.execute(
                f"SELECT {ATTEMPT_COLUMNS} FROM {SCHEMA}.partition_attempts "
                "WHERE asset = %s AND partition_key = ANY(%s)",
                (asset, list(keys)),
            )
            rows = await cursor.fetchall()
        return [_attempt(values) for values in rows]

    async def check_results(
        self, asset: str, checks: Sequence[str], keys: Sequence[str]
    ) -> list[CheckRecord]:
        if not checks or not keys:
            return []
        async with await self._connect() as connection:
            cursor = await connection.execute(
                f"SELECT {CHECK_COLUMNS} FROM {SCHEMA}.check_results WHERE asset = %s "
                "AND check_name = ANY(%s) AND partition_key = ANY(%s)",
                (asset, list(checks), list(keys)),
            )
            rows = await cursor.fetchall()
        return [_check_record(values) for values in rows]

    async def latest_check_results(
        self, checks: Sequence[tuple[str, str]], *, whole: bool = False
    ) -> dict[tuple[str, str], CheckRecord]:
        if not checks:
            return {}
        columns = f"{CHECK_COLUMNS}, description, metadata, truncated" if whole else CHECK_COLUMNS
        async with await self._connect() as connection:
            # Per check, the first entry of the newest-first index.
            cursor = await connection.execute(
                "SELECT newest.* FROM unnest(%s::text[], %s::text[]) AS wanted(asset, check_name) "
                f"CROSS JOIN LATERAL (SELECT {columns} FROM {SCHEMA}.check_results "
                "WHERE asset = wanted.asset AND check_name = wanted.check_name "
                "ORDER BY evaluated_at DESC, partition_key DESC LIMIT 1) AS newest",
                ([asset for asset, _ in checks], [check for _, check in checks]),
            )
            rows = await cursor.fetchall()
        return {
            (record.asset, record.check): record
            for record in (_check_record(values) for values in rows)
        }

    async def active_runs(self, limit: int) -> list[RunRecord]:
        async with await self._connect() as connection:
            # The predicate and order are the ``runs_active_newest`` index's, so only the
            # newest active runs are read.
            cursor = await connection.execute(
                f"SELECT {RUN_COLUMNS} FROM {SCHEMA}.runs WHERE state NOT IN {TERMINAL_SQL} "
                "ORDER BY created_at DESC, id DESC LIMIT %s",
                (limit,),
            )
            rows = await cursor.fetchall()
        return [_record(row) for row in rows]

    async def latest_runs(self, assets: Sequence[str]) -> dict[str, RunRecord]:
        if not assets:
            return {}
        async with await self._connect() as connection:
            # Per asset, the first entry of the newest-first attempt index, and its run.
            cursor = await connection.execute(
                f"SELECT wanted.asset, {run_columns('r')} FROM unnest(%s::text[]) "
                "AS wanted(asset) CROSS JOIN LATERAL ("
                f"SELECT run_id FROM {SCHEMA}.partition_attempts WHERE asset = wanted.asset "
                "ORDER BY started_at DESC, partition_key DESC LIMIT 1) AS newest "
                f"JOIN {SCHEMA}.runs AS r ON r.id = newest.run_id",
                (list(assets),),
            )
            rows = await cursor.fetchall()
        return {str(row[0]): _record(row[1:]) for row in rows}

    async def events_of(self, run_ids: Sequence[str]) -> dict[str, list[Event]]:
        if not run_ids:
            return {}
        async with await self._connect() as connection:
            cursor = await connection.execute(
                f"SELECT run_id, event FROM {SCHEMA}.run_events WHERE run_id = ANY(%s) "
                "ORDER BY run_id, seq",
                (list(run_ids),),
            )
            rows = await cursor.fetchall()
        logs: dict[str, list[Event]] = {}
        for run_id, event in rows:
            logs.setdefault(str(run_id), []).append(event_from_dict(event))
        return logs

    async def release_lease(self, run_id: str, step_id: str, attempt: int) -> None:
        async with await self._connect() as connection:
            await connection.execute(
                f"DELETE FROM {SCHEMA}.pool_leases WHERE run_id = %s AND step_id = %s "
                "AND attempt = %s",
                (run_id, step_id, attempt),
            )
            await connection.commit()

    async def write_log(self, run_id: str, step_id: str, attempt: int, tail: str) -> None:
        async with await self._connect() as connection:
            await connection.execute(
                f"INSERT INTO {SCHEMA}.step_logs (run_id, step_id, attempt, tail, recorded_at) "
                "VALUES (%s, %s, %s, %s, %s) ON CONFLICT (run_id, step_id, attempt) DO UPDATE SET "
                "tail = EXCLUDED.tail, recorded_at = EXCLUDED.recorded_at",
                (run_id, step_id, attempt, tail, datetime.now(UTC)),
            )
            await connection.commit()

    async def read_log(self, run_id: str, step_id: str, attempt: int) -> str | None:
        async with await self._connect() as connection:
            cursor = await connection.execute(
                f"SELECT tail FROM {SCHEMA}.step_logs WHERE run_id = %s AND step_id = %s "
                "AND attempt = %s",
                (run_id, step_id, attempt),
            )
            row = await cursor.fetchone()
        return None if row is None else str(row[0])

    async def log_index(self, run_id: str) -> list[StepLogEntry]:
        async with await self._connect() as connection:
            cursor = await connection.execute(
                f"SELECT step_id, attempt, recorded_at, octet_length(tail) FROM {SCHEMA}.step_logs "
                "WHERE run_id = %s ORDER BY step_id, attempt",
                (run_id,),
            )
            rows = await cursor.fetchall()
        return [
            StepLogEntry(str(step), int(attempt), at, int(size)) for step, attempt, at, size in rows
        ]

    async def read_logs_of(
        self, run_id: str, attempts: Sequence[tuple[str, int, int]]
    ) -> dict[tuple[str, int], TailRead]:
        if not attempts:
            return {}
        async with await self._connect() as connection:
            # The text only while its size, measured as the index measures it, is within what
            # the caller budgeted: a tail rewritten since it was indexed never costs more.
            cursor = await connection.execute(
                "SELECT step_id, attempt, CASE WHEN octet_length(tail) <= wanted.size "
                "THEN tail END, octet_length(tail) "
                f"FROM {SCHEMA}.step_logs JOIN "
                "unnest(%s::text[], %s::integer[], %s::bigint[]) AS wanted(step_id, attempt, size) "
                "USING (step_id, attempt) WHERE run_id = %s",
                (
                    [step for step, _, _ in attempts],
                    [attempt for _, attempt, _ in attempts],
                    [size for _, _, size in attempts],
                    run_id,
                ),
            )
            rows = await cursor.fetchall()
        return {
            (str(step), int(attempt)): TailRead(None if tail is None else str(tail), int(size))
            for step, attempt, tail, size in rows
        }

    @staticmethod
    async def _insert_events(
        connection: AsyncConnection[Any], run_id: str, first_seq: int, events: Sequence[Event]
    ) -> None:
        """One statement for every event: a run's creation or a cancellation emits thousands."""
        if not events:
            return
        await connection.execute(
            f"INSERT INTO {SCHEMA}.run_events (run_id, seq, event, recorded_at) "
            "SELECT %s, %s + appended.ordinal, appended.event::jsonb, %s "
            "FROM unnest(%s::text[]) WITH ORDINALITY AS appended(event, ordinal)",
            (
                run_id,
                first_seq,
                datetime.now(UTC),
                [json.dumps(event_to_dict(event)) for event in events],
            ),
        )


class _PostgresPublishing:
    def __init__(
        self,
        connection: AsyncConnection[Any],
        run_id: str,
        step_id: str,
        plans: dict[str, RunCreated],
    ) -> None:
        self._connection = connection
        self._run_id = run_id
        self._step_id = step_id
        self._plans = plans

    async def lock(self) -> None:
        """Takes the publication lock in a new transaction, waiting for any other holder."""
        # Held idle through a warehouse commit and waited on by the step's other attempts.
        await _allow_waits(self._connection, idle=True)
        await self._connection.execute(
            PUBLISH_LOCK_SQL, (f"{SCHEMA}.publish.{self._run_id}.{self._step_id}",)
        )

    async def run_state(self) -> Run:
        return await _read_run(self._connection, self._run_id, self._plans)

    async def publish_jobs(self) -> list[tuple[int, str, str]]:
        cursor = await self._connection.execute(
            f"SELECT attempt, job_id, location FROM {SCHEMA}.publish_jobs WHERE run_id = %s "
            "AND step_id = %s ORDER BY attempt, ordinal",
            (self._run_id, self._step_id),
        )
        return [
            # A missing location reads as empty, which settlement refuses rather than guess one.
            (int(attempt), str(job_id), "" if location is None else str(location))
            for attempt, job_id, location in await cursor.fetchall()
        ]

    async def register_job(
        self,
        attempt: int,
        ordinal: int,
        job_id: str,
        location: str,
        at: datetime,
        expected: Callable[[Run], bool],
    ) -> bool:
        if not expected(await self.run_state()):
            return False
        await self._connection.execute(
            f"INSERT INTO {SCHEMA}.publish_jobs (run_id, step_id, attempt, ordinal, job_id, "
            "location, submitted_at) VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
            (self._run_id, self._step_id, attempt, ordinal, job_id, location, at),
        )
        # Durable before its job exists. The lock is transaction-scoped, so the commit releases
        # it: a newer attempt that takes it meanwhile finds this job registered and fills its id
        # with a no-op job before committing, so this job cannot run after it.
        await self._connection.commit()
        await self.lock()
        return expected(await self.run_state())


class _PostgresRunLog:
    def __init__(
        self, connection: AsyncConnection[Any], run_id: str, plans: dict[str, RunCreated]
    ) -> None:
        self._connection = connection
        self._run_id = run_id
        self._plans = plans

    async def run_state(self) -> Run:
        return await _read_run(self._connection, self._run_id, self._plans)

    async def launch_of(self, step_id: str, attempt: int) -> str | None:
        cursor = await self._connection.execute(
            f"SELECT workflow_run_id FROM {SCHEMA}.launches "
            "WHERE run_id = %s AND step_id = %s AND attempt = %s",
            (self._run_id, step_id, attempt),
        )
        row = await cursor.fetchone()
        return None if row is None or row[0] is None else str(row[0])

    async def coordinator(self) -> str | None:
        cursor = await self._connection.execute(
            f"SELECT workflow_run_id FROM {SCHEMA}.runs WHERE id = %s", (self._run_id,)
        )
        row = await cursor.fetchone()
        return None if row is None or row[0] is None else str(row[0])

    async def append(
        self,
        expected_seq: int,
        events: Sequence[Event],
        *,
        materialized: Sequence[tuple[str, str, str]] = (),
        attempts: Sequence[AttemptState] = (),
        checked: Sequence[CheckEvaluation] = (),
        state: str | None = None,
        snapshot: Run | None = None,
    ) -> bool:
        return await PostgresLedger._append(
            self._connection,
            self._run_id,
            expected_seq,
            events,
            materialized=materialized,
            attempts=attempts,
            checked=checked,
            state=state,
            snapshot=snapshot,
        )


#: The events that change a run's state whatever step they name.
RUN_EVENT_TYPES = ("cancel_requested", "run_abandoned", "run_finished")


def _touched(events: Sequence[Event], step_id: str) -> bool:
    """Whether any of ``events`` changes the step, or the run as a whole."""
    for event in events:
        if event.kind in RUN_EVENT_TYPES:
            return True
        attempt = getattr(event, "attempt", None)
        if getattr(event, "step", None) == step_id or getattr(attempt, "step", None) == step_id:
            return True
    return False


async def _touched_since(
    connection: AsyncConnection[Any], run_id: str, as_of: int, step_id: str
) -> bool:
    """:func:`_touched` for the run's events after its first ``as_of``, read in one probe."""
    cursor = await connection.execute(
        f"SELECT EXISTS (SELECT 1 FROM {SCHEMA}.run_events WHERE run_id = %s AND seq > %s "
        "AND (event ->> 'type' = ANY(%s) OR event ->> 'step' = %s "
        "OR event -> 'attempt' ->> 'step' = %s))",
        (run_id, as_of, list(RUN_EVENT_TYPES), step_id, step_id),
    )
    row = await cursor.fetchone()
    return bool(row is not None and row[0])


async def _take_seat(
    connection: AsyncConnection[Any],
    key: tuple[str, str, int],
    pool: str,
    limit: int,
    at: datetime,
    ttl_seconds: float,
    *,
    leases: str = "pool_leases",
) -> bool:
    """Renews the attempt's live seat, or takes one if the pool has room; the pool is locked.

    ``leases`` is the table the pool's seats live in: an asset pool's, or a warehouse table's
    publication pool's.
    """
    run_id, step_id, attempt = key
    cursor = await connection.execute(
        f"SELECT count(*) FILTER (WHERE NOT (run_id = %s AND step_id = %s AND attempt = %s)), "
        "count(*) FILTER (WHERE run_id = %s AND step_id = %s AND attempt = %s) "
        f"FROM {SCHEMA}.{leases} WHERE pool = %s AND expires_at > %s",
        (run_id, step_id, attempt, run_id, step_id, attempt, pool, at),
    )
    row = await cursor.fetchone()
    others, held = (0, 0) if row is None else (int(row[0]), int(row[1]))
    if not held and others >= limit:
        return False
    await connection.execute(
        f"INSERT INTO {SCHEMA}.{leases} (pool, run_id, step_id, attempt, expires_at) "
        "VALUES (%s, %s, %s, %s, %s) ON CONFLICT (run_id, step_id, attempt) DO UPDATE SET "
        "pool = EXCLUDED.pool, expires_at = EXCLUDED.expires_at",
        (pool, run_id, step_id, attempt, at + timedelta(seconds=ttl_seconds)),
    )
    return True


async def _allow_waits(connection: AsyncConnection[Any], *, idle: bool = False) -> None:
    """Lifts the role's short limits for this transaction alone, up to the function limit.

    Waiting for an engine lock is a statement, so ``statement_timeout`` must allow the wait as
    ``lock_timeout`` does; ``idle`` also lets the transaction sit idle while it holds a lock
    through a warehouse commit. ``set_config(..., true)`` is ``SET LOCAL``: the next transaction
    on the connection has the role's limits again.
    """
    limit = f"{int(TRANSACTION_LIMIT_SECONDS * 1000)}ms"
    names = ["lock_timeout", "statement_timeout"]
    if idle:
        names.append("idle_in_transaction_session_timeout")
    for name in names:
        await connection.execute("SELECT set_config(%s, %s, true)", (name, limit))


async def _read_events(connection: AsyncConnection[Any], run_id: str) -> list[Event]:
    cursor = await connection.execute(
        f"SELECT event FROM {SCHEMA}.run_events WHERE run_id = %s ORDER BY seq", (run_id,)
    )
    return [event_from_dict(row[0]) for row in await cursor.fetchall()]


async def _read_run(
    connection: AsyncConnection[Any], run_id: str, plans: dict[str, RunCreated]
) -> Run:
    """:meth:`Ledger.run_state` on this connection: the snapshot, then the log's first event and
    the events after the snapshot, each read through the log's primary key.

    The first event carries the run's plan, the largest event of most runs, and the log never
    changes an event it holds: ``plans`` keeps it once read, so later reads of the run in this
    process read only the snapshot and the events after it.
    """
    cursor = await connection.execute(
        f"SELECT snapshot FROM {SCHEMA}.run_snapshots WHERE run_id = %s", (run_id,)
    )
    row = await cursor.fetchone()
    snapshot = None if row is None else row[0]
    since = snapshot_seq(snapshot) or 0
    created = plans.get(run_id) if since else None
    # Two ranges of the primary key; the snapshot was read first, so the tail reaches it.
    cursor = await connection.execute(
        f"(SELECT seq, event FROM {SCHEMA}.run_events WHERE run_id = %s AND seq = 1 AND %s) "
        f"UNION ALL (SELECT seq, event FROM {SCHEMA}.run_events WHERE run_id = %s AND seq > %s) "
        "ORDER BY seq",
        (run_id, since > 0 and created is None, run_id, since),
    )
    rows = [(int(seq), event_from_dict(event)) for seq, event in await cursor.fetchall()]
    if created is not None:
        rows.insert(0, (1, created))
    elif since and rows and rows[0][0] == 1 and isinstance(rows[0][1], RunCreated):
        plans[run_id] = rows[0][1]
        while len(plans) > REMEMBERED_PLANS:
            plans.pop(next(iter(plans)))
    return fold(run_id, snapshot if since else None, rows)


async def _write_snapshot(
    connection: AsyncConnection[Any], run_id: str, seq: int, snapshot: str
) -> None:
    """Writes the run's snapshot in the caller's transaction; one never replaces a later one."""
    await connection.execute(
        f"INSERT INTO {SCHEMA}.run_snapshots AS kept (run_id, seq, snapshot, recorded_at) "
        "VALUES (%s, %s, %s::jsonb, %s) ON CONFLICT (run_id) DO UPDATE SET seq = EXCLUDED.seq, "
        "snapshot = EXCLUDED.snapshot, recorded_at = EXCLUDED.recorded_at "
        "WHERE kept.seq < EXCLUDED.seq",
        (run_id, seq, snapshot, datetime.now(UTC)),
    )


# @legacy pipeline-engine.dagster-materialization-import
async def _fold_dagster_import(connection: AsyncConnection[Any]) -> None:
    """Folds the platform's Dagster snapshot unless folded already; under the caller's migration
    lock.

    The tables exist only once the platform activated a deployment on the engine; without them there
    is nothing to fold. ACCESS SHARE on both tables, taken before the header is read, makes the
    header and the rows one snapshot: the platform replaces them under ACCESS EXCLUSIVE, so its
    write waits for this transaction, or this lock waits for its commit and the reads after it see
    that commit whole. A folded snapshot costs the two existence checks, the lock and the header
    lookup with its receipt, and reads no rows. The receipt is recorded in the same transaction as
    the rows, so a start-up that fails folds nothing.
    """
    if not await _has_table(connection, DAGSTER_IMPORT_HEADER):
        return
    if not await _has_table(connection, FOLDED_IMPORTS_TABLE):
        await connection.execute(FOLDED_IMPORTS_SQL)
    await connection.execute(
        f"LOCK TABLE {SCHEMA}.{DAGSTER_IMPORT_HEADER}, {SCHEMA}.{DAGSTER_IMPORT_TABLE} "
        "IN ACCESS SHARE MODE"
    )
    cursor = await connection.execute(
        f"SELECT header.snapshot_id, header.deployment_id, EXISTS (SELECT 1 FROM "
        f"{SCHEMA}.{FOLDED_IMPORTS_TABLE} AS folded WHERE folded.snapshot_id = header.snapshot_id) "
        f"FROM {SCHEMA}.{DAGSTER_IMPORT_HEADER} AS header"
    )
    snapshot = await cursor.fetchone()
    if snapshot is None or snapshot[2]:
        return
    folded = await connection.execute(FOLD_IMPORT_SQL)
    await connection.execute(
        f"INSERT INTO {SCHEMA}.{FOLDED_IMPORTS_TABLE} "
        "(snapshot_id, deployment_id, rows, folded_at) VALUES (%s, %s, %s, %s)",
        (snapshot[0], snapshot[1], max(folded.rowcount, 0), datetime.now(UTC)),
    )


async def _has_table(connection: AsyncConnection[Any], table: str) -> bool:
    cursor = await connection.execute("SELECT to_regclass(%s) IS NOT NULL", (f"{SCHEMA}.{table}",))
    row = await cursor.fetchone()
    return bool(row is not None and row[0])


async def _has_column(connection: AsyncConnection[Any], table: str, column: str) -> bool:
    cursor = await connection.execute(
        "SELECT 1 FROM information_schema.columns WHERE table_schema = %s "
        "AND table_name = %s AND column_name = %s",
        (SCHEMA, table, column),
    )
    return await cursor.fetchone() is not None


def run_columns(table: str) -> str:
    """A run row's columns; a run recorded before the step count reads it off its plan.

    A run without a recorded start reads it off its log, as its views do: one recorded before
    the column, or one whose steps an earlier release's writers still start. Its first event,
    which carries the plan, is never read for it.
    """
    return (
        f"{table}.id, {table}.job, {table}.selection, {table}.state, {table}.workflow_run_id, "
        f"{table}.created_at, {table}.updated_at, COALESCE({table}.steps, ("
        "SELECT jsonb_array_length(created.event -> 'plan' -> 'steps') "
        f"FROM {SCHEMA}.run_events AS created WHERE created.run_id = {table}.id "
        "AND created.seq = 1)), "
        # @legacy pipeline-engine.runs-before-start-and-schedule
        f"COALESCE({table}.started_at, ("
        "SELECT min((started.event ->> 'at')::timestamptz) "
        f"FROM {SCHEMA}.run_events AS started WHERE started.run_id = {table}.id "
        "AND started.seq > 1 AND started.event ->> 'type' = 'step_started')), "
        f"{table}.schedule, {table}.scheduled_for"
    )


RUN_COLUMNS = run_columns("runs")
MATERIALIZATION_COLUMNS = "asset, partition_key, run_id, step_id, recorded_at"
ATTEMPT_COLUMNS = "asset, partition_key, run_id, step_id, attempt, state, started_at, recorded_at"
CHECK_COLUMNS = (
    "asset, check_name, partition_key, run_id, step_id, attempt, passed, severity, evaluated_at"
)
#: Runs are recorded at millisecond precision, the precision of the positions callers hand
#: back, so ``(created_at, id)`` orders, pages and indexes alike.


def to_milliseconds(value: datetime) -> datetime:
    return value.replace(microsecond=value.microsecond // 1000 * 1000)


def _on_page(record: RunRecord, page: RunPage) -> bool:
    return (
        (page.before is None or (to_milliseconds(record.created_at), record.id) < page.before)
        and (page.job is None or record.job == page.job)
        and (page.kind != "job" or record.job is not None)
        and (page.kind != "assets" or record.job is None)
    )


def fold(
    run_id: str, snapshot: Mapping[str, object] | None, rows: Sequence[tuple[int, Event]]
) -> Run:
    """The run from its snapshot and the log's events after it, or from its whole log.

    ``rows`` are ``(seq, event)`` in order: with a snapshot, the log's first event, which
    carries the plan, and every event after the snapshot's ``seq``; without one, the whole log.
    A gap in them is a corrupt read and raises.
    """
    since = 0 if snapshot is None else snapshot_seq(snapshot) or 0
    tail = [(seq, event) for seq, event in rows if seq > since]
    if [seq for seq, _ in tail] != list(range(since + 1, since + 1 + len(tail))):
        raise RuntimeError(f"The log of run {run_id} was read with a gap after event {since}.")
    events = [event for _, event in tail]
    if snapshot is None or not since:
        return Run.replay(run_id, events)
    created = rows[0][1] if rows and rows[0][0] == 1 else None
    if not isinstance(created, RunCreated):
        raise RuntimeError(f"The log of run {run_id} does not start with its creation.")
    return Run.resume(run_id, created, snapshot, events)


def _snapshot_json(snapshot: Run, seq: int) -> str:
    """The snapshot of a run as the log will stand after an append, as JSON."""
    if snapshot.seq != seq:
        raise ValueError(f"A snapshot after {snapshot.seq} events is not one after {seq}.")
    return json.dumps(snapshot.snapshot(), sort_keys=True, separators=(",", ":"))


def _initial_snapshot(run_id: str, events: Sequence[Event]) -> str | None:
    """The snapshot a new run's first events fold to; None for a run recorded without them."""
    if not events:
        return None
    return _snapshot_json(Run.replay(run_id, events), len(events))


def first_start(events: Sequence[Event]) -> datetime | None:
    """The earliest step start among ``events``; the run's start is its log's earliest."""
    return min((event.at for event in events if isinstance(event, StepStarted)), default=None)


def _earliest(*times: datetime | None) -> datetime | None:
    return min((time for time in times if time is not None), default=None)


def planned_steps(record: RunRecord, events: Sequence[Event]) -> int | None:
    """The run's step count: as recorded, else its plan's, which the first event carries."""
    if record.steps is not None:
        return record.steps
    first = events[0] if events else None
    return len(first.plan.steps) if isinstance(first, RunCreated) else None


def _attempt(row: tuple[object, ...]) -> PartitionAttempt:
    asset, key, run_id, step_id, attempt, state, started_at, recorded_at = row
    assert isinstance(started_at, datetime) and isinstance(recorded_at, datetime)
    assert isinstance(attempt, int)
    return PartitionAttempt(
        str(asset),
        str(key),
        str(run_id),
        str(step_id),
        attempt,
        str(state),
        started_at,
        recorded_at,
    )


#: The run that made the newest materialization of a stored check result's partition, if any.
NEWEST_BUILD_SQL = (
    f"SELECT built.run_id FROM {SCHEMA}.materializations AS built "
    "WHERE built.asset = kept.asset AND built.partition_key = kept.partition_key"
)


def _replaces(run_id: str, evaluated_at: datetime, kept: CheckRecord, newest: str | None) -> bool:
    """Whether a check result from ``run_id`` replaces the stored one of its partition.

    ``newest`` is the run that made the partition's newest materialization. A result from that
    run replaces whatever is stored: it speaks for the table as it is. A stored result from
    that run is kept against a result from any other run, such as a slow check of a build that
    was replaced since. Otherwise the later evaluation wins.
    """
    if newest is not None and run_id == newest:
        return True
    if newest is not None and kept.run_id == newest:
        return False
    return kept.evaluated_at <= evaluated_at


def _check_record(row: tuple[object, ...]) -> CheckRecord:
    """A row of ``check_results``: its :data:`CHECK_COLUMNS`, then, read whole, its result's
    description, metadata and cut flag."""
    asset, check, key, run_id, step_id, attempt, passed, severity, evaluated_at = row[:9]
    assert isinstance(evaluated_at, datetime) and isinstance(attempt, int)
    assert isinstance(passed, bool)
    level = severity if isinstance(severity, str) else None
    result = None
    if len(row) > 9:
        description, metadata, truncated = row[9:12]
        result = CheckResult(
            passed,
            level,
            description if isinstance(description, str) else None,
            metadata if isinstance(metadata, dict) else {},
            truncated is True,
        )
    return CheckRecord(
        str(asset),
        str(check),
        str(key),
        str(run_id),
        str(step_id),
        attempt,
        passed,
        level,
        evaluated_at,
        result,
    )


def _materialization(row: tuple[object, ...]) -> MaterializationRecord:
    asset, key, run_id, step_id, recorded_at = row
    assert isinstance(recorded_at, datetime)
    return MaterializationRecord(str(asset), str(key), str(run_id), str(step_id), recorded_at)


def _record(row: tuple[object, ...]) -> RunRecord:
    (
        run_id,
        job,
        selection,
        state,
        workflow_run_id,
        created_at,
        updated_at,
        steps,
        started_at,
        schedule,
        scheduled_for,
    ) = row
    assert isinstance(run_id, str) and isinstance(state, str) and isinstance(created_at, datetime)
    assert isinstance(selection, dict)
    return RunRecord(
        run_id,
        selection_from_dict(selection),
        created_at,
        job if isinstance(job, str) else None,
        state,
        workflow_run_id if isinstance(workflow_run_id, str) else None,
        updated_at if isinstance(updated_at, datetime) else None,
        steps if isinstance(steps, int) else None,
        started_at if isinstance(started_at, datetime) else None,
        RunSchedule(schedule, scheduled_for)
        if isinstance(schedule, str) and isinstance(scheduled_for, datetime)
        else None,
    )
