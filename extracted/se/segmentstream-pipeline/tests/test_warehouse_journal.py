"""A step's warehouse calls journaled across legs, against a BigQuery stand-in on a clock.

The stand-in's jobs run on the worker's injected clock: a job takes its duration from its
submission, and the clock moves only while something waits on a job. A leg's budget is a
deadline on that clock, so a test cuts a step into legs at exactly the call it chooses.
"""

import concurrent.futures
import contextvars
import json
import os
import re
import subprocess
import sys
import textwrap
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import dagster as dg
import ibis
import ibis.expr.types as ir
import numpy as np
import pandas as pd
import pyarrow as pa
import pytest
from engine_bigquery import error_result, retry_deadline
from google.api_core.exceptions import (
    BadRequest,
    Conflict,
    Forbidden,
    NotFound,
    RetryError,
    ServiceUnavailable,
)
from google.cloud.bigquery import DEFAULT_RETRY
from ibis.expr import operations as ops
from test_warehouse_publication import ADDRESS, Jobs, fenced

from segmentstream import WarehouseMaterializationError, WarehouseResource
from segmentstream.warehouse import _resource
from segmentstream.warehouse._errors import is_transient, materialization_error
from segmentstream.warehouse._journal import (
    COMMIT,
    QUERY,
    Journal,
    JournalMismatch,
    JournalRefused,
    JournalResultUnavailable,
    failure_record,
    replayed_failure,
)
from segmentstream.warehouse._leg import LegBudget, LegEnded
from segmentstream.warehouse._resource import CANCEL_WAIT_SECONDS

CATALOG = "ss-dev-workspace"
KEY = "run-1\0gold/revenue\0attempt-1"
#: What a leg keeps back past its budget, to the function's limit, as the engine's does.
LEG_TAIL = 200.0


class Clock:
    """The worker's own monotonic clock: it moves only while a job is waited on, or while the
    worker or the client pauses on it."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(seconds, 0.0)


#: The client's default retry of a request: its deadline, and the passing errors it retries.
CLIENT_RETRY_DEADLINE = 600.0


class Rows:
    def __init__(self, arrow: pa.Table | None) -> None:
        self.arrow = arrow

    def to_arrow(self, progress_bar_type: object = None, bqstorage_client: object = None) -> Any:
        return self.arrow


class TimedJob:
    """A query job that runs for its duration from its submission, then takes effect or fails."""

    def __init__(self, client: "LegClient", job_id: str, sql: str, location: str | None) -> None:
        self.client, self.job_id, self.query, self.location = client, job_id, sql, location
        self.ends_at = client.clock() + client.durations.get(job_id, 1.0)
        self.state = "RUNNING"
        self.error: BaseException | None = None
        self.rows: pa.Table | None = None

    @property
    def error_result(self) -> dict[str, Any] | None:
        """What BigQuery says of a done job that failed: its reason and message."""
        return error_result(self.error) if self.state == "DONE" else None

    def settle(self) -> None:
        if self.state == "DONE" or self.client.clock() < self.ends_at:
            return
        self.state = "DONE"
        self.error = self.client.failures.pop(self.job_id, None)
        if self.error is None:
            self.rows = self.client.run(self.query)

    def result(self, timeout: float | None = None, retry: object = DEFAULT_RETRY) -> Rows:
        self.client.requests.append(("wait", self.job_id))
        # The client polls under the retry it is given, whose deadline is not ``timeout``.
        self.client.unreachable(retry=retry)
        self.settle()
        polls = self.client.poll_failures.get(self.job_id)
        if self.state != "DONE" and polls:
            # The request that polls the job fails; the job runs on.
            raise polls.pop(0)
        if self.state != "DONE":
            remaining = self.ends_at - self.client.clock()
            if timeout is not None and timeout < remaining:
                self.client.clock.now += max(timeout, 0.0)
                raise concurrent.futures.TimeoutError()
            self.client.clock.now = self.ends_at
            self.settle()
        if self.error is not None:
            raise self.error
        if self.job_id in self.client.expired:
            raise NotFound(f"Not found: Table {CATALOG}:_anonymous.result of {self.job_id}")
        return Rows(self.rows)


def partitioned() -> SimpleNamespace:
    return SimpleNamespace(
        time_partitioning=SimpleNamespace(field="day", type_="DAY"),
        schema=[SimpleNamespace(name="day", field_type="DATE")],
    )


class LegClient:
    """BigQuery's jobs, tables and the target, as the journal meets them.

    Every job is named; one id is taken once per location. A finished ``CREATE TABLE ... AS``
    creates its table with the schema the backend compiled its query from, a ``DROP`` drops it,
    and a commit sets the target. ``failures`` makes a job fail when it ends, ``durations``
    sets how long one runs, ``expired`` makes a finished query's result unreadable, and
    ``raced`` has another writer create a missing target just before this one's creation runs.
    ``poll_failures`` and ``lookup_failures`` make the next requests that poll a running job,
    or look one up by its id, fail, one error each, while the job runs on; ``refusals`` answers
    a submission with an error and creates no job. A lookup reads the job as it is now. A
    cancelled job stops ``cancel_delay`` seconds after the request, as BigQuery's stops a moment
    later, not at once. Every request is kept in ``requests``, and the retry and transport
    timeout each request about a job was sent with in ``rpcs``.

    Until ``unreachable_until`` on the clock, BigQuery answers every request about a job (a
    cancel, a lookup, a poll) with a 503, as in an outage. The client, as the real one does,
    retries a request sent with a retry until it is answered or the retry's deadline passes
    (ten minutes for its default one), whatever the request's ``timeout``; polling a job's
    result uses the retry it is given. Only a request sent with ``retry=None`` fails at once.
    ``dropped`` keeps the tables a step's cleanup deleted.
    """

    project = CATALOG

    def __init__(self, answer: Callable[[str], pa.Table] | None = None) -> None:
        self.clock = Clock()
        self.default_query_job_config: object = None
        self.jobs: dict[tuple[str | None, str], TimedJob] = {}
        self.submitted: list[str] = []
        self.requests: list[tuple[str, str]] = []
        self.tables: dict[str, Any] = {}
        self.schemas: dict[str, Any] = {}
        self.target: str | None = None
        self.metadata: SimpleNamespace | None = partitioned()
        self.raced = False
        self.durations: dict[str, float] = {}
        self.failures: dict[str, BaseException] = {}
        self.expired: set[str] = set()
        self.poll_failures: dict[str, list[BaseException]] = {}
        self.lookup_failures: dict[str, list[BaseException]] = {}
        self.refusals: dict[str, BaseException] = {}
        self.cancellable = True
        self.cancel_delay = 1.0
        self.unreachable_until: float | None = None
        self.rpcs: list[tuple[str, str, object, float | None]] = []
        self.answer = answer or (lambda sql: pa.table({"x": [1]}))
        #: The tables a step's cleanup dropped, by name.
        self.dropped: list[str] = []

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

    def query(
        self, sql: str, *, location: str | None = None, job_id: str | None = None, **_: object
    ) -> Any:
        if job_id is None:
            # Ibis opens a session the first time a connection compiles.
            return SimpleNamespace(
                result=lambda: None,
                destination=SimpleNamespace(project=CATALOG, dataset_id="_session"),
            )
        self.requests.append(("submit", job_id))
        if (location, job_id) in self.jobs:
            raise Conflict(job_id)
        if job_id in self.refusals:
            raise self.refusals.pop(job_id)
        self.submitted.append(job_id)
        if sql.startswith(f"CREATE TABLE `{ADDRESS.qualified_name}` PARTITION BY"):
            if self.raced:
                self.metadata = partitioned()
                self.failures[job_id] = Conflict(f"Already Exists: Table {ADDRESS.qualified_name}")
        job = TimedJob(self, job_id, sql, location)
        self.jobs[(location, job_id)] = job
        return job

    def query_and_wait(self, sql: str, **_: object) -> Rows:
        self.requests.append(("query", sql))
        return Rows(self.answer(sql))

    def get_job(
        self,
        job_id: str,
        location: str | None = None,
        retry: object = DEFAULT_RETRY,
        timeout: float | None = None,
    ) -> TimedJob:
        self.requests.append(("get_job", job_id))
        self.rpcs.append(("get_job", job_id, retry, timeout))
        self.unreachable(retry=retry)
        if self.lookup_failures.get(job_id):
            raise self.lookup_failures[job_id].pop(0)
        job = self.jobs.get((location, job_id))
        if job is None:
            raise NotFound(job_id)
        job.settle()
        return job

    def cancel_job(
        self,
        job_id: str,
        location: str | None = None,
        retry: object = DEFAULT_RETRY,
        timeout: float | None = None,
    ) -> TimedJob:
        self.requests.append(("cancel", job_id))
        self.rpcs.append(("cancel", job_id, retry, timeout))
        self.unreachable(retry=retry)
        job = self.jobs[(location, job_id)]
        job.settle()
        stops = self.clock() + self.cancel_delay
        if self.cancellable and job.state != "DONE" and job.ends_at > stops:
            self.failures[job_id] = BadRequest("Job execution was cancelled: User requested")
            job.ends_at = stops
        return job

    def get_table(self, name: str, **_: object) -> SimpleNamespace:
        self.requests.append(("get_table", name))
        if name == ADDRESS.qualified_name and self.metadata is not None:
            return self.metadata
        raise NotFound(name)

    def delete_table(self, name: str, *, not_found_ok: bool = False, **_: object) -> None:
        """Drops a table, as a finished step's cleanup does; kept apart from ``requests``, which
        holds what the step's calls asked."""
        self.dropped.append(name)
        self.tables.pop(name, None)

    def run(self, sql: str) -> pa.Table | None:
        """What a finished job did: its effect on the tables, or the rows it returned."""
        if created := re.match(r"CREATE TABLE `([^`]+)` OPTIONS \(.*?\) AS (.*)", sql, re.S):
            self.tables[created[1]] = self.schemas[created[2]]
            return None
        if dropped := re.match(r"DROP TABLE IF EXISTS `([^`]+)`", sql):
            self.tables.pop(dropped[1], None)
            return None
        if replaced := re.match(r"CREATE OR REPLACE TABLE `[^`]+` AS (.*)", sql, re.S):
            self.target = replaced[1]
            return None
        if sql.startswith(("CREATE TABLE", "MERGE")):
            self.metadata = partitioned()
            self.target = sql
            return None
        return self.answer(sql)

    def after(self, mark: int) -> list[tuple[str, str]]:
        return self.requests[mark:]


def reference(backend: Any, name: str, schema: dict[str, str], namespace: str) -> ir.Table:
    table: ir.Table = ops.DatabaseTable(
        name,
        schema=ibis.schema(schema),
        source=backend,
        namespace=ops.Namespace(catalog=CATALOG, database=namespace),
    ).to_expr()
    return table


class LegBackend:
    """Ibis's BigQuery backend as the warehouse resource uses it: compiling records the schema
    of every table query, so a finished ``CREATE TABLE ... AS`` knows the table's schema."""

    name = "bigquery"

    def __init__(self, client: LegClient) -> None:
        self.client = client
        self.namespaces: list[str] = []
        self.dropped: list[str] = []
        self.created: list[str] = []

    def compile(self, expression: ir.Expr, limit: int | None = None) -> str:
        sql = str(ibis.to_sql(expression if limit is None else expression.limit(limit), "bigquery"))
        if isinstance(expression, ir.Table):
            self.client.schemas[sql] = expression.schema()
        return sql

    def table(self, name: str, *, database: Any) -> ir.Table:
        catalog, namespace = database if isinstance(database, tuple) else (CATALOG, database)
        qualified = f"{catalog}.{namespace}.{name}"
        self.client.requests.append(("get_table", qualified))
        if qualified == ADDRESS.qualified_name:
            return reference(self, name, {"v": "int64"}, namespace)
        if qualified not in self.client.tables:
            raise NotFound(qualified)
        return reference(self, name, dict(self.client.tables[qualified].items()), namespace)

    def create_database(self, name: str, **_: object) -> None:
        self.namespaces.append(name)

    def create_table(self, name: str, **values: Any) -> ir.Table:
        self.created.append(name)
        return reference(self, name, dict(values["obj"].schema().items()), values["database"])

    def drop_table(self, name: str, *, database: str, force: bool = False) -> None:
        qualified = f"{CATALOG}.{database}.{name}"
        self.dropped.append(qualified)
        self.client.tables.pop(qualified, None)


def warehouse(monkeypatch: pytest.MonkeyPatch, backend: Any) -> WarehouseResource:
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda configuration: backend)
    return WarehouseResource(
        engine="bigquery", catalog=CATALOG, default_namespace="gold", location="EU"
    )


def changes_until(last: int) -> Callable[[str], pa.Table]:
    """Answers the model's queries: its total, and its convergence check, which finds changes
    until the newer state it compares is scratch call ``last``."""

    def answer(sql: str) -> pa.Table:
        if "SUM(" in sql:
            return pa.table({"x": pa.array([42], pa.int64())})
        newest = max(int(number) for number in re.findall(r"_c(\d+)`", sql))
        return pa.table({"x": pa.array([newest < last], pa.bool_())})

    return answer


def model(warehouse: WarehouseResource, backend: Any, *, factor: int = 2) -> ir.Table:
    """A model with a scratch table, a fixed-point iteration and a scalar query.

    Its calls: 0 scratch; iterate's 1 scratch, then per iteration a scratch, the convergence
    query and the release of the older state (2-4, 5-7, 8-10); 11 the total; 12 the commit.
    """
    source = reference(backend, "source", {"v": "int64"}, "bronze")
    seed = warehouse.materialize_scratch(source.mutate(v=source.v + 1))
    fixed = warehouse.iterate(
        seed,
        step=lambda current: current.mutate(v=current.v * factor),
        changed=lambda current, following: current.anti_join(following, "v").count() > 0,
        max_iterations=10,
    )
    total = warehouse.execute(fixed.v.sum())
    return fixed.mutate(total=ibis.literal(int(total)))


def write_table(warehouse: WarehouseResource, result: ir.Table, jobs: Jobs) -> None:
    warehouse.replace_table(address=ADDRESS, expression=result, publishing=fenced(jobs))


def write_days(warehouse: WarehouseResource, result: ir.Table, jobs: Jobs) -> None:
    warehouse.replace_date_partitions(
        address=ADDRESS,
        expression=result,
        partition_column="day",
        partition_dates=[date(2026, 1, 1)],
        publishing=fenced(jobs),
    )


@dataclass
class Leg:
    journal: Journal
    jobs: Jobs
    mark: int
    ended: bool = False


@dataclass
class Step:
    """One step's attempt run leg by leg, as the engine runs it: a journal per leg from the
    state the previous one left, round-tripped through JSON, and the publication's ids asked
    for again from the first ordinal in every leg."""

    resource: WarehouseResource
    backend: LegBackend
    function: Callable[[WarehouseResource, Any], ir.Table] = model
    write: Callable[[WarehouseResource, ir.Table, Jobs], None] = write_table
    prior: tuple[tuple[str, str], ...] = ()
    legs: list[Leg] = field(default_factory=list)

    @property
    def client(self) -> LegClient:
        return self.backend.client

    def leg(self, budget: float | None) -> Leg:
        previous = self.legs[-1].journal.state if self.legs else None
        state = None if previous is None else json.loads(json.dumps(previous))
        clock = self.client.clock
        journal = Journal(
            KEY,
            state,
            None
            if budget is None
            else LegBudget(
                clock() + budget, clock, limit=clock() + budget + LEG_TAIL, sleep=clock.sleep
            ),
        )
        leg = Leg(journal, Jobs(self.prior, "attempt1"), len(self.client.requests))
        self.legs.append(leg)
        try:
            with self.resource.journaled(journal):
                self.write(self.resource, self.function(self.resource, self.backend), leg.jobs)
        except LegEnded:
            assert journal.leg_ended
            leg.ended = True
            return leg
        self.resource.finish_journal(journal)
        return leg

    def run(self, *budgets: float | None) -> "Step":
        for budget in budgets:
            if not self.leg(budget).ended:
                return self
        raise AssertionError("the step did not finish in the legs given")


def step(monkeypatch: pytest.MonkeyPatch, client: LegClient | None = None, **options: Any) -> Step:
    backend = LegBackend(client or LegClient(changes_until(8)))
    return Step(warehouse(monkeypatch, backend), backend, **options)


def call_number(subject: str) -> int | None:
    found = re.search(r"_c(\d+)$", subject)
    return int(found[1]) if found else None


CALLS = 13


def test_a_model_cut_into_legs_at_any_call_produces_the_same_target(monkeypatch):
    """Cut at every call in turn: the same jobs are submitted once each, in the same order, the
    target is the same, the calls finished before the cut ask BigQuery nothing in the next leg,
    and the running one is adopted, not submitted again."""
    whole = step(monkeypatch).run(None)
    assert len(whole.client.submitted) == CALLS and whole.client.target is not None
    for cut in range(CALLS):
        legs = step(monkeypatch).run(cut + 0.5, None)
        first, second = legs.legs
        assert first.ended and not second.ended, cut
        assert legs.client.submitted == whole.client.submitted, cut
        assert legs.client.target == whole.client.target, cut
        assert sorted(legs.client.dropped) == sorted(whole.client.dropped), cut
        later = legs.client.after(second.mark)
        asked = [
            (kind, subject)
            for kind, subject in later
            if (number := call_number(subject)) is not None and number < cut
        ]
        assert asked == [], f"cut at {cut}: finished calls asked {asked}"
        running = whole.client.submitted[cut]
        assert ("submit", running) not in later and ("get_job", running) in later, cut
    assert first.jobs.unknown == ["attempt1_m0"], "a commit cut mid-wait keeps its seat"
    assert second.jobs.registered == [("attempt1_m0", "EU")] and second.jobs.unknown == []


def test_a_model_cut_at_every_call_in_one_attempt_produces_the_same_target(monkeypatch):
    whole = step(monkeypatch).run(None)
    legs = step(monkeypatch).run(*[1.5] * 20)
    assert len(legs.legs) > CALLS / 2 and all(leg.ended for leg in legs.legs[:-1])
    assert legs.client.submitted == whole.client.submitted
    assert legs.client.target == whole.client.target


def test_finished_calls_answer_from_the_journal_with_no_request(monkeypatch):
    done = step(monkeypatch).run(None)
    replay = Journal(KEY, json.loads(json.dumps(done.legs[0].journal.state)))
    mark = len(done.client.requests)
    with done.resource.journaled(replay):
        again = model(done.resource, done.backend)
    assert done.client.after(mark) == [], "no submission, lookup, wait or table read"
    assert ibis.to_sql(again, "bigquery") in done.client.target
    assert replay.position == CALLS - 1 and not replay.leg_ended


def test_a_released_scratch_table_still_replays(monkeypatch):
    legs = step(monkeypatch)
    legs.leg(6.5)
    released = f"_segmentstream_scratch_{Journal(KEY).table_suffix(1)}"
    assert f"{CATALOG}.gold.{released}" not in legs.client.tables, "call 4 released call 1"
    assert not legs.leg(None).ended
    assert ("get_table", f"{CATALOG}.gold.{released}") not in legs.client.after(legs.legs[1].mark)


def test_a_replayed_function_asking_for_another_query_fails_without_a_retry(monkeypatch):
    legs = step(monkeypatch)
    legs.leg(6.5)
    submitted = list(legs.client.submitted)
    legs.function = lambda resource, backend: model(resource, backend, factor=3)
    with pytest.raises(JournalMismatch, match=r"Warehouse call 2 \(scratch table\)") as raised:
        legs.leg(None)
    assert not raised.value.transient and legs.legs[1].journal.failure is not None
    assert legs.client.submitted == submitted, "nothing is submitted for the changed call"
    with legs.resource.journaled(legs.legs[1].journal), pytest.raises(JournalMismatch):
        legs.resource.execute(ibis.literal(1))


def test_a_leg_end_the_function_swallowed_is_still_seen(monkeypatch):
    client = LegClient()
    backend = LegBackend(client)
    resource = warehouse(monkeypatch, backend)
    source = reference(backend, "source", {"v": "int64"}, "bronze")
    journal = Journal(KEY, None, LegBudget(0.5, client.clock))
    refused: list[BaseException] = []
    entered: list[str] = []

    @contextmanager
    def publishing() -> Iterator[Jobs]:
        entered.append("fence")
        yield Jobs((), "attempt1")

    with resource.journaled(journal):
        try:
            resource.execute(source.v.sum())
        except BaseException:  # noqa: BLE001 - an author's catch-all
            pass
        try:
            resource.materialize_scratch(source)
        except BaseException as error:  # noqa: BLE001 - an author's catch-all
            refused.append(error)
        with pytest.raises(LegEnded):
            resource.replace_table(address=ADDRESS, expression=source, publishing=publishing)
    assert journal.leg_ended and isinstance(refused[0], LegEnded)
    assert client.submitted == [journal.job_id(0)] and entered == [], "nothing more is started"
    assert journal.running is not None and journal.running.job_id == journal.job_id(0)


def test_scratch_and_staging_tables_outlive_a_leg_and_the_finish_drops_them(monkeypatch):
    def function(resource: WarehouseResource, backend: Any) -> ir.Table:
        events = reference(backend, "events", {"day": "date", "v": "string"}, "bronze")
        return resource.materialize_scratch(events.filter(events.v != ""))

    legs = step(monkeypatch, function=function, write=write_days)
    legs.leg(2.5)  # 0 scratch, 1 staging, 2 the target's metadata, 3 the merge, cut mid-wait
    scratch, staging = sorted(legs.client.tables)[::-1]
    assert "_segmentstream_scratch_" in scratch and "_segmentstream_revenue_" in staging
    assert legs.legs[0].jobs.unknown == ["attempt1_m0"]
    legs.resource.teardown_after_execution(dg.build_init_resource_context())
    with pytest.raises(RuntimeError, match="unfinished"):
        legs.resource.finish_journal(legs.legs[0].journal)
    assert legs.client.dropped == [] and set(legs.client.tables) == {scratch, staging}
    assert not legs.leg(None).ended
    assert sorted(legs.client.dropped) == sorted([scratch, staging])
    assert legs.client.tables == {} and legs.client.target.startswith("MERGE")
    legs.resource.finish_journal(legs.legs[1].journal)
    assert len(legs.client.dropped) == 2, "the finish drops once"


def test_a_raced_creation_replays_the_branch_it_took(monkeypatch):
    """The target was missing, another writer created it first and the creation met a 409, so
    the merge followed. The replay reads none of that again and takes the same branch."""

    def function(resource: WarehouseResource, backend: Any) -> ir.Table:
        return reference(backend, "events", {"day": "date", "v": "string"}, "bronze")

    client = LegClient()
    client.metadata, client.raced = None, True
    legs = step(monkeypatch, client, function=function, write=write_days)
    legs.leg(2.5)  # 0 staging, 1 lookup, 2 creation (409), 3 and 4 lookups, 5 merge: cut
    assert legs.client.submitted[1:] == ["attempt1_m0", "attempt1_m1"]
    assert not legs.leg(None).ended
    later = legs.client.after(legs.legs[1].mark)
    assert [request for request in later if request[0] != "wait"] == [
        ("get_job", "attempt1_m1"),
        ("get_table", ADDRESS.qualified_name),
    ], "the target read after the merge is the only new read"
    assert legs.client.submitted[1:] == ["attempt1_m0", "attempt1_m1"]
    assert legs.legs[1].jobs.registered == [("attempt1_m0", "EU"), ("attempt1_m1", "EU")]
    assert legs.legs[1].jobs.unknown == []


def test_a_job_that_failed_between_legs_raises_its_error_in_the_next(monkeypatch):
    total = Journal(KEY).job_id(11)
    whole = step(monkeypatch)
    whole.client.failures[total] = BadRequest("Syntax error: Unexpected end of script")
    with pytest.raises(WarehouseMaterializationError) as uncut:
        whole.run(None)
    legs = step(monkeypatch)
    legs.leg(11.5)
    legs.client.failures[total] = BadRequest("Syntax error: Unexpected end of script")
    with pytest.raises(WarehouseMaterializationError) as replayed:
        legs.leg(None)
    for error in (uncut.value, replayed.value):
        assert str(error) == "Warehouse query execution failed." and not error.transient
        assert "Unexpected end of script" in str(error.__cause__)
    assert legs.client.submitted.count(total) == 1


def test_a_job_outlasting_the_budget_is_adopted_and_never_submitted_twice(monkeypatch):
    legs = step(monkeypatch)
    total = Journal(KEY).job_id(11)
    legs.client.durations[total] = 5.0
    legs.run(11.5, 1.0, 1.0, 1.0, 1.0, None)
    assert [leg.ended for leg in legs.legs] == [True, True, True, True, True, False]
    assert legs.client.submitted.count(total) == 1
    assert legs.client.requests.count(("get_job", total)) == 5, "each later leg looks it up"
    assert len(legs.client.submitted) == CALLS


def test_the_wait_for_an_older_attempts_job_obeys_the_budget(monkeypatch):
    def function(resource: WarehouseResource, backend: Any) -> ir.Table:
        return reference(backend, "source", {"v": "int64"}, "bronze")

    client = LegClient()
    client.durations["attempt0_m0"] = 2.5
    client.query("CREATE OR REPLACE TABLE x AS attempt 0", location="EU", job_id="attempt0_m0")
    legs = step(monkeypatch, client, function=function, prior=(("attempt0_m0", "EU"),))
    legs.run(1.0, 1.0, None)
    assert [leg.ended for leg in legs.legs] == [True, True, False]
    assert [leg.jobs.registered for leg in legs.legs] == [[], [], [("attempt1_m0", "EU")]]
    assert client.submitted == ["attempt0_m0", "attempt1_m0"]


def test_a_query_result_bigquery_no_longer_holds_fails_retryably(monkeypatch):
    client = LegClient(lambda sql: pa.table({"v": pa.array([1, 2], pa.int64())}))
    resource = warehouse(monkeypatch, LegBackend(client))
    source = reference(resource.backend, "source", {"v": "int64"}, "bronze")
    first = Journal(KEY)
    with resource.journaled(first):
        resource.execute(source)
    client.expired.add(first.job_id(0))
    second = Journal(KEY, first.state)
    with (
        resource.journaled(second),
        pytest.raises(JournalResultUnavailable, match="24 hours") as raised,
    ):
        resource.execute(source)
    assert raised.value.transient
    # A function that caught it cannot go on to another value: the journal takes no more
    # calls and says the attempt failed, with the call still recorded done.
    assert isinstance(second.failure, JournalResultUnavailable) and second.failure.transient
    assert status_of(second, 0) == "done"
    with resource.journaled(second), pytest.raises(JournalResultUnavailable):
        resource.materialize_scratch(source)
    assert client.submitted == [first.job_id(0)]
    Journal(KEY, json.loads(json.dumps(second.state)))


def test_a_recorded_result_that_cannot_be_read_again_fails_the_attempt_even_when_caught(
    monkeypatch,
):
    """A later leg's request for a finished query's result fails for another reason than its
    expiry. An earlier leg read that result, so the attempt fails retryably whatever the
    function does: the journal takes no more calls, and a replay that then returns early fails
    for the lost result, not for the calls it left out."""
    client = LegClient(lambda sql: pa.table({"v": pa.array([1, 2], pa.int64())}))
    resource = warehouse(monkeypatch, LegBackend(client))
    source = reference(resource.backend, "source", {"v": "int64"}, "bronze")
    first = Journal(KEY)
    with resource.journaled(first):
        resource.execute(source)
        resource.execute(source.v.sum())
    client.lookup_failures[first.job_id(0)] = [unavailable("reading it again")]
    second = Journal(KEY, json.loads(json.dumps(first.state)))
    with resource.journaled(second):
        with pytest.raises(JournalResultUnavailable, match="could not be read again") as raised:
            resource.execute(source)
        assert raised.value.transient
        assert isinstance(raised.value.__cause__, ServiceUnavailable)
        with pytest.raises(JournalResultUnavailable):
            resource.execute(source.v.sum())
    second.ensure_consumed()
    assert isinstance(second.failure, JournalResultUnavailable) and second.failure.transient
    assert [status_of(second, number) for number in (0, 1)] == ["done", "done"]
    Journal(KEY, json.loads(json.dumps(second.state)))


def test_an_adopted_query_whose_result_bigquery_no_longer_holds_fails_retryably(monkeypatch):
    """A leg ends while the query runs, the query finishes, and the next leg comes after
    BigQuery dropped its result. The job is done and did not fail, so the attempt fails
    retryably, the journal records no failure of the job and takes no more calls."""
    client = LegClient(lambda sql: pa.table({"v": pa.array([1, 2], pa.int64())}))
    resource = warehouse(monkeypatch, LegBackend(client))
    source = reference(resource.backend, "source", {"v": "int64"}, "bronze")
    first = Journal(KEY, None, LegBudget(client.clock() + 0.5, client.clock))
    job_id = first.job_id(0)
    client.durations[job_id] = 2.0
    with resource.journaled(first), pytest.raises(LegEnded):
        resource.execute(source)
    assert status_of(first, 0) == "running"
    client.expired.add(job_id)
    second = Journal(KEY, json.loads(json.dumps(first.state)))
    with (
        resource.journaled(second),
        pytest.raises(JournalResultUnavailable, match="24 hours") as raised,
    ):
        resource.execute(source)
    assert raised.value.transient
    assert client.submitted.count(job_id) == 1
    assert status_of(second, 0) == "running", "the job did not fail"
    assert isinstance(second.failure, JournalResultUnavailable) and second.failure.transient
    with resource.journaled(second), pytest.raises(JournalResultUnavailable):
        resource.execute(source)


def test_a_cancelled_run_asks_bigquery_to_cancel_the_running_job(monkeypatch):
    """BigQuery stops a cancelled job a moment after the request: the worker waits for it, on its
    own clock, and then BigQuery says it is done."""
    legs = step(monkeypatch)
    legs.client.durations[Journal(KEY).job_id(11)] = 1_000.0
    legs.leg(11.5)
    state = legs.legs[0].journal.state
    running = Journal(KEY, state).running
    assert running is not None and running.kind == QUERY
    asked = legs.client.clock()
    clock = legs.client.clock
    budget = LegBudget(clock() + 100.0, clock, sleep=clock.sleep)
    assert legs.resource.cancel_journaled_job(Journal(KEY, state, budget))
    cancelled = legs.client.after(legs.client.requests.index(("cancel", running.job_id)))
    assert set(cancelled) == {("cancel", running.job_id), ("get_job", running.job_id)}
    assert asked + legs.client.cancel_delay <= clock() < asked + 2 * legs.client.cancel_delay, (
        "it looked the job alone up until it stopped"
    )

    still = step(monkeypatch)
    still.client.cancellable = False
    still.client.durations["attempt1_m0"] = 1_000.0
    still.leg(12.5)
    running = Journal(KEY, still.legs[0].journal.state).running
    assert running is not None and running.kind == COMMIT and running.job_id == "attempt1_m0"
    clock = still.client.clock
    budget = LegBudget(clock() + 100.0, clock, sleep=clock.sleep)
    assert not still.resource.cancel_journaled_job(
        Journal(KEY, still.legs[0].journal.state, budget)
    )

    done = step(monkeypatch).run(None)
    assert Journal(KEY, done.legs[0].journal.state).running is None
    assert done.resource.cancel_journaled_job(Journal(KEY, done.legs[0].journal.state))


def test_the_wait_for_a_cancelled_job_is_short_and_inside_the_legs_budget(monkeypatch):
    """A job BigQuery does not stop within the wait's bound, or within what is left of the leg's
    budget, is not known to have ended: the worker stops waiting and says so."""
    for left, waited in ((None, CANCEL_WAIT_SECONDS), (5.0, 5.0), (0.0, 0.0)):
        slow = step(monkeypatch)
        slow.client.cancel_delay = 10 * CANCEL_WAIT_SECONDS
        slow.client.durations[Journal(KEY).job_id(11)] = 100 * CANCEL_WAIT_SECONDS
        slow.leg(11.5)
        clock = slow.client.clock
        if left is None:
            # Without a budget, the worker's clock is the process's: it pauses on it.
            monkeypatch.setattr("time.monotonic", clock)
            monkeypatch.setattr("time.sleep", clock.sleep)
        budget = None if left is None else LegBudget(clock() + left, clock, sleep=clock.sleep)
        journal = Journal(KEY, slow.legs[0].journal.state, budget)
        asked = clock()
        assert not slow.resource.cancel_journaled_job(journal), left
        assert clock() == asked + waited, left
        monkeypatch.undo()


def cancelling(monkeypatch: pytest.MonkeyPatch, *, stops: bool = True) -> tuple[Step, Journal]:
    """A step whose leg ended while its total query runs, a long job; BigQuery stops it a
    moment after a cancel when it ``stops``."""
    running = step(monkeypatch)
    running.client.durations[Journal(KEY).job_id(11)] = 1_000.0
    running.client.cancellable = stops
    running.leg(11.5)
    state = running.legs[0].journal.state
    return running, Journal(KEY, state)


def bounded(client: LegClient, since: int, deadline: float, sent: list[float]) -> None:
    """Every request of the cancel since ``since`` was sent once, without the client's retry,
    its transport timeout within what was left of the deadline when it was sent."""
    for (kind, job_id, retry, timeout), at in zip(client.rpcs[since:], sent, strict=True):
        assert retry is None, (kind, job_id)
        assert timeout is not None and 0 < timeout <= deadline - at + 1e-9, (kind, timeout, at)


def test_the_cancel_of_a_job_bigquery_cannot_be_reached_about_ends_at_its_deadline(monkeypatch):
    """BigQuery answers every request with a 503 for two minutes. The client's own retry would
    wait it out, ten minutes at most; the worker's cancel is bounded by one deadline on its own
    clock, 30 seconds, over the request, every lookup and every retry of each, and then takes
    the job as still running."""
    legs, carried = cancelling(monkeypatch)
    clock = legs.client.clock
    legs.client.unreachable_until = clock() + 120.0
    sent: list[float] = []
    since = len(legs.client.rpcs)
    for name in ("cancel_job", "get_job"):
        original = getattr(legs.client, name)

        def timed(*args: Any, _original: Any = original, **options: Any) -> Any:
            sent.append(clock())
            return _original(*args, **options)

        monkeypatch.setattr(legs.client, name, timed)
    asked = clock()
    budget = LegBudget(asked + 500.0, clock, limit=asked + 700.0, sleep=clock.sleep)
    assert not legs.resource.cancel_journaled_job(Journal(KEY, carried.state, budget))
    assert clock() <= asked + CANCEL_WAIT_SECONDS
    assert len(sent) > 2, "transient failures are tried again while time is left"
    bounded(legs.client, since, asked + CANCEL_WAIT_SECONDS, sent)


def test_a_failure_after_the_legs_budget_still_cancels_within_what_the_invocation_affords(
    monkeypatch,
):
    """A failure that came once the leg's budget was spent still asks BigQuery to cancel its job
    and waits for it, bounded by what the invocation can afford: halfway from the budget's end
    to the function's limit, so the rest records the outcome."""
    legs, carried = cancelling(monkeypatch)
    clock = legs.client.clock
    now = clock()
    spent = LegBudget(now - 90.0, clock, limit=now + 110.0, sleep=clock.sleep)
    assert spent.closing(CANCEL_WAIT_SECONDS) == now + 10.0
    assert legs.resource.cancel_journaled_job(Journal(KEY, carried.state, spent))
    assert clock() <= now + 10.0

    unstopped, carried = cancelling(monkeypatch, stops=False)
    clock = unstopped.client.clock
    now = clock()
    spent = LegBudget(now - 90.0, clock, limit=now + 110.0, sleep=clock.sleep)
    assert not unstopped.resource.cancel_journaled_job(Journal(KEY, carried.state, spent))
    assert now + 9.0 <= clock() <= now + 10.0, "it waited what it could afford, no more"

    late, carried = cancelling(monkeypatch)
    clock = late.client.clock
    now = clock()
    past = LegBudget(now - 300.0, clock, limit=now - 100.0, sleep=clock.sleep)
    mark = len(late.client.requests)
    assert not late.resource.cancel_journaled_job(Journal(KEY, carried.state, past))
    assert late.client.after(mark) == [] and clock() == now, "nothing left to spend on it"


def test_a_credential_refresh_inside_the_cancel_keeps_to_the_cancels_deadline(monkeypatch):
    """Every request of the cancel is sent with the cancel's own deadline in force, so a refresh
    of the deployment's credentials inside one of them retries only within it."""
    from segmentstream import _deadline

    legs, carried = cancelling(monkeypatch)
    clock = legs.client.clock
    seen: list[_deadline.Deadline | None] = []
    for name in ("cancel_job", "get_job"):
        original = getattr(legs.client, name)

        def recording(*args: Any, _original: Any = original, **options: Any) -> Any:
            seen.append(_deadline.current())
            return _original(*args, **options)

        monkeypatch.setattr(legs.client, name, recording)
    now = clock()
    budget = LegBudget(now + 500.0, clock, limit=now + 700.0, sleep=clock.sleep)
    assert legs.resource.cancel_journaled_job(Journal(KEY, carried.state, budget))
    assert seen and all(
        deadline is not None and deadline.at == now + CANCEL_WAIT_SECONDS for deadline in seen
    )
    assert _deadline.current() is None, "restored once the cancel ends"


def test_the_drops_of_a_finished_step_are_bounded_while_bigquery_cannot_be_reached(
    monkeypatch, caplog
):
    """BigQuery answers every drop with a 503. The client's own retry would hold each for ten
    minutes; the drops keep to one deadline of 30 seconds on the worker's clock, never past
    what the leg affords, each request without the client's retry and its transport timeout
    within what was left. The tables are left to their expiry, and the step's outcome stands."""
    from segmentstream.warehouse._leg import CLEANUP_SECONDS

    legs = step(monkeypatch)
    legs.leg(11.5)
    journal = Journal(KEY, legs.legs[0].journal.state)
    clock = legs.client.clock
    sent: list[tuple[float, object, float | None]] = []

    def unreachable(name: str, *, not_found_ok: bool = False, **options: Any) -> None:
        sent.append((clock(), options.get("retry", DEFAULT_RETRY), options.get("timeout")))
        clock.sleep(0.2)
        raise unavailable("dropping")

    monkeypatch.setattr(legs.client, "delete_table", unreachable)
    now = clock()
    budget = LegBudget(now - 10.0, clock, limit=now + 190.0, sleep=clock.sleep)
    finished = Journal(KEY, journal.state, budget)
    legs.resource.finish_journal(finished)
    assert clock() <= now + CLEANUP_SECONDS + 1e-9
    assert len(sent) > 2, "a passing failure is tried again while time is left"
    assert all(
        retry is None and 0 < (timeout or 0) <= now + 30 - at + 1e-9 for at, retry, timeout in sent
    )
    assert "expires on its own" in caplog.text


def test_the_report_that_a_cancelled_commit_ended_gets_the_legs_ending_allowance():
    """A failure that came once the budget was spent still leaves the report time (it had
    none before): the cleanup's seconds, never past halfway to the function's limit."""
    from segmentstream.engine.execution import _allowance
    from segmentstream.warehouse._leg import CLEANUP_SECONDS

    clock = Clock()
    clock.now = 1_000.0
    spent = LegBudget(990.0, clock, limit=1_030.0)
    assert _allowance(SimpleNamespace(budget=spent)) == pytest.approx(10.0), "until halfway"
    spent_long_ago = LegBudget(900.0, clock, limit=1_300.0)
    assert _allowance(SimpleNamespace(budget=spent_long_ago)) == pytest.approx(CLEANUP_SECONDS)
    early = LegBudget(1_500.0, clock, limit=1_700.0)
    assert _allowance(SimpleNamespace(budget=early)) == pytest.approx(CLEANUP_SECONDS)
    late = LegBudget(700.0, clock, limit=900.0)
    assert _allowance(SimpleNamespace(budget=late)) == 0.0, "nothing left to spend on it"


class VirtualTime:
    """The process's monotonic clock and sleep, virtual: the real BigQuery client's retries
    and the worker's pauses move it, and so does each request by what its transport takes."""

    def __init__(self) -> None:
        self.now = 10_000.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(seconds, 0.0)


def test_the_cancel_is_bounded_on_the_real_bigquery_client(monkeypatch):
    """The installed BigQuery client, its requests intercepted at its connection: a cancel
    answered, then every lookup answered 503 (or, the second time, hanging until its transport
    timeout). The client's own retries and polling run on the same virtual clock as the worker,
    and the cancel still ends within its 30 seconds, every request's transport timeout within
    what was left."""
    import requests
    from google.auth.credentials import AnonymousCredentials
    from google.cloud import bigquery

    for hanging in (False, True):
        time_ = VirtualTime()
        monkeypatch.setattr("time.monotonic", time_)
        monkeypatch.setattr("time.sleep", time_.sleep)
        _, carried = cancelling(monkeypatch)
        running = carried.running
        assert running is not None
        real = bigquery.Client(project=CATALOG, credentials=AnonymousCredentials())
        resource = {
            "jobReference": {
                "projectId": CATALOG,
                "jobId": running.job_id,
                "location": running.location,
            },
            "configuration": {"query": {"query": "SELECT 1"}},
            "status": {"state": "RUNNING"},
        }
        sent: list[tuple[str, str, float, float | None]] = []

        def api_request(
            method: str,
            path: str,
            timeout: float | None = None,
            _sent: list[tuple[str, str, float, float | None]] = sent,
            _time: VirtualTime = time_,
            _hanging: bool = hanging,
            **_: object,
        ) -> Any:
            _sent.append((method, path, _time(), timeout))
            if method == "POST" and path.endswith("/cancel"):
                _time.sleep(0.2)
                return {"job": resource}
            if _hanging:
                # The connection hangs until the transport gives up (a minute when unset).
                _time.sleep(60.0 if timeout is None else timeout)
                raise requests.exceptions.ReadTimeout("read timed out")
            _time.sleep(0.2)
            raise ServiceUnavailable("Service Unavailable")

        monkeypatch.setattr(real._connection, "api_request", api_request)
        backend = SimpleNamespace(client=real)
        monkeypatch.setattr(_resource, "_connect_bigquery", lambda configuration: backend)
        warehouse_ = WarehouseResource(
            engine="bigquery", catalog=CATALOG, default_namespace="gold", location="EU"
        )
        asked = time_()
        budget = LegBudget(asked + 500.0, time_, limit=asked + 700.0, sleep=time_.sleep)
        assert not warehouse_.cancel_journaled_job(Journal(KEY, carried.state, budget))
        deadline = asked + CANCEL_WAIT_SECONDS
        assert time_() <= deadline + 1e-9, f"hanging={hanging}: took {time_() - asked:.1f} s"
        assert sent[0][0] == "POST" and len(sent) > 1, hanging
        for method, path, at, timeout in sent:
            assert timeout is not None and timeout <= deadline - at + 1e-9, (method, path, at)
        monkeypatch.undo()


def test_a_wait_is_bounded_by_the_legs_budget_on_the_real_bigquery_client(monkeypatch):
    """The installed BigQuery client, its requests intercepted at its connection, every request
    about a running job answered 503 (or, the second time, hanging until its transport
    timeout). The client's own retries and polling run on the same virtual clock as the worker.
    Before, the client's ten-minute retry of a poll held the wait past the leg's budget; now the
    wait, the lookups after it and every retry of each end inside the budget, every request's
    transport timeout within what was left, and the leg ends as for a job still running."""
    import requests
    from google.auth.credentials import AnonymousCredentials
    from google.cloud import bigquery

    from segmentstream.warehouse._journal import _JobEnd

    for hanging in (False, True):
        time_ = VirtualTime()
        monkeypatch.setattr("time.monotonic", time_)
        monkeypatch.setattr("time.sleep", time_.sleep)
        real = bigquery.Client(project=CATALOG, credentials=AnonymousCredentials())
        job_id = Journal(KEY).job_id(0)
        resource = {
            "jobReference": {"projectId": CATALOG, "jobId": job_id, "location": "EU"},
            "configuration": {"query": {"query": "SELECT 1"}},
            "status": {"state": "RUNNING"},
        }
        sent: list[tuple[str, str, float, float | None]] = []

        def api_request(
            method: str,
            path: str,
            timeout: float | None = None,
            _sent: list[tuple[str, str, float, float | None]] = sent,
            _time: VirtualTime = time_,
            _hanging: bool = hanging,
            **_: object,
        ) -> Any:
            _sent.append((method, path, _time(), timeout))
            if _hanging:
                _time.sleep(60.0 if timeout is None else timeout)
                raise requests.exceptions.ReadTimeout("read timed out")
            _time.sleep(0.2)
            raise ServiceUnavailable("Service Unavailable")

        monkeypatch.setattr(real._connection, "api_request", api_request)
        job = bigquery.QueryJob.from_api_repr(resource, real)
        began = time_()
        deadline = began + 100.0
        budget = LegBudget(deadline, time_, limit=deadline + 200.0, sleep=time_.sleep)
        journal = Journal(KEY, None, budget)
        with pytest.raises(LegEnded):
            journal._settled(real, (job_id, "EU"), job, _JobEnd(None))
        assert journal.leg_ended
        assert time_() <= deadline + 1e-9, f"hanging={hanging}: took {time_() - began:.1f} s"
        assert len(sent) > 2, "it kept asking while the budget lasted"
        for method, path, at, timeout in sent:
            assert timeout is not None and timeout <= deadline - at + 1e-9, (method, path, at)
        monkeypatch.undo()


def test_a_journal_state_keeps_each_schema_once_and_stays_small(monkeypatch):
    iterations = 60
    legs = step(monkeypatch, LegClient(changes_until(3 * iterations - 1)))
    legs.function = lambda resource, backend: _iterated(resource, backend, iterations)
    legs.run(None)
    state = legs.legs[0].journal.state
    calls = len(state["calls"])
    assert calls == 2 + 3 * iterations + 1 and len(state["schemas"]) == 1
    per_call = legs.legs[0].journal.size / calls
    assert per_call < 150, per_call
    assert per_call * (3 * 1_000 + 3) < 1_000_000, "an iterate at its bound fits a megabyte"


def _iterated(resource: WarehouseResource, backend: Any, iterations: int) -> ir.Table:
    source = reference(backend, "source", {"v": "int64", "label": "string"}, "bronze")
    seed = resource.materialize_scratch(source)
    return resource.iterate(
        seed,
        step=lambda current: current.mutate(v=current.v + 1),
        changed=lambda current, following: current.anti_join(following, "v").count() > 0,
        max_iterations=iterations,
    )


def test_a_state_of_another_attempt_is_refused():
    with pytest.raises(ValueError, match="another step or attempt"):
        Journal("run-1\0gold/revenue\0attempt-2", Journal(KEY).state)


# ---- binding -------------------------------------------------------------------------------


def test_a_journaled_call_from_another_thread_is_refused(monkeypatch):
    client = LegClient()
    resource = warehouse(monkeypatch, LegBackend(client))
    source = reference(resource.backend, "source", {"v": "int64"}, "bronze")
    errors: list[BaseException] = []
    with resource.journaled(Journal(KEY)):
        context = contextvars.copy_context()

        def elsewhere() -> None:
            try:
                context.run(resource.execute, source.v.sum())
            except Exception as error:  # noqa: BLE001 - recorded for the assertion
                errors.append(error)

        thread = threading.Thread(target=elsewhere)
        thread.start()
        thread.join(5)
    assert isinstance(errors[0], JournalRefused) and client.submitted == []


def test_steps_on_two_threads_keep_their_own_journals(monkeypatch):
    client = LegClient()
    backend = LegBackend(client)
    resource = warehouse(monkeypatch, backend)
    source = reference(backend, "source", {"v": "int64"}, "bronze")
    both = threading.Barrier(2)
    journals = {name: Journal(f"run-1\0{name}\0attempt-1") for name in ("first", "second")}

    def run(name: str) -> None:
        with resource.journaled(journals[name]):
            both.wait(5)
            resource.materialize_scratch(source.mutate(w=ibis.literal(name)))
            both.wait(5)

    threads = [threading.Thread(target=run, args=(name,)) for name in journals]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(5)
    assert sorted(client.submitted) == sorted(j.job_id(0) for j in journals.values())
    assert all(len(journal.state["calls"]) == 1 for journal in journals.values())
    assert resource._scratch_tables == {}


def test_without_a_binding_on_its_thread_a_call_runs_as_before(monkeypatch):
    client = LegClient()
    backend = LegBackend(client)
    resource = warehouse(monkeypatch, backend)
    source = reference(backend, "source", {"v": "int64"}, "bronze")
    created: list[ir.Table] = []
    with resource.journaled(Journal(KEY)):
        thread = threading.Thread(
            target=lambda: created.append(resource.materialize_scratch(source))
        )
        thread.start()
        thread.join(5)
    assert client.submitted == [] and len(backend.created) == 1
    assert created[0].op().name in resource._scratch_tables, "the teardown drops it, as before"


def test_a_journal_is_bound_once_per_context(monkeypatch):
    resource = warehouse(monkeypatch, LegBackend(LegClient()))
    with resource.journaled(Journal(KEY)), pytest.raises(RuntimeError, match="already bound"):
        with resource.journaled(Journal(KEY)):
            pass


# ---- execute parity with Ibis --------------------------------------------------------------


def ibis_backend(client: LegClient) -> Any:
    return ibis.bigquery.connect(client=client, storage_client=object(), dataset_id="gold")


def scalars(table: ir.Table) -> list[tuple[ir.Expr, pa.Array]]:
    return [
        (table.b.any(), pa.array([True])),
        (table.v.sum(), pa.array([42], pa.int64())),
        (table.v.max(), pa.array([None], pa.int64())),
        (table.f.mean(), pa.array([0.1], pa.float64())),
        (table.s.max(), pa.array(["δ"], pa.string())),
        (table.d.max(), pa.array([date(2026, 1, 2)], pa.date32())),
        (
            table.ts.max(),
            pa.array([datetime(2026, 1, 2, 3, 4, 5, 6, tzinfo=UTC)], pa.timestamp("us", tz="UTC")),
        ),
        (table.n.sum(), pa.array([Decimal("1.500000000")], pa.decimal128(38, 9))),
        (table.v.collect(), pa.array([[1, 2]], pa.list_(pa.int64()))),
    ]


def same(left: Any, right: Any) -> None:
    if isinstance(left, pd.DataFrame):
        pd.testing.assert_frame_equal(left, right)
        return
    if isinstance(left, pd.Series):
        pd.testing.assert_series_equal(left, right)
        return
    assert type(left) is type(right), (left, right)
    if isinstance(left, np.ndarray):
        assert left.tolist() == right.tolist()
    elif isinstance(left, float) and left != left:
        assert right != right
    else:
        assert left == right


@pytest.mark.parametrize("journaled", [False, True])
def test_sql_column_order_is_checked_before_ibis_renames_and_converts(monkeypatch, journaled):
    rows = pa.table({"day": [date(2026, 1, 1)], "workspace": ["private-id"], "state": ["live"]})
    client = LegClient(lambda sql: rows)
    backend = ibis_backend(client)
    resource = warehouse(monkeypatch, backend)
    sql = "SELECT day, workspace, state FROM source"
    wrong = backend.sql(sql, schema={"state": "string", "day": "date", "workspace": "string"})
    right = backend.sql(sql, schema={"day": "date", "workspace": "string", "state": "string"})

    def check():
        with pytest.raises(WarehouseMaterializationError, match="column 1.*day.*state") as error:
            resource.execute(wrong)
        assert not error.value.transient
        assert "private-id" not in str(error.value)
        assert resource.execute(right)["workspace"].tolist() == ["private-id"]

    if journaled:
        with resource.journaled(Journal(KEY)):
            check()
    else:
        check()


def test_a_journaled_execute_returns_what_ibis_does_live_and_replayed(monkeypatch):
    answers: dict[str, pa.Table] = {}
    client = LegClient(lambda sql: answers[sql])
    backend = ibis_backend(client)
    resource = warehouse(monkeypatch, backend)
    source = reference(
        backend,
        "source",
        {
            "b": "boolean",
            "v": "int64",
            "f": "float64",
            "s": "string",
            "d": "date",
            "ts": "timestamp('UTC')",
            "n": "decimal(38, 9)",
        },
        "bronze",
    )
    rows = pa.table({"v": pa.array([1, 2], pa.int64()), "s": pa.array(["a", None])})
    column = pa.table({"s": pa.array(["a", "b"])})
    cases = [*scalars(source), (source.select("v", "s").limit(2), rows), (source.s, column)]
    for expression, value in cases:
        result = value if isinstance(value, pa.Table) else pa.table({"x": value})
        answers[backend.compile(expression.as_table())] = result
    unbound = [resource.execute(expression) for expression, _ in cases]
    live = Journal(KEY)
    with resource.journaled(live):
        journaled = [resource.execute(expression) for expression, _ in cases]
    mark = len(client.requests)
    with resource.journaled(Journal(KEY, json.loads(json.dumps(live.state)))):
        replayed = [resource.execute(expression) for expression, _ in cases]
    for expected, now, again in zip(unbound, journaled, replayed, strict=True):
        same(expected, now)
        same(expected, again)
    read_again = {subject for kind, subject in client.after(mark) if kind == "get_job"}
    assert read_again == {
        live.job_id(number) for number in (len(cases) - 3, len(cases) - 2, len(cases) - 1)
    }, "only the array, the table and the column are read again from their jobs"


# ---- what a replay must not trip over ------------------------------------------------------


#: The identity's anonymous dataset, the session Ibis uploads in-memory tables into.
SESSION = "_anonymous"


class MemtableClient(LegClient):
    """A client Ibis's own BigQuery backend runs on, with BigQuery's session dataset.

    Ibis opens a session per connection, and every connection of one identity gets the same
    dataset (the identity's anonymous one), whose tables outlive the connection until BigQuery
    expires them, about a day later. In-memory tables are uploaded there with ``WRITE_EMPTY``,
    which BigQuery refuses with a 409 when the table already holds rows: at the request when it
    held them before, at the job's end when another upload of the same table finished first
    (``raced``); a table that exists empty takes the upload. A session table expires a day after
    its upload (``expiries``, on the clock's wall time), unless its expiry is pushed; a query
    that reads one the dataset no longer holds fails with a 404, as BigQuery's job does, its
    error result ``notFound``. ``vanishing`` names tables that expire just after BigQuery
    refuses an upload of them. ``uploads`` lists the uploads BigQuery took, ``refused`` the ones it
    refused, ``session`` what the dataset holds, by name, with its row count.
    """

    def __init__(self, answer: Callable[[str], pa.Table]) -> None:
        super().__init__(answer)
        self.uploads: list[str] = []
        self.refused: list[str] = []
        self.session: dict[str, int] = {}
        self.expiries: dict[str, datetime] = {}
        self.raced: set[str] = set()
        self.vanishing: set[str] = set()
        self.extended: list[str] = []
        self.sessions = 0
        self.epoch = datetime(2026, 11, 11, tzinfo=UTC)

    def wall(self) -> datetime:
        return self.epoch + timedelta(seconds=self.clock())

    def expire(self) -> None:
        """Drops what has expired, as BigQuery does."""
        for name in list(self.session):
            expires = self.expiries.get(name)
            if expires is not None and expires <= self.wall():
                self.session.pop(name)
                self.expiries.pop(name, None)

    def held(self, name: str, rows: int, expires: timedelta) -> None:
        """A session table an earlier run uploaded, that expires ``expires`` from now."""
        self.session[name] = rows
        self.expiries[name] = self.wall() + expires

    def update_table(self, table: Any, fields: list[str], **_: object) -> Any:
        assert fields == ["expires"]
        if table.dataset_id != SESSION:
            return table
        self.expire()
        if table.table_id not in self.session:
            raise NotFound(f"Not found: Table {CATALOG}:{SESSION}.{table.table_id}")
        self.extended.append(table.table_id)
        self.expiries[table.table_id] = table.expires
        return table

    def query(self, sql: str, **options: Any) -> Any:
        if options.get("job_id") is None:
            self.sessions += 1
            return SimpleNamespace(
                result=lambda: None,
                destination=SimpleNamespace(project=CATALOG, dataset_id=SESSION),
            )
        self.expire()
        for name in re.findall(rf"`{SESSION}`\.`([^`]+)`", sql):
            if name not in self.session:
                self.failures[str(options["job_id"])] = NotFound(
                    f"Not found: Table {CATALOG}:{SESSION}.{name}"
                )
        return super().query(sql, **options)

    def delete_table(self, table: Any, not_found_ok: bool = False, **_: object) -> None:
        if isinstance(table, str):
            super().delete_table(table)
            return
        self.session.pop(table.table_id, None)

    def load_table_from_dataframe(
        self, frame: Any, destination: Any, *, job_config: Any, **_: object
    ) -> Any:
        assert destination.dataset_id == SESSION
        assert job_config.write_disposition == "WRITE_EMPTY"
        name = destination.table_id
        self.expire()
        if self.session.get(name):
            self.refused.append(name)
            if name in self.vanishing:
                # It expires just after BigQuery refused the upload.
                self.vanishing.discard(name)
                self.session.pop(name)
            raise Conflict(f"Already Exists: Table {CATALOG}:{SESSION}.{name}")
        if name in self.raced:
            # Another upload of the same table finishes while this one's job runs.
            self.raced.discard(name)
            self.held(name, len(frame), timedelta(days=1))
            self.refused.append(name)

            def duplicate() -> None:
                raise Conflict(
                    f"Already Exists: Table {CATALOG}:{SESSION}.{name}",
                    errors=[{"reason": "duplicate"}],
                )

            return SimpleNamespace(result=duplicate)
        self.held(name, len(frame), timedelta(days=1))
        self.uploads.append(name)
        return SimpleNamespace(result=lambda: None)


def submitted_sql(client: LegClient) -> list[str]:
    return [job.query for job in client.jobs.values()]


def _memtable_counts(resource: WarehouseResource) -> Any:
    """A function that builds two in-memory tables of one content and one of another, and
    counts each against a source table."""
    source = reference(resource.backend, "source", {"k": "int64"}, "bronze")
    keys = ibis.memtable({"k": [1, 2]})
    again = ibis.memtable({"k": [1, 2]})
    other = ibis.memtable({"k": [3]})
    first = resource.execute(source.join(keys, "k").count())
    second = resource.execute(source.join(again, "k").count())
    third = resource.execute(source.join(other, "k").count())
    return first, second, third


def test_unnamed_memtables_of_one_content_replay_as_the_same_query(monkeypatch):
    """``ibis.memtable`` without a name gets a random one; under a journal it is named after its
    content, so a function that builds the same data in every leg asks for the same query. A
    later leg finds the table an earlier leg uploaded in the session dataset, which outlives a
    connection, and uses it as it is: the name is its content."""
    client = MemtableClient(lambda sql: pa.table({"x": pa.array([3], pa.int64())}))
    resource = warehouse(monkeypatch, ibis_backend(client))

    budget = LegBudget(client.clock() + 0.5, client.clock)
    leg = Journal(KEY, None, budget)
    with resource.journaled(leg), pytest.raises(LegEnded):
        _memtable_counts(resource)
    names = set(re.findall(r"ibis_pandas_memtable_[a-z0-9]{26}", "\n".join(submitted_sql(client))))
    assert len(names) == 1 and client.uploads == [next(iter(names))]

    # The next leg is a new invocation: a resource and a connection of its own.
    resource = warehouse(monkeypatch, ibis_backend(client))
    replay = Journal(KEY, json.loads(json.dumps(leg.state)))
    with resource.journaled(replay):
        assert _memtable_counts(resource) == (3, 3, 3)
    assert replay.failure is None, "the memtables' random names did not change the queries"
    assert len(client.submitted) == 3, "the first query is adopted, the others submitted once"
    by_content = re.findall(r"ibis_pandas_memtable_[a-z0-9]{26}", "\n".join(submitted_sql(client)))
    assert len(set(by_content)) == 2, "one name per content, in every leg"
    assert client.refused == [client.uploads[0]], "the second leg found the first leg's table"
    assert len(client.uploads) == 2, "each content is uploaded once"


def _tagged(resource: WarehouseResource) -> Any:
    """A function whose query Ibis's BigQuery compiler gives an alias of a random name: the
    elements of an array in ``contains``."""
    source = reference(resource.backend, "source", {"tags": "array<string>"}, "bronze")
    return resource.execute(source.filter(source.tags.contains("a")).count())


def test_names_ibis_generates_at_random_do_not_change_a_fingerprint(monkeypatch):
    """Ibis names the aliases it introduces with a random uuid4, anew in every compilation; the
    fingerprint numbers them, and keeps a content-named in-memory table's name, its content."""
    backend = ibis_backend(LegClient())
    source = reference(backend, "source", {"tags": "array<string>"}, "bronze")
    expression = source.filter(source.tags.contains("a") & source.tags.contains("b")).count()
    compiled = [_resource._compile(backend, expression, None) for _ in range(2)]
    assert compiled[0] != compiled[1], "Ibis compiles the aliases with new names each time"
    stable = _resource._stable_sql(backend, expression)
    assert stable == _resource._stable_sql(backend, expression)
    assert "ibis_bq_arr_contains_0" in stable and "ibis_bq_arr_contains_1" in stable

    resource = warehouse(monkeypatch, backend)
    keyed = []
    for k in (1, 2):
        keys = ibis.memtable({"k": [k]})
        keyed.append(
            resource._stable_memtables(source.semi_join(keys, source.tags.length() == keys.k))
        )
    names = [
        re.findall(r"ibis_pandas_memtable_[a-z0-9]{26}", _resource._stable_sql(backend, e))
        for e in keyed
    ]
    assert all(len(found) == 1 for found in names) and names[0] != names[1], "content names stay"


def test_a_literal_that_looks_like_a_generated_name_keeps_its_value_in_a_fingerprint():
    """Only identifiers are numbered: two queries that differ in such a literal alone keep
    different fingerprints, so neither replays the other's call."""
    backend = ibis_backend(LegClient())
    source = reference(backend, "source", {"tags": "array<string>"}, "bronze")
    literals = (
        "ibis_bq_arr_contains_aaaaaaaaaaaaaaaaaaaaaaaaaa",
        "ibis_bq_arr_contains_bbbbbbbbbbbbbbbbbbbbbbbbbb",
    )
    stable = [
        _resource._stable_sql(backend, source.filter(source.tags.contains(value)).count())
        for value in literals
    ]
    assert stable[0] != stable[1]
    assert all(value in sql for value, sql in zip(literals, stable, strict=True))
    assert all("ibis_bq_arr_contains_0" in sql for sql in stable), "the alias is still numbered"


_DROPPED_COLUMNS = textwrap.dedent(
    """
    import json

    import ibis
    from ibis.backends.bigquery import Backend
    from segmentstream.warehouse import _resource


    class Compiled:
        compiler = Backend.compiler
        dialect = Backend.compiler.dialect


    source = ibis.table({f"c{i}": "int64" for i in range(20)}, name="source")
    expression = source.drop("c1", "c2", "c3", "c4", "c5")
    raw = ibis.to_sql(expression, dialect="bigquery")
    print(json.dumps([raw, _resource._stable_sql(Compiled, expression)]))
    """
)


def test_the_columns_drop_removes_keep_a_fingerprint_in_another_process():
    """Ibis keeps the columns ``drop`` removes in a frozenset, which a process iterates in the
    order its string hashing gives, so a later leg, another process, writes ``* EXCEPT (...)``
    in another order. The fingerprint orders them by name, so the leg asks for the same call
    (#2547)."""
    compiled = [
        json.loads(
            subprocess.run(
                [sys.executable, "-c", _DROPPED_COLUMNS],
                env={**os.environ, "PYTHONHASHSEED": str(seed)},
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        )
        for seed in range(6)
    ]
    assert len({raw for raw, _ in compiled}) > 1, "processes write the columns in other orders"
    assert len({stable for _, stable in compiled}) == 1
    assert "EXCEPT (`c1`, `c2`, `c3`, `c4`, `c5`)" in " ".join(compiled[0][1].split())


def test_a_star_exclusion_is_ordered_by_each_column_as_written():
    """Excluded columns are ordered by their text, quotes included, so any order of the same
    columns gives the same fingerprint."""
    import sqlglot

    orders = ("SELECT * EXCEPT (`b x`, a, c) FROM t", "SELECT * EXCEPT (c, a, `b x`) FROM t")
    ordered = {
        _resource._ordered_exclusions(sqlglot.parse_one(sql, read="bigquery")).sql("bigquery")
        for sql in orders
    }
    assert ordered == {"SELECT * EXCEPT (`b x`, a, c) FROM t"}


def test_a_query_with_random_ibis_aliases_replays_in_a_later_leg(monkeypatch):
    """A later leg compiles the function's query again, with new random alias names, and still
    asks for the call the first leg made (#2547)."""
    client = LegClient(lambda sql: pa.table({"x": pa.array([3], pa.int64())}))
    resource = warehouse(monkeypatch, ibis_backend(client))
    leg = Journal(KEY, None, LegBudget(client.clock() + 0.5, client.clock))
    with resource.journaled(leg), pytest.raises(LegEnded):
        _tagged(resource)

    resource = warehouse(monkeypatch, ibis_backend(client))
    replay = Journal(KEY, json.loads(json.dumps(leg.state)))
    with resource.journaled(replay):
        assert _tagged(resource) == 3
    assert replay.failure is None
    assert len(client.submitted) == 1, "the later leg adopts the first leg's query"


def test_a_content_named_memtable_another_run_uploaded_is_used_as_it_is(monkeypatch):
    """The session dataset outlives the connection and the run: a later run that builds the same
    data finds its table there, BigQuery refuses the second ``WRITE_EMPTY`` upload, and the step
    uses the table as it is. The same holds when another step's upload of it finishes while this
    one's runs."""
    client = MemtableClient(lambda sql: pa.table({"x": pa.array([3], pa.int64())}))
    first = warehouse(monkeypatch, ibis_backend(client))
    with first.journaled(Journal(KEY)):
        assert _memtable_counts(first) == (3, 3, 3)
    assert len(client.uploads) == 2 and client.refused == []

    later = warehouse(monkeypatch, ibis_backend(client))
    with later.journaled(Journal("run-2\0gold/revenue\0attempt-1")) as journal:
        assert _memtable_counts(later) == (3, 3, 3)
    assert journal.failure is None
    assert sorted(client.refused) == sorted(client.uploads), "both found, neither uploaded again"

    # Two steps upload one content at the same moment: the other's job finishes first.
    raced = MemtableClient(lambda sql: pa.table({"x": pa.array([3], pa.int64())}))
    resource = warehouse(monkeypatch, ibis_backend(raced))
    source = reference(resource.backend, "source", {"k": "int64"}, "bronze")
    keys = ibis.memtable({"k": [7]})
    with resource.journaled(Journal(KEY)):
        stable = resource._stable_memtables(source.join(keys, "k"))
        (node,) = stable.op().find(ops.InMemoryTable)
        raced.raced.add(node.name)
        assert resource.execute(source.join(keys, "k").count()) == 3
    assert raced.refused == [node.name] and raced.uploads == []
    assert raced.extended == [node.name], "the table the other step uploaded is kept a day"


def _three_counts(resource: WarehouseResource) -> tuple[Any, ...]:
    """A function that counts against one in-memory table three times, a query a second."""
    source = reference(resource.backend, "source", {"k": "int64"}, "bronze")
    keys = ibis.memtable({"k": [1, 2]})
    return tuple(resource.execute(source.join(keys, "k").count()) for _ in range(3))


def _uploaded_once(monkeypatch: pytest.MonkeyPatch, client: MemtableClient) -> str:
    """Runs the function once, in a run of its own, and names the table it uploaded."""
    resource = warehouse(monkeypatch, ibis_backend(client))
    with resource.journaled(Journal("run-0\0gold/revenue\0attempt-1")):
        assert _three_counts(resource) == (3, 3, 3)
    (name,) = client.uploads
    return name


def test_a_memtable_another_run_left_at_the_edge_of_its_expiry_is_kept_for_the_leg(monkeypatch):
    """An earlier run's table expires a second and a half from now: a later run that finds it
    pushes its expiry a day ahead, so its queries a second and two seconds later still read it,
    and none fails with BigQuery's ``notFound``."""
    client = MemtableClient(lambda sql: pa.table({"x": pa.array([3], pa.int64())}))
    name = _uploaded_once(monkeypatch, client)
    client.expiries[name] = client.wall() + timedelta(seconds=1.5)

    resource = warehouse(monkeypatch, ibis_backend(client))
    with resource.journaled(Journal(KEY)) as journal:
        assert _three_counts(resource) == (3, 3, 3)
    assert journal.failure is None
    assert client.refused == [name] and client.extended == [name]
    assert client.expiries[name] >= client.wall() + timedelta(hours=23)


def test_a_memtable_that_expires_between_the_refusal_and_its_kept_expiry_is_uploaded_again(
    monkeypatch,
):
    """BigQuery refuses the upload because an earlier run's table holds the content, and the
    table expires just after: pushing its expiry finds it gone, and the leg uploads it again."""
    client = MemtableClient(lambda sql: pa.table({"x": pa.array([3], pa.int64())}))
    name = _uploaded_once(monkeypatch, client)
    client.vanishing.add(name)

    resource = warehouse(monkeypatch, ibis_backend(client))
    with resource.journaled(Journal(KEY)) as journal:
        assert _three_counts(resource) == (3, 3, 3)
    assert journal.failure is None
    assert client.refused == [name] and client.uploads == [name, name]
    assert name in client.session


def test_a_content_named_memtable_that_expired_between_legs_is_uploaded_again(monkeypatch):
    """BigQuery expires a session table about a day after its upload. A later leg that needs it
    again, on a new connection or on the same warm one, uploads it again rather than trusting
    an upload an earlier leg made."""
    for warm in (False, True):
        client = MemtableClient(lambda sql: pa.table({"x": pa.array([3], pa.int64())}))
        resource = warehouse(monkeypatch, ibis_backend(client))
        leg = Journal(KEY, None, LegBudget(client.clock() + 0.5, client.clock))
        with resource.journaled(leg), pytest.raises(LegEnded):
            _memtable_counts(resource)
        client.session.clear()  # expired while the first query ran
        client.clock.now += 0.5  # which still finishes: its job read the table when it began

        if not warm:
            resource = warehouse(monkeypatch, ibis_backend(client))
        replay = Journal(KEY, json.loads(json.dumps(leg.state)))
        with resource.journaled(replay):
            assert _memtable_counts(resource) == (3, 3, 3), f"warm={warm}"
        assert replay.failure is None
        assert len(client.uploads) == 3 and client.refused == [], f"warm={warm}"


def test_an_unjournaled_memtable_is_uploaded_as_ibis_uploads_it(monkeypatch):
    """Without a journal nothing changes: Ibis names every in-memory table at random and
    uploads each once per connection."""
    client = MemtableClient(lambda sql: pa.table({"x": pa.array([3], pa.int64())}))
    resource = warehouse(monkeypatch, ibis_backend(client))
    source = reference(resource.backend, "source", {"k": "int64"}, "bronze")
    for _ in range(2):
        resource.execute(source.join(ibis.memtable({"k": [1, 2]}), "k").count())
    assert len(client.uploads) == 2 and len(set(client.uploads)) == 2 and client.refused == []


def test_a_journaled_execute_without_a_location_or_default_dataset_runs_as_it_does_unjournaled(
    monkeypatch,
):
    """With no location configured and no default dataset, BigQuery chooses where the query
    runs, as for Ibis; the journal keeps its choice for the attempt's later jobs and lookups."""

    class Choosing(LegClient):
        """BigQuery choosing a query's location when none is given, and without the default
        dataset to read one from."""

        def query(self, sql: str, *, location: str | None = None, **options: Any) -> Any:
            return super().query(sql, location=location or "US", **options)

        def get_dataset(self, name: str) -> Any:
            raise NotFound(f"Not found: Dataset {name}")

    client = Choosing(lambda sql: pa.table({"x": pa.array([7], pa.int64())}))
    backend = LegBackend(client)
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda configuration: backend)
    resource = WarehouseResource(engine="bigquery", catalog=CATALOG, default_namespace="gold")
    source = reference(backend, "source", {"v": "int64"}, "bronze")
    leg = Journal(KEY, None, LegBudget(client.clock() + 0.5, client.clock))
    with resource.journaled(leg), pytest.raises(LegEnded):
        resource.execute(source.v.sum())
    assert leg.state["location"] == "US" and leg.running is not None
    assert leg.running.location == "US"
    with resource.journaled(Journal(KEY, json.loads(json.dumps(leg.state)))):
        assert resource.execute(source.v.sum()) == 7
    assert client.requests.count(("get_job", leg.job_id(0))) == 1


def test_a_leg_pushes_the_expiry_of_the_tables_its_journal_still_needs(monkeypatch):
    def function(resource: WarehouseResource, backend: Any) -> ir.Table:
        events = reference(backend, "events", {"day": "date", "v": "string"}, "bronze")
        return resource.materialize_scratch(events.filter(events.v != ""))

    legs = step(monkeypatch, function=function, write=write_days)
    updates: list[tuple[str, Any]] = []
    legs.client.update_table = lambda table, fields, **_: updates.append(  # type: ignore[attr-defined]
        (str(table.reference), table.expires, tuple(fields))
    )
    legs.leg(2.5)  # 0 scratch, 1 staging, 2 the target's metadata, 3 the merge, cut mid-wait
    before = datetime.now(UTC)
    legs.resource.extend_journal_tables(legs.legs[0].journal)
    expiries = {name.rsplit(".", 1)[1].split("_")[2]: expires for name, expires, _ in updates}
    assert set(expiries) == {"scratch", "revenue"} and {f for *_, f in updates} == {("expires",)}
    assert (
        timedelta(days=6, hours=23) < expiries["scratch"] - before <= timedelta(days=7, seconds=5)
    )
    assert timedelta(hours=23) < expiries["revenue"] - before <= timedelta(days=1, seconds=5)
    updates.clear()
    assert not legs.leg(None).ended
    legs.resource.extend_journal_tables(legs.legs[1].journal)
    assert updates == [], "a finished journal needs no table"


def test_a_journal_job_bigquery_failed_for_a_rate_limit_is_a_retryable_failure(monkeypatch):
    """Journal jobs are submitted with the client's own job retry off, since a named job cannot
    be retried under another id: a job BigQuery ends with ``rateLimitExceeded`` fails its call,
    and the attempt, retryably; so does the same failure answered from the journal."""
    from google.api_core.exceptions import Forbidden

    whole = step(monkeypatch)
    options_seen: list[dict[str, Any]] = []
    submit = whole.client.query

    def query(sql: str, **options: Any) -> Any:
        options_seen.append(options)
        return submit(sql, **options)

    whole.client.query = query  # type: ignore[method-assign]
    total = Journal(KEY).job_id(11)
    rate_limited = Forbidden(
        "Exceeded rate limits: too many concurrent queries for this project",
        errors=[{"reason": "jobRateLimitExceeded"}],
    )
    whole.client.failures[total] = rate_limited
    with pytest.raises(WarehouseMaterializationError) as raised:
        whole.run(None)
    assert raised.value.transient, "retried under the asset's policy"
    replay = Journal(KEY, json.loads(json.dumps(whole.legs[0].journal.state)))
    with whole.resource.journaled(replay), pytest.raises(WarehouseMaterializationError) as again:
        model(whole.resource, whole.backend)
    assert again.value.transient
    named = [options for options in options_seen if options.get("job_id")]
    assert named and all(options.get("job_retry", "unset") is None for options in named), (
        "every journal job is submitted with the client's job retry off"
    )


# ---- a failed request is not a failed job ----------------------------------------------------


def unavailable(what: str = "polling") -> ServiceUnavailable:
    return ServiceUnavailable(f"Backend error while {what}", errors=[{"reason": "backendError"}])


def status_of(journal: Journal, number: int) -> str:
    """How the journal's state records call ``number``: running, done or failed."""
    return ["running", "done", "failed"][journal.state["calls"][number][2]]


def test_a_job_whose_polling_fails_while_it_runs_is_looked_up_and_waited_on(monkeypatch):
    """The request that polls the total's job fails while the job runs on: the job is looked
    up by its id and waited on again, so the step succeeds with every job submitted once."""
    legs = step(monkeypatch)
    total = Journal(KEY).job_id(11)
    legs.client.durations[total] = 5.0
    legs.client.poll_failures[total] = [unavailable()]
    legs.run(None)
    assert legs.client.submitted.count(total) == 1 and len(legs.client.submitted) == CALLS
    assert ("get_job", total) in legs.client.requests
    assert status_of(legs.legs[0].journal, 11) == "done"


def test_a_running_job_looked_up_after_a_failed_poll_is_waited_on_within_the_budget(monkeypatch):
    """The lookup finds the commit still running: it is waited on until the budget ends the
    leg, and the next leg adopts it, never reporting it ended while it runs."""
    legs = step(monkeypatch)
    legs.client.durations["attempt1_m0"] = 5.0
    legs.client.poll_failures["attempt1_m0"] = [unavailable()]
    legs.run(13.5, None)
    assert [leg.ended for leg in legs.legs] == [True, False]
    assert legs.client.submitted.count("attempt1_m0") == 1
    assert "attempt1_m0" not in legs.legs[0].jobs.ends
    assert legs.legs[1].jobs.ends == ["attempt1_m0"] and legs.legs[1].jobs.unknown == []


@pytest.mark.parametrize("call", [11, 12], ids=["query", "commit"])
def test_an_adopted_job_bigquery_does_not_have_is_submitted_under_its_recorded_id(
    monkeypatch, call
):
    """A leg ends while the call's job runs, and the next leg's lookup finds no job under its
    id: the job is submitted under that id, once, in its recorded location, and waited on."""
    legs = step(monkeypatch)
    job_id = Journal(KEY).job_id(11) if call == 11 else "attempt1_m0"
    legs.client.durations[job_id] = 5.0
    legs.leg(call + 0.5)
    assert legs.legs[0].ended and status_of(legs.legs[0].journal, call) == "running"
    [where] = [location for location, name in legs.client.jobs if name == job_id]
    del legs.client.jobs[(where, job_id)]
    second = legs.leg(None)
    assert not second.ended
    adopted = [request for request in legs.client.after(second.mark) if request[1] == job_id]
    assert adopted[:3] == [("get_job", job_id), ("submit", job_id), ("wait", job_id)], adopted
    assert legs.client.submitted.count(job_id) == 2, "once per leg that found none"
    assert (where, job_id) in legs.client.jobs
    assert status_of(second.journal, call) == "done" and legs.client.target is not None
    assert len(legs.client.submitted) == CALLS + 1


def refused(what: str = "looking it up") -> Forbidden:
    """A request about a job BigQuery turns down for good: the caller may not read the job."""
    return Forbidden(f"Access Denied while {what}", errors=[{"reason": "accessDenied"}])


@pytest.mark.parametrize("call", [11, 12], ids=["query", "commit"])
def test_a_job_whose_state_cannot_be_read_fails_the_attempt_retryably_and_is_not_ended(
    monkeypatch, call
):
    """The poll fails, then the lookup is refused for good: the job's end is unknown. The call
    fails, and the attempt retryably, but the journal records no failure of the job, the
    publication never hears its commit ended, and no later call is made, even if the function
    caught the error."""
    legs = step(monkeypatch)
    job_id = Journal(KEY).job_id(call) if call == 11 else "attempt1_m0"
    legs.client.durations[job_id] = 5.0
    legs.client.poll_failures[job_id] = [unavailable()]
    legs.client.lookup_failures[job_id] = [refused()]
    with pytest.raises(WarehouseMaterializationError) as raised:
        legs.leg(None)
    journal = legs.legs[0].journal
    assert raised.value.transient and journal.failure is not None and journal.failure.transient
    assert isinstance(raised.value.__cause__, Forbidden), "the lookup's failure"
    assert isinstance(raised.value.__cause__.__cause__, ServiceUnavailable), "the poll's"
    assert status_of(journal, call) == "running", "its end is unknown, not a failure"
    assert len(journal.state["calls"]) == call + 1
    assert legs.legs[0].jobs.unknown == (["attempt1_m0"] if call == 12 else [])
    with legs.resource.journaled(journal), pytest.raises(WarehouseMaterializationError) as again:
        legs.resource.execute(ibis.literal(1))
    assert again.value.transient and len(journal.state["calls"]) == call + 1


@pytest.mark.parametrize("call", [11, 12], ids=["query", "commit"])
def test_a_job_bigquery_cannot_tell_about_for_a_moment_is_asked_again_and_waited_on(
    monkeypatch, call
):
    """The poll fails, and so do the next lookups, each for a passing reason: none of it is
    the job's end. The job is asked about again, paced on the worker's clock, inside the leg's
    budget, until BigQuery answers; then it is waited on, and the step ends with every job
    submitted once."""
    legs = step(monkeypatch)
    job_id = Journal(KEY).job_id(call) if call == 11 else "attempt1_m0"
    legs.client.durations[job_id] = 5.0
    legs.client.poll_failures[job_id] = [unavailable()]
    legs.client.lookup_failures[job_id] = [unavailable("looking it up")] * 3
    started = legs.client.clock()
    leg = legs.leg(120.0)
    assert not leg.ended and legs.client.target is not None
    assert legs.client.submitted.count(job_id) == 1 and len(legs.client.submitted) == CALLS
    assert legs.client.requests.count(("get_job", job_id)) == 4, "asked until it answered"
    assert legs.client.clock() < started + 120.0
    lookups = [rpc for rpc in legs.client.rpcs if rpc[1] == job_id]
    assert lookups and all(
        retry is None and timeout is not None for _, _, retry, timeout in lookups
    )
    assert status_of(leg.journal, call) == "done"
    assert leg.jobs.unknown == [] and (call != 12 or leg.jobs.ends == ["attempt1_m0"])


@pytest.mark.parametrize("call", [11, 12], ids=["query", "commit"])
def test_a_wait_bigquery_cannot_be_reached_about_ends_the_leg_at_its_budget(monkeypatch, call):
    """BigQuery answers every request about the running job with a 503 for longer than the leg
    has. The client's own retry would wait that out for ten minutes; the wait, its lookups and
    every retry of them end inside the leg's budget, and the leg ends as for a job still
    running, its call running and its commit not reported ended. The next leg, once BigQuery
    answers again, adopts the job under its id and learns its end; it was submitted once."""
    legs = step(monkeypatch)
    job_id = Journal(KEY).job_id(call) if call == 11 else "attempt1_m0"
    legs.client.durations[job_id] = 200.0
    original = legs.client.query

    def outage_once_submitted(sql: str, **options: Any) -> Any:
        job = original(sql, **options)
        if options.get("job_id") == job_id:
            legs.client.unreachable_until = legs.client.clock() + 150.0
        return job

    legs.client.query = outage_once_submitted  # type: ignore[method-assign]
    started = legs.client.clock()
    first = legs.leg(60.0)
    assert first.ended and status_of(first.journal, call) == "running"
    assert legs.client.clock() <= started + 60.0 + 1e-9, "the wait never passed the budget"
    assert ("get_job", job_id) in legs.client.requests, "it was asked about again"
    assert first.jobs.unknown == (["attempt1_m0"] if call == 12 else [])
    legs.client.clock.now = legs.client.unreachable_until or 0.0
    second = legs.leg(None)
    assert not second.ended and legs.client.target is not None
    assert legs.client.submitted.count(job_id) == 1 and len(legs.client.submitted) == CALLS
    assert status_of(second.journal, call) == "done"
    assert second.jobs.unknown == []


def test_a_wait_whose_credentials_segmentstream_will_not_issue_ends_the_leg_at_its_budget(
    monkeypatch,
):
    """The live failure: while a promotion of the workspace's deployment was pending,
    SegmentStream refused, retryably, to issue the Google token a poll of the running job
    needed, and the wait took the refresh's failure for the job's unknown end, failing the
    attempt. Now that failure passes like any other: the job is asked about again until the
    leg's budget is spent, the leg ends as for a job still running, and the next leg, its token
    issued again, learns the job's end; nothing was submitted twice."""
    from test_warehouse_errors import answered, deployed_refresh_failure

    refusal = deployed_refresh_failure(
        monkeypatch, answered(503, "runtime_credentials_unavailable")
    )
    monkeypatch.undo()
    legs = step(monkeypatch)
    total = Journal(KEY).job_id(11)
    legs.client.durations[total] = 120.0
    legs.client.poll_failures[total] = [refusal]
    legs.client.lookup_failures[total] = [refusal] * 100
    started = legs.client.clock()
    first = legs.leg(11.5 + 30.0)
    assert first.ended and status_of(first.journal, 11) == "running", "not the job's end"
    assert first.journal.failure is None
    assert legs.client.clock() <= started + 41.5 + 1e-9
    legs.client.lookup_failures[total] = []
    second = legs.leg(None)
    assert not second.ended and status_of(second.journal, 11) == "done"
    assert legs.client.submitted.count(total) == 1 and len(legs.client.submitted) == CALLS


def test_a_job_a_later_leg_cannot_look_up_is_not_recorded_ended(monkeypatch):
    legs = step(monkeypatch)
    legs.client.durations["attempt1_m0"] = 5.0
    legs.leg(13.5)
    legs.client.lookup_failures["attempt1_m0"] = [refused()]
    with pytest.raises(WarehouseMaterializationError) as raised:
        legs.leg(None)
    assert raised.value.transient
    assert status_of(legs.legs[1].journal, 12) == "running"
    assert legs.legs[1].jobs.unknown == ["attempt1_m0"], "the seat waits for its lease"
    assert legs.client.submitted.count("attempt1_m0") == 1


def test_a_later_leg_that_cannot_look_up_its_job_for_a_moment_asks_again(monkeypatch):
    legs = step(monkeypatch)
    legs.client.durations["attempt1_m0"] = 5.0
    legs.leg(13.5)
    legs.client.lookup_failures["attempt1_m0"] = [unavailable("looking it up")] * 2
    second = legs.leg(None)
    assert not second.ended and status_of(second.journal, 12) == "done"
    assert second.jobs.unknown == [] and second.jobs.ends == ["attempt1_m0"]
    assert legs.client.submitted.count("attempt1_m0") == 1


def test_an_unanswered_submission_is_reconciled_under_its_id_and_a_refused_one_ends(monkeypatch):
    """A submission answered by a 503 with no job under its id yet may still be on its way, or
    never have arrived: it is reconciled under its id, as a later leg would, and submitted again
    under it, where BigQuery refuses a second job under one id. One BigQuery refused (a 400)
    with no job under its id ran nothing: the call is a failed one, recorded so, and the
    publication hears its commit ended."""
    unanswered = step(monkeypatch)
    unanswered.client.refusals["attempt1_m0"] = unavailable("submitting")
    leg = unanswered.leg(None)
    assert not leg.ended and unanswered.client.target is not None
    submissions = [r for r in unanswered.client.requests if r == ("submit", "attempt1_m0")]
    assert len(submissions) == 2, "submitted again under its own id"
    assert unanswered.client.submitted.count("attempt1_m0") == 1, "one job runs under it"
    assert status_of(leg.journal, 12) == "done" and leg.jobs.unknown == []

    refused_ = step(monkeypatch)
    refused_.client.refusals["attempt1_m0"] = BadRequest("Invalid table name")
    with pytest.raises(WarehouseMaterializationError) as raised:
        refused_.leg(None)
    assert not raised.value.transient
    assert status_of(refused_.legs[0].journal, 12) == "failed"
    assert refused_.legs[0].jobs.unknown == []


def test_an_unanswered_submission_whose_lookup_is_refused_leaves_its_end_unknown(monkeypatch):
    legs = step(monkeypatch)
    legs.client.refusals["attempt1_m0"] = unavailable("submitting")
    legs.client.lookup_failures["attempt1_m0"] = [unavailable("looking it up"), refused()]
    with pytest.raises(WarehouseMaterializationError) as raised:
        legs.leg(None)
    assert raised.value.transient
    assert status_of(legs.legs[0].journal, 12) == "running"
    assert legs.legs[0].jobs.unknown == ["attempt1_m0"]


def test_a_job_bigquery_says_failed_is_recorded_failed_and_reported_ended(monkeypatch):
    legs = step(monkeypatch)
    legs.client.failures["attempt1_m0"] = BadRequest("Syntax error: Unexpected end of script")
    with pytest.raises(WarehouseMaterializationError):
        legs.leg(None)
    assert status_of(legs.legs[0].journal, 12) == "failed"
    assert legs.legs[0].jobs.ends == ["attempt1_m0"]


def test_a_call_that_failed_before_its_job_was_submitted_fails_the_same_in_a_later_leg():
    """A query fails while it is prepared, before any job exists, and the function catches the
    failure and asks again, successfully. A later leg must raise the first failure again: made
    afresh, the first call could succeed, and the function would take another branch than the
    one its later calls came from."""
    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))

    def ask(journal: Journal, *, broken: bool = False) -> str:
        def statement() -> str:
            if broken:
                raise unavailable("preparing the query")
            return "SELECT total"

        return journal.call_job(
            client,
            QUERY,
            "SELECT total",
            statement=statement,
            location=lambda: "EU",
            complete=lambda job, rows: (None, "live"),
            answer=lambda recorded, job: "replayed",
        )

    first = Journal(KEY)
    with pytest.raises(ServiceUnavailable):
        ask(first, broken=True)
    assert ask(first) == "live"
    assert [status_of(first, number) for number in (0, 1)] == ["failed", "done"]
    assert first.failure is None, "a failure the function may catch, as without a journal"
    from segmentstream.engine.runner import encoded_json

    encoded_json(first.state)  # what the engine carries: it survives a JSON round trip

    second = Journal(KEY, json.loads(json.dumps(first.state)))
    with pytest.raises(ServiceUnavailable, match="preparing the query"):
        ask(second)  # not broken now, and still the failure the first leg met
    assert ask(second) == "replayed"
    second.ensure_consumed()
    assert second.failure is None and len(client.submitted) == 1


def _failing_once(monkeypatch: pytest.MonkeyPatch, error: BaseException) -> None:
    """Makes the next compilation of a journaled call's SQL fail, before the call has an entry."""
    real, pending = _resource._stable_sql, [error]

    def stable_sql(*args: Any, **kwargs: Any) -> str:
        if pending:
            raise pending.pop()
        return real(*args, **kwargs)

    monkeypatch.setattr(_resource, "_stable_sql", stable_sql)


@pytest.mark.parametrize(
    "error", [unavailable("compiling"), MemoryError("no room"), TypeError("no such operation")]
)
def test_a_call_that_failed_before_it_had_an_entry_fails_the_same_in_a_later_leg(
    monkeypatch, error
):
    """A query fails before it reaches the journal (its SQL does not compile, memory runs
    out), the function catches that and asks again. A function may do so, as it can without a
    journal, so the attempt does not fail; and a later leg raises the same failure at the same
    call, without trying, so the function goes the way it went."""
    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))
    resource = warehouse(monkeypatch, LegBackend(client))
    source = reference(resource.backend, "source", {"v": "int64"}, "bronze")

    def function() -> tuple[str, Any]:
        try:
            resource.execute(source.v.sum())
        except WarehouseMaterializationError as caught:
            return f"{type(caught).__name__}:{caught.transient}:{caught}", resource.execute(
                source.v.sum()
            )
        raise AssertionError("the first query was expected to fail")

    first = Journal(KEY)
    _failing_once(monkeypatch, error)
    with resource.journaled(first):
        seen = function()
    assert first.failure is None, "the function caught it, as it may"
    assert [status_of(first, number) for number in (0, 1)] == ["failed", "done"]
    assert seen[1] == 3 and len(client.submitted) == 1

    from segmentstream.engine.runner import encoded_json

    encoded_json(first.state)  # what the engine carries: it survives a JSON round trip
    second = Journal(KEY, json.loads(json.dumps(first.state)))
    with resource.journaled(second):
        assert function() == seen, "the same failure, then the same answer"
    second.ensure_consumed()
    assert second.failure is None and len(client.submitted) == 1


def test_a_scratch_table_whose_validation_failed_fails_the_same_in_a_later_leg(monkeypatch):
    """Validating a scratch expression compiles it, before the call has an entry: its failure
    is the call's, recorded and raised again, with the whole message a function may read."""
    from segmentstream.authoring import _execution

    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))
    resource = warehouse(monkeypatch, LegBackend(client))
    source = reference(resource.backend, "source", {"v": "int64"}, "bronze")
    real, pending = _execution.ibis.to_sql, [MemoryError("x" * 1_001 + "TAIL")]

    def to_sql(*args: Any, **kwargs: Any) -> Any:
        if pending:
            raise pending.pop()
        return real(*args, **kwargs)

    def function() -> tuple[bool, ir.Table]:
        try:
            resource.materialize_scratch(source)
        except WarehouseMaterializationError as caught:
            return str(caught).endswith("TAIL"), resource.materialize_scratch(source)
        raise AssertionError("the first scratch table was expected to fail")

    monkeypatch.setattr(_execution.ibis, "to_sql", to_sql)
    first = Journal(KEY)
    with resource.journaled(first):
        tail, table = function()
    assert tail and first.failure is None
    assert [status_of(first, number) for number in (0, 1)] == ["failed", "done"]
    second = Journal(KEY, json.loads(json.dumps(first.state)))
    with resource.journaled(second):
        again, same = function()
    assert again and same.op().name == table.op().name
    second.ensure_consumed()
    assert second.failure is None and len(client.submitted) == 1


def test_a_failure_too_long_to_keep_fails_the_attempt_even_when_caught(monkeypatch):
    """A warehouse error's message is what a function reads, so the journal keeps it whole or
    not at all: one too long to keep cannot be raised again as it was, and fails the attempt."""
    from segmentstream.warehouse._journal import _VISIBLE_MESSAGE_LIMIT

    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))
    resource = warehouse(monkeypatch, LegBackend(client))
    source = reference(resource.backend, "source", {"v": "int64"}, "bronze")
    _failing_once(monkeypatch, WarehouseMaterializationError("x" * (_VISIBLE_MESSAGE_LIMIT + 1)))
    journal = Journal(KEY)
    with resource.journaled(journal):
        with pytest.raises(WarehouseMaterializationError) as raised:
            resource.execute(source.v.sum())
        with pytest.raises(WarehouseMaterializationError):
            resource.execute(source.v.sum())
    assert journal.failure is raised.value and journal.state["calls"] == []


def test_a_table_lookup_that_failed_fails_the_same_in_a_later_leg(monkeypatch):
    """A function looks a table up, the lookup fails and the function falls back. A later leg
    raises the same failure without asking again, even though the lookup would now succeed;
    a lookup that succeeded and fails only in a later leg fails the attempt."""
    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))
    backend = LegBackend(client)
    resource = warehouse(monkeypatch, backend)
    source = reference(backend, "source", {"v": "int64"}, "bronze")
    pending: list[BaseException] = [unavailable("looking the table up")]
    asked: list[str] = []

    def table(name: str, **kwargs: Any) -> Any:
        asked.append(name)
        if name == "optional" and pending:
            raise pending.pop()
        return source

    monkeypatch.setattr(backend, "table", table)

    def function() -> tuple[str, Any]:
        try:
            resource.table(name="optional", namespace="bronze")
            chosen = "found"
        except WarehouseMaterializationError as caught:
            chosen = f"fallback:{caught.transient}:{caught}"
        return chosen, resource.execute(resource.table(name="source", namespace="bronze").v.sum())

    first = Journal(KEY)
    with resource.journaled(first):
        seen = function()
    assert seen[0].startswith("fallback:True:") and first.failure is None
    assert [entry[0] for entry in first.state["calls"]] == ["p", "p", "q"]
    assert [status_of(first, number) for number in (0, 1, 2)] == ["failed", "done", "done"]

    second = Journal(KEY, json.loads(json.dumps(first.state)))
    del asked[:]
    with resource.journaled(second):
        assert function() == seen
    second.ensure_consumed()
    assert second.failure is None and asked == ["source"], "the failed lookup is not made again"

    third = Journal(KEY, json.loads(json.dumps(first.state)))

    def unreachable(name: str, **kwargs: Any) -> Any:
        raise unavailable("looking it up in a later leg")

    monkeypatch.setattr(backend, "table", unreachable)
    with resource.journaled(third), pytest.raises(WarehouseMaterializationError) as late:
        function()  # the lookup that succeeded before now fails: no earlier leg met that
    assert third.failure is late.value and late.value.transient


def test_a_table_whose_columns_changed_between_legs_fails_the_attempt_retryably(monkeypatch):
    """A later leg looks a table up again and finds other columns than the first leg found.
    The answers of the step's finished queries were read under the first ones, so the attempt
    fails, retryably, whatever the function does; with the same columns it goes on."""
    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))
    backend = LegBackend(client)
    resource = warehouse(monkeypatch, backend)
    shapes = {"now": reference(backend, "source", {"v": "int64"}, "bronze")}
    monkeypatch.setattr(backend, "table", lambda name, **kwargs: shapes["now"])

    def function() -> Any:
        return resource.execute(resource.table(name="source", namespace="bronze").v.max())

    first = Journal(KEY)
    with resource.journaled(first):
        assert function() == 3
    same = Journal(KEY, json.loads(json.dumps(first.state)))
    with resource.journaled(same):
        assert function() == 3
    assert same.failure is None

    shapes["now"] = reference(backend, "source", {"v": "float64"}, "bronze")
    changed = Journal(KEY, json.loads(json.dumps(first.state)))
    with resource.journaled(changed), pytest.raises(WarehouseMaterializationError) as raised:
        function()
    assert "changed its columns" in str(raised.value) and raised.value.transient
    assert changed.failure is raised.value and len(client.submitted) == 1


def test_a_table_with_a_type_ibis_cannot_read_back_still_resumes(monkeypatch):
    """A source has a struct field whose name Ibis writes and cannot parse again. The journal
    keeps a digest of a looked-up table's columns, nothing to read back, so the step's state
    loads in a later leg and the step goes on."""
    import ibis.expr.datatypes as dt

    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))
    backend = LegBackend(client)
    resource = warehouse(monkeypatch, backend)
    odd = ibis.schema({"v": dt.int64, "s": dt.Struct({"a b": dt.int64, "ключ": dt.string})})
    source: ir.Table = ops.DatabaseTable(
        "source",
        schema=odd,
        source=backend,
        namespace=ops.Namespace(catalog=CATALOG, database="bronze"),
    ).to_expr()
    monkeypatch.setattr(backend, "table", lambda name, **kwargs: source)

    def function() -> Any:
        return resource.execute(resource.table(name="source", namespace="bronze").v.max())

    first = Journal(KEY)
    with resource.journaled(first):
        assert function() == 3
    from segmentstream.engine.runner import encoded_json

    encoded_json(first.state)
    second = Journal(KEY, json.loads(json.dumps(first.state)))
    with resource.journaled(second):
        assert function() == 3
    second.ensure_consumed()
    assert second.failure is None and len(client.submitted) == 1


def test_columns_that_read_alike_and_differ_do_not_share_a_digest():
    """The text Ibis writes for a nested type runs field names and types together, so two
    different types can read the same; the digest of a table's columns tells them apart."""
    import ibis.expr.datatypes as dt

    from segmentstream.warehouse._journal import schema_digest

    one = ibis.schema({"s": dt.Struct({"x: struct<y": dt.Struct({"z": dt.int64})})})
    other = ibis.schema({"s": dt.Struct({"x": dt.Struct({"y: struct<z": dt.int64})})})
    assert str(one["s"]) == str(other["s"])
    assert schema_digest(one) != schema_digest(other)
    assert schema_digest(one) == schema_digest(ibis.schema(dict(one.items())))
    wide = {"v": dt.int64, "a": dt.Array(dt.string), "m": dt.Map(dt.string, dt.int64)}
    assert schema_digest(ibis.schema(wide)) != schema_digest(ibis.schema({**wide, "v": dt.float64}))
    assert schema_digest(ibis.schema(wide)) != schema_digest(
        ibis.schema({**wide, "v": dt.Int64(nullable=False)})
    )


def test_a_first_failure_no_later_leg_could_raise_again_fails_the_attempt(monkeypatch):
    """The work of a repeated call fails in the first leg with an error whose class a copy
    would lose. The function may catch it; the attempt fails with it all the same."""
    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))
    backend = LegBackend(client)
    resource = warehouse(monkeypatch, backend)
    source = reference(backend, "events", {"day": "date", "v": "int64"}, "bronze")
    monkeypatch.setattr(backend, "table", lambda name, **kwargs: source)

    class Odd(ValueError):
        pass

    def filtering(*args: Any, **kwargs: Any) -> Any:
        raise Odd("a class a copy would lose")

    monkeypatch.setattr(_resource, "filter_date_partitions", filtering)
    journal = Journal(KEY)
    with resource.journaled(journal):
        with pytest.raises(Odd):
            resource.table_date_partitions(
                name="events",
                namespace="bronze",
                partition_column="day",
                partition_dates=[date(2026, 1, 1)],
            )
        with pytest.raises(WarehouseMaterializationError):
            resource.execute(source.v.max())
    assert journal.failure is not None and "a copy would lose" in str(journal.failure)
    assert client.submitted == []


def test_a_scratch_table_loaded_again_must_have_the_columns_it_was_created_with(monkeypatch):
    """A scratch table whose recorded schema Ibis cannot read back is loaded again in a later
    leg, and only as the table it was: other columns fail the call."""
    import ibis.expr.datatypes as dt

    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))
    backend = LegBackend(client)
    resource = warehouse(monkeypatch, backend)
    address = resource.address(name="_segmentstream_scratch_x", namespace="gold")
    odd = {"v": dt.int64, "s": dt.Struct({"a b": dt.int64})}

    def table_of(schema: dict[str, Any]) -> ir.Table:
        made: ir.Table = ops.DatabaseTable(
            address.name,
            schema=ibis.schema(schema),
            source=backend,
            namespace=ops.Namespace(catalog=CATALOG, database="gold"),
        ).to_expr()
        return made

    journal = Journal(KEY)
    index = journal.schema_index(ibis.schema(odd))
    with pytest.raises(Exception):  # noqa: B017, PT011 - whatever Ibis raises reading it back
        journal.schema(index)
    monkeypatch.setattr(backend, "table", lambda name, **kwargs: table_of(odd))
    same = resource._recorded_scratch(journal, address, index)  # noqa: SLF001
    assert dict(same.schema().items()) == odd
    monkeypatch.setattr(backend, "table", lambda name, **kwargs: table_of({**odd, "v": dt.string}))
    with pytest.raises(WarehouseMaterializationError, match="no longer has the columns"):
        resource._recorded_scratch(journal, address, index)  # noqa: SLF001


def test_a_partition_filter_that_succeeded_keeps_its_place_in_a_later_leg(monkeypatch):
    """A filter that succeeded has its own entry, so a later leg's filter never takes the
    failure recorded for the call after it."""
    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))
    backend = LegBackend(client)
    resource = warehouse(monkeypatch, backend)
    source = reference(backend, "events", {"day": "date", "v": "int64"}, "bronze")
    monkeypatch.setattr(backend, "table", lambda name, **kwargs: source)
    real, pending = resource._load_table, [MemoryError("no room")]  # noqa: SLF001

    def function() -> tuple[int, Any]:
        chosen = 1
        try:
            resource.table_date_partitions(
                name="events",
                namespace="bronze",
                partition_column="day",
                partition_dates=[date(2026, 1, 1)],
            )
            chosen = 2
            resource.table(name="a", namespace="bronze")
        except MemoryError:
            pass
        return chosen, resource.execute(source.v.max())

    def load_table(address: Any) -> Any:
        if address.name == "a" and pending:
            raise pending.pop()
        return real(address)

    monkeypatch.setattr(resource, "_load_table", load_table)
    first = Journal(KEY)
    with resource.journaled(first):
        seen = function()
    assert seen == (2, 3)
    assert [entry[0] for entry in first.state["calls"]] == ["p", "p", "p", "q"]
    assert [status_of(first, n) for n in range(4)] == ["done", "done", "failed", "done"]
    second = Journal(KEY, json.loads(json.dumps(first.state)))
    with resource.journaled(second):
        assert function() == seen
    second.ensure_consumed()
    assert second.failure is None


def test_a_partition_filter_that_failed_fails_the_same_in_a_later_leg(monkeypatch):
    """Looking up a table's date partitions filters it after the lookup. A failure of the
    filter is the call's too: recorded after the lookup, and raised again in a later leg."""
    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))
    backend = LegBackend(client)
    resource = warehouse(monkeypatch, backend)
    source = reference(backend, "events", {"day": "date", "v": "int64"}, "bronze")
    monkeypatch.setattr(backend, "table", lambda name, **kwargs: source)
    real, pending = _resource.filter_date_partitions, [MemoryError("no room")]

    def filtering(*args: Any, **kwargs: Any) -> Any:
        if pending:
            raise pending.pop()
        return real(*args, **kwargs)

    monkeypatch.setattr(_resource, "filter_date_partitions", filtering)

    def function() -> tuple[str, Any]:
        try:
            resource.table_date_partitions(
                name="events",
                namespace="bronze",
                partition_column="day",
                partition_dates=[date(2026, 1, 1)],
            )
            chosen = "filtered"
        except MemoryError:
            chosen = "fallback"
        return chosen, resource.execute(source.v.max())

    first = Journal(KEY)
    with resource.journaled(first):
        seen = function()
    assert seen == ("fallback", 3) and first.failure is None
    assert [status_of(first, number) for number in (0, 1, 2)] == ["done", "failed", "done"]
    second = Journal(KEY, json.loads(json.dumps(first.state)))
    with resource.journaled(second):
        assert function() == seen
    second.ensure_consumed()
    assert second.failure is None and len(client.submitted) == 1


def test_a_plain_error_a_call_raised_is_the_same_class_in_a_later_leg(monkeypatch):
    """A call raises one of Python's own exceptions before it reaches the journal, and the
    function tells it by its class: a later leg raises that class again. An error whose class
    a copy would lose fails the attempt instead."""
    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))
    resource = warehouse(monkeypatch, LegBackend(client))
    source = reference(resource.backend, "source", {"v": "int64"}, "bronze")
    real, pending = resource._journaled_execute, [MemoryError("no room")]  # noqa: SLF001

    def journaled_execute(*args: Any, **kwargs: Any) -> Any:
        if pending:
            raise pending.pop()
        return real(*args, **kwargs)

    monkeypatch.setattr(resource, "_journaled_execute", journaled_execute)

    def function() -> tuple[str, Any]:
        try:
            resource.execute(source.v.sum())
        except Exception as caught:  # noqa: BLE001 - the function tells errors by class
            return type(caught).__name__, resource.execute(source.v.sum())
        raise AssertionError("the first query was expected to fail")

    first = Journal(KEY)
    with resource.journaled(first):
        seen = function()
    assert seen == ("MemoryError", 3) and first.failure is None
    second = Journal(KEY, json.loads(json.dumps(first.state)))
    with resource.journaled(second):
        assert function() == seen
    assert second.failure is None

    class Odd(WarehouseMaterializationError):
        pass

    pending.append(Odd("a subclass a copy would lose"))
    third = Journal(KEY)
    with resource.journaled(third), pytest.raises(Odd):
        function()  # it catches the first, and the journal takes no more calls
    assert isinstance(third.failure, Odd), "it cannot be raised again as it was"
    assert third.state["calls"] == []


def test_a_failure_only_a_replay_met_fails_the_attempt_even_when_caught(monkeypatch):
    """A later leg fails before a call an earlier leg made without failing. No earlier leg saw
    that failure and it cannot be recorded at a call the journal already holds, so the attempt
    fails with it whatever the function does."""
    client = LegClient(lambda sql: pa.table({"v": pa.array([3], pa.int64())}))
    resource = warehouse(monkeypatch, LegBackend(client))
    source = reference(resource.backend, "source", {"v": "int64"}, "bronze")
    first = Journal(KEY)
    with resource.journaled(first):
        assert resource.execute(source.v.sum()) == 3
    second = Journal(KEY, json.loads(json.dumps(first.state)))
    _failing_once(monkeypatch, unavailable("compiling"))
    with resource.journaled(second):
        with pytest.raises(WarehouseMaterializationError) as raised:
            resource.execute(source.v.sum())
        with pytest.raises(WarehouseMaterializationError):
            resource.execute(source.v.sum())
    assert second.failure is raised.value and raised.value.transient
    assert status_of(second, 0) == "done"
    Journal(KEY, json.loads(json.dumps(second.state)))


def test_a_replayed_failure_passes_or_not_as_the_failure_it_stands_for():
    """What the journal keeps of an error is less than the error, and whether it passes was
    decided from all of it: the copy a later leg raises keeps that decision."""
    quota = Forbidden(
        "Quota exceeded",
        errors=[{"reason": "quotaExceeded", "message": "Too many requests per second"}],
    )
    for error in (quota, unavailable("reading"), Forbidden("Access denied"), ValueError("x")):
        record = json.loads(json.dumps(failure_record(error)))
        assert type(failure_record(error)[0]) in (int, type(None)), "a plain status, no enum"
        copy = replayed_failure(record)
        assert is_transient(copy) == is_transient(error), error
        wrapped = materialization_error("Warehouse query execution failed.", copy)
        assert wrapped.transient == is_transient(error)


def test_a_metadata_read_that_failed_fails_the_same_in_a_later_leg(monkeypatch):
    """A failed read of the target's metadata has no job, and is recorded all the same: a
    later leg raises it again and does not read afresh, so a caller that caught it takes the
    branch it took."""

    def function(resource: WarehouseResource, backend: Any) -> ir.Table:
        return reference(backend, "events", {"day": "date", "v": "string"}, "bronze")

    legs = step(monkeypatch, function=function, write=write_days)
    reads = iter([unavailable("reading the table")])
    asked: list[str] = []
    real = legs.client.get_table

    def get_table(name: str) -> Any:
        if name == ADDRESS.qualified_name:
            asked.append(name)
            error = next(reads, None)
            if error is not None:
                raise error
        return real(name)

    legs.client.get_table = get_table  # type: ignore[method-assign]
    with pytest.raises(WarehouseMaterializationError) as first:
        legs.leg(None)
    assert "reading the table" in str(first.value.__cause__)
    journal = legs.legs[0].journal
    assert [entry[0] for entry in journal.state["calls"]] == ["t", "p"]
    assert [status_of(journal, number) for number in (0, 1)] == ["done", "failed"]
    # The read would succeed now; a later leg raises what the first one met and reads nothing.
    with pytest.raises(WarehouseMaterializationError) as again:
        legs.leg(None)
    assert "reading the table" in str(again.value.__cause__)
    assert first.value.transient == again.value.transient
    assert len(asked) == 1


def test_a_replay_that_ends_before_its_journal_names_the_first_call_it_did_not_make(monkeypatch):
    legs = step(monkeypatch)
    legs.leg(11.5)  # calls 0 to 10 finished, the total (11) runs
    state = json.loads(json.dumps(legs.legs[0].journal.state))
    source = reference(legs.backend, "source", {"v": "int64"}, "bronze")
    short = Journal(KEY, state)
    with legs.resource.journaled(short):
        legs.resource.materialize_scratch(source.mutate(v=source.v + 1))
    with pytest.raises(
        JournalMismatch, match=r"Warehouse call 1 \(scratch table\) was made"
    ) as raised:
        short.ensure_consumed()
    assert "finished without it" in str(raised.value) and not raised.value.transient
    assert short.failure is not None, "the attempt fails even if the refusal is caught"


def test_a_models_journal_is_consumed_at_its_writes_end_not_its_functions(monkeypatch):
    """The leg ended during the write's commit: the function alone leaves that call unmade, and
    only the step's end, after the write, finds every recorded call made again."""
    cut = step(monkeypatch)
    cut.client.durations["attempt1_m0"] = 5.0
    cut.leg(13.5)
    state = json.loads(json.dumps(cut.legs[0].journal.state))
    function_only = Journal(KEY, state)
    with cut.resource.journaled(function_only):
        model(cut.resource, cut.backend)
    with pytest.raises(JournalMismatch, match=r"Warehouse call 12 \(commit\)"):
        function_only.ensure_consumed()
    step_end = Journal(KEY, state)
    with cut.resource.journaled(step_end):
        write_table(cut.resource, model(cut.resource, cut.backend), Jobs((), "attempt1"))
    step_end.ensure_consumed()
    assert step_end.failure is None
