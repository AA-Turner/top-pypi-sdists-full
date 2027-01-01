"""BigQuery as the engine's steps meet it, on the worker's injected clock.

One stand-in for the end-to-end tests of steps that span legs: it combines the warehouse
journal tests' timed jobs with the ingestion legs tests' tables of rows. Every job runs for a
duration from its submission on :class:`Clock`, which moves only while a job is waited on or a
test (an author's function "fetching a page") moves it; a leg's budget is a deadline on the same
clock, so a test decides exactly where a leg ends.

Tables keep their schema and either rows (what ingestions load, copy and merge) or the SQL that
made them (what models create), so "the same target" compares as content.

In-memory tables go where Ibis puts them, the identity's session dataset (:attr:`BigQuery.session`),
which every connection shares and which outlives them all: a second ``WRITE_EMPTY`` upload of a
name it holds is refused with a 409, and a query that reads a name it does not hold fails.
"""

from __future__ import annotations

import concurrent.futures
import gzip
import json
import re
import threading
import weakref
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import ibis
import ibis.expr.types as ir
import pyarrow as pa
from google.api_core.exceptions import (
    BadRequest,
    Conflict,
    Forbidden,
    GoogleAPICallError,
    InternalServerError,
    NotFound,
    RetryError,
    ServiceUnavailable,
    TooManyRequests,
)
from google.cloud import bigquery
from ibis.expr import operations as ops

from segmentstream import WarehouseResource
from segmentstream.warehouse import _resource
from segmentstream.warehouse._bigquery_ingestion import _bigquery_schema

CATALOG = "ss-test-workspace"
LOCATION = "EU"
#: The identity's anonymous dataset, where Ibis uploads in-memory tables.
SESSION = "_anonymous"


class Clock:
    """The worker's own monotonic clock: it moves only while a job is waited on, or when a test
    moves it."""

    def __init__(self) -> None:
        self.now = 1_000.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        """The worker pausing its own work, or the client between two tries of a request."""
        self.now += max(seconds, 0.0)


#: The client's default retry of a request: its deadline.
CLIENT_RETRY_DEADLINE = 600.0


def retry_deadline(retry: object) -> float | None:
    """How long the client's retry of a request waits out an outage: its own deadline (ten
    minutes for the default one), or None for a request sent without one."""
    if retry is None or retry is False:
        return None
    timeout = getattr(retry, "timeout", None)
    return CLIENT_RETRY_DEADLINE if timeout is None else float(timeout)


#: The reason BigQuery gives in a failed job's ``errorResult`` for each kind of error, where
#: the error names none itself.
_REASONS = {
    NotFound: "notFound",
    Conflict: "duplicate",
    Forbidden: "accessDenied",
    TooManyRequests: "rateLimitExceeded",
    InternalServerError: "backendError",
    ServiceUnavailable: "backendError",
}


def error_result(error: BaseException | None) -> dict[str, Any] | None:
    """A failed job's ``errorResult`` as BigQuery gives it: its reason, never empty, and its
    message; None for a job that did not fail."""
    if error is None:
        return None
    errors = [entry for entry in getattr(error, "errors", None) or () if isinstance(entry, dict)]
    reason = errors[0].get("reason") if errors else None
    if not reason:
        reason = next((name for kind, name in _REASONS.items() if isinstance(error, kind)), None)
    if not reason:
        reason = "stopped" if "cancelled" in str(error) else "invalidQuery"
    return {"reason": reason, "message": getattr(error, "message", None) or str(error)}


class Rows:
    """A job's result: rows as mappings, and as Arrow for an Ibis execution."""

    def __init__(self, records: list[dict[str, Any]], arrow: pa.Table | None = None) -> None:
        self.records = records
        self.arrow = arrow if arrow is not None else pa.Table.from_pylist(records)

    def __iter__(self):
        return iter(self.records)

    def to_arrow(self, progress_bar_type: object = None, bqstorage_client: object = None) -> Any:
        return self.arrow


class Job:
    """A job that runs for its duration from its submission, then takes effect or fails."""

    def __init__(
        self,
        bq: BigQuery,
        job_id: str,
        location: str | None,
        kind: str,
        text: str,
        effect: Callable[[], Rows],
    ) -> None:
        self.bq, self.job_id, self.location, self.kind, self.text = bq, job_id, location, kind, text
        self.ends_at = bq.clock() + bq.duration(job_id, kind, text)
        self.state = "RUNNING"
        self.error: BaseException | None = None
        self.rows = Rows([])
        self._effect = effect

    @property
    def error_result(self) -> dict[str, Any] | None:
        return error_result(self.error)

    def settle(self) -> None:
        with self.bq.lock:
            if self.state == "DONE" or self.bq.clock() < self.ends_at:
                return
            self.state = "DONE"
            self.error = self.bq.failures.pop(self.job_id, None)
            if self.error is None:
                try:
                    self.rows = self._effect()
                except GoogleAPICallError as error:
                    # What the job found when it ran (a missing table, say) fails the job.
                    self.error = error

    def done(self) -> bool:
        self.settle()
        return self.state == "DONE"

    def result(self, timeout: float | None = None, retry: object = bigquery.DEFAULT_RETRY) -> Rows:
        self.bq.requests.append(("wait", self.job_id))
        # The client polls under the retry it is given, whose deadline is not ``timeout``.
        self.bq.unreachable(retry=retry)
        self.settle()
        polls = self.bq.poll_failures.get(self.job_id)
        if self.state != "DONE" and polls:
            # The request that polls the job fails; the job runs on.
            raise polls.pop(0)
        if self.state != "DONE":
            remaining = self.ends_at - self.bq.clock()
            if timeout is not None and timeout < remaining:
                self.bq.clock.now += max(timeout, 0.0)
                raise concurrent.futures.TimeoutError()
            self.bq.clock.now = max(self.bq.clock.now, self.ends_at)
            self.settle()
        if self.error is not None:
            raise self.error
        return self.rows


@dataclass
class Stored:
    """A table: its schema, and its rows or the SQL that made it."""

    schema: ibis.Schema
    rows: list[dict[str, Any]] | None = None
    sql: list[str] = field(default_factory=list)
    partition: str | None = None
    expires: datetime | None = None
    #: The schema as BigQuery reports it, once a client created or changed the table.
    fields: list[Any] | None = None


class BigQuery:
    """The client: jobs by id and location, datasets, tables and every request made.

    ``durations`` sets a job's duration by its id; ``slow`` by a marker its SQL (or, for loads
    and copies, its kind) contains; others take a second, loads and copies none. ``failures``
    makes a job fail when it ends. ``poll_failures`` makes the next requests that poll a running
    job fail, one error each, while the job runs on; ``lookup_failures`` does the same for the
    next lookups of a job by its id. ``answer`` gives the rows of a query that only reads. A
    lookup reads the job as it is now, and a cancelled job stops ``cancel_delay`` seconds after
    the request, as BigQuery's stops a moment later, not at once; a copy job is not stopped by
    a cancel, as BigQuery's table copies continue even when their job is cancelled.

    Until ``unreachable_until`` on the clock, BigQuery answers every request about a job (a
    cancel, a lookup, a poll) with a 503, as in an outage. The client, as the real one does,
    retries a request sent with a retry until it is answered or the retry's deadline passes
    (ten minutes for its default one), whatever the request's ``timeout``; polling a job's
    result uses the retry it is given. Only a request sent with ``retry=None`` fails at once.
    ``rpcs`` keeps the retry and transport timeout each cancel and lookup was sent with.
    """

    project = CATALOG

    def __init__(self, answer: Callable[[str], pa.Table] | None = None) -> None:
        self.clock = Clock()
        self.lock = threading.RLock()
        self.jobs: dict[tuple[str | None, str], Job] = {}
        self.submitted: list[str] = []
        self.requests: list[tuple[str, str]] = []
        self.tables: dict[str, Stored] = {}
        self.datasets: dict[str, str] = {}
        self.ledgers: dict[str, list[dict[str, Any]]] = {}
        self.durations: dict[str, float] = {}
        self.slow: list[tuple[str, float]] = []
        self.failures: dict[str, BaseException] = {}
        self.poll_failures: dict[str, list[BaseException]] = {}
        self.lookup_failures: dict[str, list[BaseException]] = {}
        self.cancellable = True
        self.cancel_delay = 1.0
        self.unreachable_until: float | None = None
        self.rpcs: list[tuple[str, str, object, float | None]] = []
        self.compiled: dict[str, ibis.Schema] = {}
        self.answer = answer or (lambda sql: pa.table({"x": pa.array([1], pa.int64())}))
        self.default_query_job_config: object = None
        #: The identity's session dataset: the in-memory tables uploaded, by name, kept until
        #: they expire (``expiries``, a day after their upload unless pushed) or a test drops
        #: them. A table that exists empty takes a ``WRITE_EMPTY`` upload.
        self.session: dict[str, list[dict[str, Any]]] = {}
        self.expiries: dict[str, datetime] = {}
        #: Wall time on the clock: what an expiry is compared with.
        self.epoch = datetime.now(UTC)

    # ---- what tests set up and read ----------------------------------------------------------

    def declare(self, name: str, schema: dict[str, str], rows: list[dict] | None = None) -> None:
        """A table that exists before the step: an input, say."""
        self.tables[f"{CATALOG}.{name}"] = Stored(ibis.schema(schema), rows=rows)
        self.datasets.setdefault(name.split(".")[0], LOCATION)

    def duration(self, job_id: str, kind: str, text: str) -> float:
        if job_id in self.durations:
            return self.durations[job_id]
        for marker, seconds in self.slow:
            if marker in text or marker == kind:
                return seconds
        return 1.0 if kind == "query" else 0.0

    def content(self, name: str) -> list[str]:
        """A table's rows, each as sorted JSON, in order."""
        stored = self.tables[name]
        assert stored.rows is not None, f"{name} holds no rows"
        return sorted(json.dumps(row, sort_keys=True, default=str) for row in stored.rows)

    def staging_tables(self) -> list[str]:
        return [name for name in self.tables if "._segmentstream_" in name]

    def submissions(self, marker: str) -> list[str]:
        return [job.job_id for job in self.jobs.values() if marker in job.text]

    # ---- jobs ---------------------------------------------------------------------------------

    def _submit(
        self, job_id: str | None, location: str | None, kind: str, text: str, effect
    ) -> Job:
        with self.lock:
            if job_id is None:
                job_id = f"job_{len(self.jobs)}"
            self.requests.append(("submit", job_id))
            if (location, job_id) in self.jobs:
                raise Conflict(f"Already Exists: Job {job_id}")
            self.submitted.append(job_id)
            job = Job(self, job_id, location or LOCATION, kind, text, effect)
            self.jobs[(location, job_id)] = job
            return job

    def query(
        self,
        sql: str,
        *,
        location: str | None = None,
        job_id: str | None = None,
        job_config: Any = None,
        job_id_prefix: str | None = None,
        job_retry: object = None,
        project: str | None = None,
        **_: object,
    ) -> Job:
        parameters = {
            parameter.name: parameter.value
            for parameter in getattr(job_config, "query_parameters", None) or ()
        }
        return self._submit(job_id, location, "query", sql, lambda: self._run(sql, parameters))

    def load_table_from_file(self, stream: Any, destination: str, **options: Any) -> Job:
        rows = uploaded_rows(stream, options.get("size"))
        configuration = options.get("job_config")

        def load() -> Rows:
            stored = self.tables.get(destination)
            if stored is None:
                if getattr(configuration, "create_disposition", None) == "CREATE_NEVER":
                    raise NotFound(f"Not found: Table {destination}")
                # BigQuery's default, CREATE_IF_NEEDED: a load whose destination is missing when
                # it runs creates it from the job's schema, with no expiry.
                fields = list(getattr(configuration, "schema", None) or [])
                stored = Stored(_ibis_schema(fields), rows=[], fields=fields)
                self.tables[destination] = stored
            stored.rows.extend(rows)  # type: ignore[union-attr]
            return Rows([])

        return self._submit(
            options["job_id"], options.get("location"), "load", f"LOAD {destination}", load
        )

    def copy_table(self, source: str, destination: str, **options: Any) -> Job:
        assert options["job_config"].write_disposition == "WRITE_TRUNCATE"

        # A copy reads its source as it was when the job started; dropping the source later
        # does not stop it.
        copied = [dict(row) for row in self.tables[source].rows or []]

        def copy() -> Rows:
            self.tables[destination].rows = copied
            return Rows([])

        return self._submit(
            options.get("job_id"), options.get("location"), "copy", f"COPY {source}", copy
        )

    def unreachable(self, *, retry: object) -> None:
        """Answers a request with a 503 while BigQuery cannot be reached; the client's retry, when
        the request has one, first waits it out, up to the retry's deadline, on the clock."""
        until = self.unreachable_until
        if until is None or self.clock() >= until:
            return
        waits = retry_deadline(retry)
        if waits is not None:
            self.clock.now = min(until, self.clock() + waits)
            if self.clock() >= until:
                return
            raise RetryError(f"Timeout of {waits}s exceeded", ServiceUnavailable("unreachable"))
        raise ServiceUnavailable("BigQuery cannot be reached")

    def get_job(
        self,
        job_id: str,
        location: str | None = None,
        retry: object = bigquery.DEFAULT_RETRY,
        timeout: float | None = None,
    ) -> Job:
        self.requests.append(("get_job", job_id))
        self.rpcs.append(("get_job", job_id, retry, timeout))
        self.unreachable(retry=retry)
        if self.lookup_failures.get(job_id):
            raise self.lookup_failures[job_id].pop(0)
        job = self.jobs.get((location, job_id))
        if job is None:
            raise NotFound(f"Not found: Job {job_id}")
        job.settle()
        return job

    def cancel_job(
        self,
        job_id: str,
        location: str | None = None,
        retry: object = bigquery.DEFAULT_RETRY,
        timeout: float | None = None,
    ) -> Job:
        self.requests.append(("cancel", job_id))
        self.rpcs.append(("cancel", job_id, retry, timeout))
        self.unreachable(retry=retry)
        job = self.jobs[(location, job_id)]
        stops = self.clock() + self.cancel_delay
        # BigQuery cancels a job best effort, and a table copy continues even when its job is
        # cancelled: it runs to its end and takes effect.
        if self.cancellable and job.kind != "copy" and not job.done() and job.ends_at > stops:
            self.failures[job_id] = BadRequest("Job execution was cancelled: User requested")
            job.ends_at = stops
        return job

    # ---- datasets and tables ------------------------------------------------------------------

    def get_dataset(self, name: str) -> SimpleNamespace:
        dataset = name.split(".")[-1]
        if dataset not in self.datasets:
            raise NotFound(f"Not found: Dataset {name}")
        return SimpleNamespace(location=self.datasets[dataset])

    def get_table(self, name: Any, **_: object) -> bigquery.Table:
        name = str(name)
        self.requests.append(("get_table", name))
        stored = self.tables.get(name)
        if stored is None:
            raise NotFound(f"Not found: Table {name}")
        table = bigquery.Table(name, schema=stored.fields or _bigquery_schema(stored.schema))
        if stored.partition is not None:
            table.time_partitioning = bigquery.TimePartitioning(
                type_=bigquery.TimePartitioningType.DAY, field=stored.partition
            )
        table._properties["numRows"] = str(len(stored.rows or []))
        if stored.expires is not None:
            table.expires = stored.expires
        return table

    def create_table(self, table: bigquery.Table) -> bigquery.Table:
        name = _qualified(table)
        self.requests.append(("create_table", name))
        if name in self.tables:
            raise Conflict(f"Already Exists: Table {name}")
        partitioning = table.time_partitioning
        self.tables[name] = Stored(
            _ibis_schema(table.schema),
            rows=[],
            partition=None if partitioning is None else partitioning.field,
            expires=table.expires,
            fields=list(table.schema),
        )
        return table

    def update_table(self, table: bigquery.Table, fields: list[str], **_: object) -> bigquery.Table:
        name = _qualified(table)
        self.requests.append(("update_table", f"{name} {','.join(fields)}"))
        if table.reference.dataset_id == SESSION:
            self._expire()
            if table.table_id not in self.session:
                raise NotFound(f"Not found: Table {name}")
            self.expiries[table.table_id] = table.expires
            return table
        stored = self.tables.get(name)
        if stored is None:
            raise NotFound(f"Not found: Table {name}")
        if "expires" in fields:
            stored.expires = table.expires
        if "schema" in fields:
            stored.fields = list(table.schema)
            stored.schema = _ibis_schema(table.schema)
        return table

    def delete_table(self, name: Any, *, not_found_ok: bool = False, **_: object) -> None:
        self.requests.append(("delete_table", str(name)))
        self.tables.pop(str(name), None)

    def upload_memtable(self, name: str, rows: list[dict[str, Any]]) -> None:
        """Ibis's ``WRITE_EMPTY`` load of an in-memory table into the session dataset."""
        self.requests.append(("upload", name))
        self._expire()
        if self.session.get(name):
            raise Conflict(f"Already Exists: Table {CATALOG}:_anonymous.{name}")
        self.session[name] = rows
        self.expiries[name] = self.wall() + timedelta(days=1)

    def wall(self) -> datetime:
        return self.epoch + timedelta(seconds=self.clock())

    def _expire(self) -> None:
        for name, expires in list(self.expiries.items()):
            if expires <= self.wall():
                self.session.pop(name, None)
                del self.expiries[name]

    # ---- what a finished query did ------------------------------------------------------------

    def _run(self, sql: str, parameters: dict[str, Any]) -> Rows:
        self._expire()
        for name in re.findall(r"`(_?ibis_[A-Za-z_0-9]*_memtable_[a-z0-9]+)`", sql):
            if name not in self.session:
                raise NotFound(f"Not found: Table {CATALOG}:_anonymous.{name}")
        if created := re.match(r"CREATE TABLE `([^`]+)` OPTIONS \(.*?\) AS (.*)", sql, re.S):
            self.tables[created[1]] = Stored(self.compiled[created[2]], sql=[sql])
            return Rows([])
        if dropped := re.match(r"DROP TABLE IF EXISTS `([^`]+)`", sql):
            self.tables.pop(dropped[1], None)
            return Rows([])
        if replaced := re.match(
            r"CREATE OR REPLACE TABLE `([^`]+)`(?: PARTITION BY `([^`]+)`)? AS (.*)", sql, re.S
        ):
            schema = self.compiled.get(replaced[3]) or ibis.schema({})
            self.tables[replaced[1]] = Stored(schema, sql=[sql], partition=replaced[2])
            return Rows([])
        if created := re.match(
            r"CREATE TABLE `([^`]+)` PARTITION BY `([^`]+)` AS SELECT .* FROM `([^`]+)`", sql, re.S
        ):
            source = self.tables[created[3]]
            self.tables[created[1]] = Stored(
                source.schema, sql=[*source.sql, sql], partition=created[2]
            )
            return Rows([])
        if sql.startswith("MERGE"):
            return self._merge(sql, parameters)
        if "BEGIN TRANSACTION" in sql:
            return self._snapshot(sql, parameters)
        if sql.startswith("SELECT 1 FROM"):
            return Rows([{"x": 1}] if self._violates(sql, parameters) else [])
        return Rows([], self.answer(sql))

    def _merge(self, sql: str, parameters: dict[str, Any]) -> Rows:
        target = self.tables[re.search(r"MERGE `([^`]+)`", sql)[1]]
        source = self.tables[re.search(r"USING `([^`]+)`", sql)[1]]
        if source.rows is None or target.rows is None:
            target.sql.append(sql)
            return Rows([])
        dated = _dates(sql, alias="target.") if "DATE '" in sql else None
        scopes = _scopes(sql, parameters, alias="target.") if parameters else None

        def replaced(row: dict[str, Any]) -> bool:
            in_scope = scopes is None or any(_within(row, scope) for scope in scopes)
            return in_scope and (dated is None or str(row[dated[0]]) in dated[1])

        inserted = source.rows
        if scopes is None and dated is not None:
            inserted = [row for row in source.rows if str(row[dated[0]]) in dated[1]]
        target.rows = [row for row in target.rows if not replaced(row)] + [
            dict(row) for row in inserted
        ]
        return Rows([])

    def _snapshot(self, sql: str, parameters: dict[str, Any]) -> Rows:
        target = re.search(r"INSERT INTO `([^`]+)` \(", sql)[1]
        staging = re.search(r"FROM `([^`]+_segmentstream_ingestion_[^`]+)`", sql)[1]
        ledger = self.ledgers.setdefault(target, [])
        if not any(entry["snapshot_id"] == parameters["snapshot_id"] for entry in ledger):
            self.tables[target].rows.extend(  # type: ignore[union-attr]
                dict(row) for row in self.tables[staging].rows or []
            )
            ledger.append(dict(parameters))
        entry = next(e for e in ledger if e["snapshot_id"] == parameters["snapshot_id"])
        return Rows(
            [
                {
                    "row_count": entry["row_count"],
                    "byte_count": entry["byte_count"],
                    "file_count": entry["file_count"],
                    "schema_fingerprint": entry["fingerprint"],
                }
            ]
        )

    def _violates(self, sql: str, parameters: dict[str, Any]) -> bool:
        rows = self.tables[re.search(r"FROM `([^`]+)`", sql)[1]].rows or []
        if "HAVING COUNT(*) > 1" in sql:
            keys = re.findall(r"`([^`]+)`", sql.split("GROUP BY", 1)[1].split("HAVING")[0])
            seen = [tuple(row[key] for key in keys) for row in rows]
            return len(seen) != len(set(seen))
        if "IS NOT TRUE" in sql:
            scopes = _scopes(sql, parameters, alias="")
            return any(not any(_within(row, scope) for scope in scopes) for row in rows)
        if "OR NOT (" in sql:
            column, days = _dates(sql, alias="")
            return any(str(row[column]) not in days for row in rows)
        keys = re.findall(r"`([^`]+)` IS NULL", sql)
        return any(any(row[key] is None for key in keys) for row in rows)


class Backend:
    """Ibis's BigQuery backend as the warehouse resource uses it: compiling records the schema of
    every table query, so a finished ``CREATE TABLE ... AS`` knows its table's schema."""

    name = "bigquery"

    def __init__(self, client: BigQuery) -> None:
        self.client = client
        #: The in-memory tables this connection uploaded, as Ibis keeps them.
        self._memtables: weakref.WeakSet[Any] = weakref.WeakSet()
        #: The session dataset Ibis uploads them into.
        self._session_dataset = bigquery.DatasetReference(CATALOG, SESSION)

    def _register_in_memory_table(self, op: Any) -> None:
        self.client.upload_memtable(op.name, op.data.to_pyarrow(op.schema).to_pylist())

    def _run_pre_execute_hooks(self, expression: ir.Expr) -> None:
        """What Ibis does before it executes: uploads each in-memory table once per connection."""
        for node in expression.op().find(ops.InMemoryTable):
            if node not in self._memtables:
                self._register_in_memory_table(node)
                self._memtables.add(node)

    def compile(self, expression: ir.Expr, limit: int | None = None) -> str:
        sql = str(ibis.to_sql(expression if limit is None else expression.limit(limit), "bigquery"))
        if isinstance(expression, ir.Table):
            self.client.compiled[sql] = expression.schema()
        return sql

    def table(self, name: str, *, database: Any) -> ir.Table:
        catalog, namespace = database if isinstance(database, tuple) else (CATALOG, database)
        qualified = f"{catalog}.{namespace}.{name}"
        self.client.requests.append(("get_table", qualified))
        stored = self.client.tables.get(qualified)
        if stored is None:
            raise NotFound(f"Not found: Table {qualified}")
        return reference(self, name, stored.schema, namespace)

    def create_database(self, name: str, **_: object) -> None:
        self.client.datasets.setdefault(name, LOCATION)

    def drop_table(self, name: str, *, database: str, force: bool = False) -> None:
        self.client.requests.append(("drop_table", f"{CATALOG}.{database}.{name}"))
        self.client.tables.pop(f"{CATALOG}.{database}.{name}", None)


def uploaded_rows(stream: Any, size: int | None) -> list[dict[str, Any]]:
    """The rows BigQuery reads from a load's upload of newline-delimited JSON.

    The client sends ``size`` bytes from ``stream`` and refuses a stream that holds fewer, as
    google-cloud-bigquery's does. BigQuery tells a gzip-compressed body from a plain one by its
    content (a load has no setting for it) and fails the load when it cannot read it.
    """
    body = stream.read() if size is None else stream.read(size)
    if size is not None and len(body) < size:
        raise ValueError(f"Size {size} was specified but the file-like object only had {len(body)}")
    if body[:2] == b"\x1f\x8b":
        try:
            body = gzip.decompress(body)
        except (OSError, EOFError) as error:
            raise BadRequest(f"Error while reading data, error message: {error}") from error
    try:
        return [json.loads(line) for line in body.splitlines() if line]
    except ValueError as error:
        raise BadRequest(f"Error while reading data, error message: {error}") from error


def reference(backend: Any, name: str, schema: ibis.Schema, namespace: str) -> ir.Table:
    table: ir.Table = ops.DatabaseTable(
        name,
        schema=schema,
        source=backend,
        namespace=ops.Namespace(catalog=CATALOG, database=namespace),
    ).to_expr()
    return table


def warehouse(monkeypatch: Any, bq: BigQuery, **options: Any) -> WarehouseResource:
    """The SDK's warehouse resource connected to the stand-in."""
    backend = Backend(bq)
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda configuration: backend)
    return WarehouseResource(
        engine="bigquery",
        catalog=CATALOG,
        default_namespace="gold",
        **({"location": LOCATION} | options),
    )


def _qualified(table: Any) -> str:
    reference = table.reference
    return f"{reference.project}.{reference.dataset_id}.{reference.table_id}"


_TYPES = {
    "STRING": "string",
    "INT64": "int64",
    "INTEGER": "int64",
    "FLOAT64": "float64",
    "FLOAT": "float64",
    "DATE": "date",
    "TIMESTAMP": "timestamp('UTC')",
    "BOOL": "boolean",
    "BOOLEAN": "boolean",
    "JSON": "json",
}


def _ibis_schema(fields: list[Any]) -> ibis.Schema:
    return ibis.schema(
        {
            field.name: ("!" if field.mode == "REQUIRED" else "")
            + _TYPES.get(field.field_type, "string")
            for field in fields
        }
    )


def _scopes(sql: str, parameters: dict[str, Any], *, alias: str) -> list[dict[str, Any]]:
    scopes: dict[str, dict[str, Any]] = {}
    for column, name in re.findall(rf"{re.escape(alias)}`([^`]+)` = @(scope_\d+_\d+)", sql):
        scopes.setdefault(name.rsplit("_", 1)[0], {})[column] = parameters[name]
    return list(scopes.values())


def _dates(sql: str, *, alias: str) -> tuple[str, set[str]]:
    match = re.search(rf"{re.escape(alias)}`([^`]+)` IN \(([^)]*)\)", sql)
    return match[1], set(re.findall(r"DATE '([^']+)'", match[2]))


def _within(row: dict[str, Any], scope: dict[str, Any]) -> bool:
    return all(row[column] == value for column, value in scope.items())


__all__ = [
    "CATALOG",
    "CLIENT_RETRY_DEADLINE",
    "BigQuery",
    "Backend",
    "Clock",
    "date",
    "reference",
    "retry_deadline",
    "uploaded_rows",
    "warehouse",
]
