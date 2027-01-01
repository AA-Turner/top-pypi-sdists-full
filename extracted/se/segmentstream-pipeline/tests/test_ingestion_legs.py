"""A row ingestion over several calls and legs: one staging table per attempt, published once.

The BigQuery stand-in keeps every table's rows, knows jobs by id, evaluates the validation
queries over the staged rows and applies a copy, a MERGE and a snapshot publication to the
target, so "the same target" is compared as table content.
"""

from __future__ import annotations

import base64
import errno
import hashlib
import json
import random
import re
import shutil
from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import ibis
import pytest
from engine_bigquery import uploaded_rows
from google.api_core.exceptions import Conflict, NotFound, ServiceUnavailable
from google.cloud import bigquery

import segmentstream as s
from segmentstream._ingestion._snapshot import SNAPSHOT_SCHEMA, snapshot_id
from segmentstream._ingestion._spool import SpoolDiskFull, SpoolFile, spool_resource
from segmentstream.authoring._execution import adapt_result
from segmentstream.warehouse._bigquery_ingestion import BigQueryIngestionAdapter, _bigquery_schema
from segmentstream.warehouse._errors import TransientWarehouseError, WarehouseMaterializationError
from segmentstream.warehouse._ingestion import IngestionResult, json_size
from segmentstream.warehouse._ingestion_legs import IngestionLeg
from segmentstream.warehouse._leg import LegEnded
from segmentstream.warehouse._relations import RelationAddress

ADDRESS = RelationAddress(catalog="ss-dev-workspace", namespace="bronze", name="events")
TARGET = ADDRESS.qualified_name
RUN = "run-1"
ASSET = "bronze/events"
KEY = f"{RUN}/{ASSET}/1"
SCHEMA = {"account": "string", "id": "!int64", "day": "date", "amount": "float64"}
DAYS = (date(2026, 1, 1), date(2026, 1, 2))


class Job:
    def __init__(self, job_id: str, rows: list[Any] | None = None) -> None:
        self.job_id = job_id
        self.state = "DONE"
        self.error_result = None
        self._rows = rows or []

    def result(self) -> list[Any]:
        return self._rows


class Warehouse:
    """BigQuery as an ingestion sees it."""

    def __init__(self) -> None:
        self.tables: dict[str, bigquery.Table] = {}
        self.rows: dict[str, list[dict[str, Any]]] = {}
        self.jobs: dict[str, Job] = {}
        self.created: list[str] = []
        self.deleted: list[str] = []
        self.updated: list[tuple[str, tuple[str, ...]]] = []
        self.loads: list[str] = []
        self.submitted: list[str] = []
        self.queries: list[str] = []
        self.ledger: list[dict[str, Any]] = []
        #: Files in the spool's directory when each load was submitted.
        self.files_on_disk: list[int] = []
        #: Each load's file and the size the client said it sends.
        self.uploads: list[tuple[str, int | None]] = []
        #: Rows the next loads silently lose, so the staged count falls short.
        self.lose_rows = 0
        #: Load job ids whose answer is lost after BigQuery ran the load.
        self.lost_answers: set[str] = set()
        self._number = 0

    # -- tables ---------------------------------------------------------------------------

    def create_table(self, table: bigquery.Table) -> bigquery.Table:
        name = _name(table)
        if name in self.tables:
            raise Conflict(f"Already Exists: Table {name}")
        self.tables[name] = table
        self.rows[name] = []
        self.created.append(name)
        return table

    def get_table(self, name: str) -> bigquery.Table:
        if name not in self.tables:
            raise NotFound(f"Not found: Table {name}")
        table = self.tables[name]
        table._properties["numRows"] = str(len(self.rows[name]))
        return table

    def update_table(self, table: bigquery.Table, fields: list[str]) -> bigquery.Table:
        self.updated.append((_name(table), tuple(fields)))
        self.tables[_name(table)] = table
        return table

    def delete_table(self, name: str, *, not_found_ok: bool) -> None:
        assert not_found_ok
        self.deleted.append(name)
        self.tables.pop(name, None)
        self.rows.pop(name, None)

    # -- jobs -----------------------------------------------------------------------------

    def get_job(self, job_id: str, *, location: str | None = None) -> Job:
        if job_id not in self.jobs:
            raise NotFound(f"Not found: Job {job_id}")
        return self.jobs[job_id]

    def load_table_from_file(self, stream: Any, destination: str, **options: Any) -> Job:
        job_id = options["job_id"]
        assert options["location"] == "EU"
        self.submitted.append(job_id)
        self.files_on_disk.append(len(list(Path(stream.name).parent.iterdir())))
        if job_id in self.jobs:
            raise Conflict(f"Already Exists: Job {job_id}")
        rows = uploaded_rows(stream, options.get("size"))
        self.uploads.append((stream.name, options.get("size")))
        if self.lose_rows:
            rows, self.lose_rows = rows[self.lose_rows :], 0
        self.rows[destination].extend(rows)
        self.loads.append(job_id)
        self.jobs[job_id] = Job(job_id)
        if job_id in self.lost_answers:
            self.lost_answers.discard(job_id)
            raise ServiceUnavailable("The answer was lost on its way back.")
        return self.jobs[job_id]

    def copy_table(self, source: str, destination: str, **options: Any) -> Job:
        assert options["job_config"].write_disposition == "WRITE_TRUNCATE"
        self.rows[destination] = [dict(row) for row in self.rows[source]]
        return self._job()

    def query(self, query: str, **options: Any) -> Job:
        self.queries.append(query)
        configuration = options.get("job_config")
        parameters = {
            parameter.name: parameter.value
            for parameter in getattr(configuration, "query_parameters", None) or ()
        }
        if query.startswith("SELECT 1 FROM"):
            return self._job([object()] if self._violates(query, parameters) else [])
        if query.startswith("MERGE"):
            self._merge(query, parameters)
            return self._job()
        if "BEGIN TRANSACTION" in query:
            return self._job([self._snapshot(query, parameters)], options.get("job_id"))
        raise AssertionError(f"Unexpected query: {query}")

    def _job(self, rows: list[Any] | None = None, job_id: str | None = None) -> Job:
        self._number += 1
        job = Job(job_id or f"job-{self._number}", rows)
        self.jobs[job.job_id] = job
        return job

    # -- what the queries mean ------------------------------------------------------------

    def _violates(self, query: str, parameters: dict[str, Any]) -> bool:
        rows = self.rows[re.search(r"FROM `([^`]+)`", query).group(1)]
        if "HAVING COUNT(*) > 1" in query:
            keys = re.findall(r"`([^`]+)`", query.split("GROUP BY", 1)[1].split("HAVING")[0])
            seen = [tuple(row[key] for key in keys) for row in rows]
            return len(seen) != len(set(seen))
        if "IS NOT TRUE" in query:
            scopes = _scopes(query, parameters, alias="")
            return any(not any(_within(row, scope) for scope in scopes) for row in rows)
        if "OR NOT (" in query:
            column, days = _dates(query, alias="")
            return any(row[column] not in days for row in rows)
        keys = re.findall(r"`([^`]+)` IS NULL", query)
        return any(any(row[key] is None for key in keys) for row in rows)

    def _merge(self, query: str, parameters: dict[str, Any]) -> None:
        target = re.search(r"MERGE `([^`]+)`", query).group(1)
        source = self.rows[re.search(r"USING `([^`]+)`", query).group(1)]
        dated = (
            _dates(query, alias="target.") if "target.`" in query and "DATE '" in query else None
        )
        if parameters:
            scopes = _scopes(query, parameters, alias="target.")

            def replaced(row: dict[str, Any]) -> bool:
                return any(_within(row, scope) for scope in scopes) and (
                    dated is None or row[dated[0]] in dated[1]
                )

            inserted = source
        else:
            assert dated is not None
            column, days = dated

            def replaced(row: dict[str, Any]) -> bool:
                return row[column] in days

            inserted = [row for row in source if row[column] in days]
        kept = [row for row in self.rows[target] if not replaced(row)]
        self.rows[target] = kept + [dict(row) for row in inserted]

    def _snapshot(self, query: str, parameters: dict[str, Any]) -> dict[str, Any]:
        target = re.search(r"INSERT INTO `([^`]+)` \(", query).group(1)
        staging = re.search(r"FROM `([^`]+_segmentstream_ingestion_[^`]+)`", query).group(1)
        if not any(entry["snapshot_id"] == parameters["snapshot_id"] for entry in self.ledger):
            self.rows[target].extend(dict(row) for row in self.rows[staging])
            self.ledger.append(dict(parameters))
        entry = next(e for e in self.ledger if e["snapshot_id"] == parameters["snapshot_id"])
        return {
            "row_count": entry["row_count"],
            "byte_count": entry["byte_count"],
            "file_count": entry["file_count"],
            "schema_fingerprint": entry["fingerprint"],
        }

    # -- for the tests ---------------------------------------------------------------------

    def target(self) -> list[str]:
        return sorted(json.dumps(row, sort_keys=True) for row in self.rows[TARGET])

    def staging_tables(self) -> list[str]:
        return [name for name in self.tables if "._segmentstream_ingestion_" in name]


def _name(table: bigquery.Table) -> str:
    reference = table.reference
    return f"{reference.project}.{reference.dataset_id}.{reference.table_id}"


def _scopes(query: str, parameters: dict[str, Any], *, alias: str) -> list[dict[str, Any]]:
    scopes: dict[str, dict[str, Any]] = {}
    for column, name in re.findall(rf"{re.escape(alias)}`([^`]+)` = @(scope_\d+_\d+)", query):
        scopes.setdefault(name.rsplit("_", 1)[0], {})[column] = parameters[name]
    return list(scopes.values())


def _dates(query: str, *, alias: str) -> tuple[str, set[str]]:
    match = re.search(rf"{re.escape(alias)}`([^`]+)` IN \(([^)]*)\)", query)
    return match.group(1), set(re.findall(r"DATE '([^']+)'", match.group(2)))


def _within(row: dict[str, Any], scope: dict[str, Any]) -> bool:
    return all(row[column] == value for column, value in scope.items())


# ---- the ingestions -------------------------------------------------------------------


def declare(mode: Any) -> Any:
    @s.ingestion(tier=s.Tier.Bronze, mode=mode, schema=SCHEMA, primary_key=("account", "id"))
    def events() -> Iterator[s.IngestionRow]:
        yield from ()

    return events


MODES = {
    "latest": s.IngestionMode.Latest(),
    "scoped": s.IngestionMode.Latest(replace_by=("account",)),
    "partitioned": s.IngestionMode.Historical(
        partitioning=s.Partitioning.Daily(column="day", start_date="2026-01-01")
    ),
    "scoped-partitioned": s.IngestionMode.Historical(
        replace_by=("account",),
        partitioning=s.Partitioning.Daily(column="day", start_date="2026-01-01"),
    ),
    "snapshot": s.IngestionMode.SnapshotHistory(),
    "scoped-snapshot": s.IngestionMode.SnapshotHistory(scope_by=("account",)),
}


def row(account: str, id: int, day: date, amount: float) -> dict[str, Any]:
    return {"account": account, "id": id, "day": day, "amount": amount}


#: Pages and the scopes each declares: scope ``d`` is declared with no rows, ``a`` twice.
PAGES: list[tuple[list[dict[str, Any]], tuple[str, ...]]] = [
    ([row("a", 1, DAYS[0], 1.5), row("a", 2, DAYS[1], 2.5)], ("a",)),
    ([row("b", 3, DAYS[0], 3.5)], ("b", "d")),
    ([row("a", 4, DAYS[1], 4.5), row("c", 5, DAYS[0], 5.5)], ("a", "c")),
]


def scoped(mode: str) -> bool:
    return mode.startswith("scoped")


def page(
    asset: Any,
    mode: str,
    rows: Iterable[dict[str, Any]],
    scopes: Sequence[str],
    started_at: datetime | None = None,
) -> s.IngestionResource:
    """One call's rows, as the authoring adapter hands them on: lazily read."""
    value: object = rows
    if scoped(mode):
        value = s.IngestionBatch(rows, scopes=[{"account": a} for a in scopes])
    resource = adapt_result(asset, value)
    assert isinstance(resource, s.IngestionResource)
    resource.extraction_started_at = started_at or datetime(2026, 1, 1, 12, tzinfo=UTC)
    return resource


def one_call() -> list[tuple[list[dict[str, Any]], tuple[str, ...]]]:
    """Every page's rows from one call, which declares every page's scopes."""
    rows = [r for rows, _ in PAGES for r in rows]
    scopes = tuple(dict.fromkeys(a for _, declared in PAGES for a in declared))
    return [(rows, scopes)]


def partitions(mode: str) -> dict[str, Any]:
    if "partitioned" in mode:
        return {"partition_column": "day", "partition_dates": DAYS}
    return {}


def adapter(client: Warehouse) -> BigQueryIngestionAdapter:
    return BigQueryIngestionAdapter(backend=SimpleNamespace(client=client), location="EU")


def leg(
    client: Warehouse,
    number: int,
    carried: object,
    *,
    key: str = KEY,
    file_max_bytes: int = 200,
    **options: Any,
) -> IngestionLeg:
    return IngestionLeg(
        adapter(client),
        address=ADDRESS,
        key=key,
        leg=number,
        carried=carried,
        run_id=RUN,
        asset_key=ASSET,
        file_max_bytes=file_max_bytes,
        **options,
    )


def carry(state: object) -> object:
    """The state as the Workflow runtime hands it to the next leg: through JSON."""
    return json.loads(json.dumps(state))


def run_legs(
    client: Warehouse,
    mode: str,
    legs: Sequence[Sequence[tuple[list[dict[str, Any]], tuple[str, ...]]]],
    *,
    times: Iterator[datetime] | None = None,
    key: str = KEY,
    publishing: Any = None,
) -> IngestionResult:
    asset = declare(MODES[mode])
    carried: object = None
    for number, calls in enumerate(legs, start=1):
        with leg(client, number, carried, key=key, **partitions(mode)) as current:
            for rows, scopes in calls:
                started = next(times) if times is not None else None
                current.stage(page(asset, mode, rows, scopes, started))
            if number == len(legs):
                return current.finish(publishing=publishing)
            carried = carry(current.end_leg())
    raise AssertionError("no legs")


def seeded(mode: str) -> Warehouse:
    """A warehouse whose target already holds rows the ingestion replaces, and some it keeps."""
    client = Warehouse()
    table = bigquery.Table(TARGET, schema=_bigquery_schema(_declared(mode)))
    column = "_snapshot_date" if "snapshot" in mode else "day" if "partitioned" in mode else None
    if column is not None:
        table.time_partitioning = bigquery.TimePartitioning(
            type_=bigquery.TimePartitioningType.DAY, field=column
        )
    client.create_table(table)
    client.rows[TARGET] = [
        _old(account, id, day) for account, id, day in [("a", 90, 0), ("d", 91, 1), ("e", 92, 0)]
    ] + [_old("a", 93, 2)]
    return client


def _declared(mode: str) -> ibis.Schema:
    schema = page(declare(MODES[mode]), mode, [], ("a",)).schema
    if "snapshot" in mode:
        schema = ibis.schema({**dict(schema.items()), **SNAPSHOT_SCHEMA})
    return schema


def _old(account: str, id: int, day: int) -> dict[str, Any]:
    return {
        "account": account,
        "id": id,
        "day": (date(2026, 1, 1) + timedelta(days=day)).isoformat(),
        "amount": 0.0,
    }


# ---- the same target as one call ----------------------------------------------------


@pytest.mark.parametrize("mode", list(MODES))
@pytest.mark.parametrize(
    "split",
    [[[0, 1], [2]], [[0], [1], [2]], [[0, 1, 2]]],
    ids=["two-legs", "a-leg-per-call", "one-leg"],
)
def test_calls_across_legs_produce_the_target_of_one_call(mode: str, split) -> None:
    alone, together = seeded(mode), seeded(mode)
    single = run_legs(alone, mode, [one_call()])
    many = run_legs(together, mode, [[PAGES[i] for i in calls] for calls in split])

    assert together.target() == alone.target()
    assert (
        (many.row_count, many.byte_count)
        == (single.row_count, single.byte_count)
        == (5, single.byte_count)
    )
    assert many.file_count == len(together.loads), "the totals count every leg's files"
    if "snapshot" in mode:
        (entry,) = together.ledger
        assert entry["row_count"] == 5 and entry["file_count"] == len(together.loads)
        assert entry["snapshot_id"] == snapshot_id(run_id=RUN, asset_key=ASSET)
    assert together.staging_tables() == [], "the finishing call drops the staging table"


@pytest.mark.parametrize("mode", list(MODES))
def test_one_call_gives_todays_result(mode: str, tmp_path: Path) -> None:
    """One call through a leg publishes what today's single ingestion publishes."""
    from segmentstream._ingestion._snapshot import observe

    today, legs = seeded(mode), seeded(mode)
    ((rows, scopes),) = one_call()
    asset = declare(MODES[mode])
    resource = page(asset, mode, rows, scopes)
    if resource.retain_history:
        resource = observe(resource, run_id=RUN, asset_key=ASSET)
    package = spool_resource(resource, directory=tmp_path / "spool", file_max_bytes=200)
    expected = adapter(today).ingest(
        address=ADDRESS,
        resource=resource,
        package=package,
        partition_column="day" if "partitioned" in mode else None,
        partition_dates=DAYS if "partitioned" in mode else None,
    )
    result = run_legs(legs, mode, [one_call()])

    assert legs.target() == today.target()
    assert (result.row_count, result.byte_count) == (expected.row_count, expected.byte_count)
    # A leg's files are gzip-compressed and bounded on disk, so it cuts them where it does; it
    # counts and lists each, as one call does its own.
    assert result.file_count == len(legs.loads) and expected.file_count == len(today.loads)
    assert result.schema_fingerprint == expected.schema_fingerprint
    assert len(result.load_job_ids) - result.file_count == (
        len(expected.load_job_ids) - expected.file_count
    ), "the same publish jobs follow the loads"
    if "snapshot" in mode:
        assert legs.ledger == today.ledger


def test_scopes_accumulate_and_a_scope_with_no_rows_is_replaced_with_nothing() -> None:
    client = seeded("scoped")
    run_legs(client, "scoped", [[PAGES[0], PAGES[1]], [PAGES[2]]])
    accounts = sorted({json.loads(r)["account"] for r in client.target()})
    assert accounts == ["a", "b", "c", "e"], "d emptied, e outside every scope untouched"
    merge = next(q for q in client.queries if q.startswith("MERGE"))
    assert len(re.findall(r"@scope_\d+_0", merge)) == 4, "a declared twice, replaced once"


def test_a_row_outside_every_calls_scope_fails_the_finishing_validation() -> None:
    client = seeded("scoped")
    stray = ([row("z", 9, DAYS[0], 0.0)], ("b",))
    with pytest.raises(WarehouseMaterializationError, match="outside the declared"):
        run_legs(client, "scoped", [[PAGES[0]], [stray]])
    assert not any(q.startswith("MERGE") for q in client.queries)
    assert client.staging_tables() == []


def test_duplicate_keys_across_legs_fail_the_validation_of_the_whole_staging_table() -> None:
    client = seeded("latest")
    again = ([row("a", 1, DAYS[1], 9.0)], ("a",))
    with pytest.raises(WarehouseMaterializationError, match="duplicate"):
        run_legs(client, "latest", [[PAGES[0]], [again]])
    assert client.staging_tables() == []


def test_rows_outside_the_partitions_fail_before_the_target_changes() -> None:
    client = seeded("partitioned")
    late = ([row("a", 7, date(2026, 1, 3), 0.0)], ())
    before = client.target()
    with pytest.raises(WarehouseMaterializationError, match="outside the assigned"):
        run_legs(client, "partitioned", [[PAGES[0]], [late]])
    assert client.target() == before


# ---- snapshots ------------------------------------------------------------------------


def test_a_snapshot_keeps_its_first_calls_capture_time_across_legs_and_midnight() -> None:
    client = seeded("snapshot")
    first = datetime(2026, 1, 1, 23, 59, 30, 123456, tzinfo=UTC)
    times = iter([first, first + timedelta(minutes=1), first + timedelta(minutes=3)])
    result = run_legs(client, "snapshot", [[PAGES[0], PAGES[1]], [PAGES[2]]], times=times)

    observed = [json.loads(r) for r in client.target() if json.loads(r)["id"] < 90]
    assert len(observed) == result.row_count == 5
    assert {r["_snapshot_at"] for r in observed} == {"2026-01-01T23:59:30.123456Z"}
    assert {r["_snapshot_date"] for r in observed} == {"2026-01-01"}
    assert client.ledger[0]["snapshot_at"] == first


def test_a_snapshot_partition_check_runs_on_the_capture_date() -> None:
    client = seeded("snapshot")
    first = datetime(2026, 1, 1, 23, 59, tzinfo=UTC)
    run_legs(
        client,
        "snapshot",
        [[PAGES[0]], [PAGES[1]]],
        times=iter([first, first + timedelta(hours=2)]),
    )
    check = next(q for q in client.queries if "OR NOT (" in q)
    assert "DATE '2026-01-01'" in check and "2026-01-02" not in check


# ---- legs, staging and loads ------------------------------------------------------------


def test_a_later_leg_finds_the_first_legs_staging_table_and_totals() -> None:
    client = Warehouse()
    asset = declare(MODES["latest"])
    with leg(client, 1, None) as first:
        first.stage(page(asset, "latest", *PAGES[0]))
        state = carry(first.end_leg())
    (staging,) = client.staging_tables()
    created = list(client.created)
    assert state["rows"] == 2 and state["leg_files"] == [len(client.loads)]

    with leg(client, 2, state) as second:
        assert second.staging.qualified_name == staging and second.row_count == 2
        second.stage(page(asset, "latest", *PAGES[1]))
        result = second.finish()
    assert client.created == [*created, TARGET], "the second leg created no staging table"
    assert result.row_count == 3
    assert result.load_job_ids[: state["leg_files"][0]] == tuple(
        client.loads[: state["leg_files"][0]]
    )


def test_a_leg_holds_one_spool_file_on_disk_whatever_the_extract() -> None:
    client = Warehouse()
    asset = declare(MODES["latest"])
    many = [row("a", i, DAYS[0], float(i)) for i in range(40)]
    with leg(client, 1, None, file_max_bytes=80) as current:
        current.stage(page(asset, "latest", many, ()))
        current.finish()
    assert len(client.loads) == 40, "a row per file at this size"
    assert set(client.files_on_disk) == {1}


MiB = 1024 * 1024


def noisy_rows(count: int) -> list[dict[str, Any]]:
    """Rows that compress about three to one, as JSON of mixed content does."""
    return [
        row(hashlib.sha256(str(n).encode()).hexdigest(), n, DAYS[0], n / 7) for n in range(count)
    ]


def free_disk(monkeypatch: pytest.MonkeyPatch, free: int) -> list[str]:
    """The function's local disk has ``free`` bytes free; every measurement of it is listed."""
    measured: list[str] = []

    def usage(path: Any) -> Any:
        measured.append(str(path))
        return shutil._ntuple_diskusage(525 * MiB, 525 * MiB - free, free)  # type: ignore[attr-defined]

    monkeypatch.setattr(shutil, "disk_usage", usage)
    return measured


def test_spool_files_are_compressed_and_sized_to_the_free_disk(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The function's disk is small and shared by the invocations on one instance: a leg writes
    gzip files, each holding on disk at most a quarter of what was free when it was opened, and
    loads each as it fills. The rows and bytes reported are the rows' own, uncompressed."""
    measured = free_disk(monkeypatch, 4 * MiB)
    client = Warehouse()
    asset = declare(MODES["latest"])
    rows = noisy_rows(50_000)
    with leg(client, 1, None, file_max_bytes=64 * MiB) as current:
        current.stage(page(asset, "latest", rows, ()))
        result = current.finish()
    sizes = [size for _, size in client.uploads]
    assert len(sizes) >= 3 and all(size is not None and size <= MiB for size in sizes), sizes
    assert all(name.endswith(".gz") for name, _ in client.uploads)
    assert len(measured) == len(sizes), "the free disk is measured as each file opens"
    assert set(client.files_on_disk) == {1}, "one file on disk at a time"
    assert result.row_count == len(rows) and len(client.rows[TARGET]) == len(rows)
    assert result.file_count == len(sizes)
    monkeypatch.undo()
    plain = spool_resource(page(asset, "latest", rows, ()), directory=tmp_path / "plain")
    assert result.byte_count == plain.byte_count > sum(sizes), "bytes count the rows, not gzip"


def test_a_disk_too_full_for_a_spool_file_fails_the_call_saying_how_much_was_free(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    free_disk(monkeypatch, 3 * MiB)
    client = Warehouse()
    asset = declare(MODES["latest"])
    with pytest.raises(OSError) as raised:
        with leg(client, 1, None, file_max_bytes=64 * MiB) as current:
            current.stage(page(asset, "latest", noisy_rows(10), ()))
    assert raised.value.errno == errno.ENOSPC
    assert "3,145,728 bytes" in str(raised.value) and "full" in str(raised.value)
    assert client.loads == [] and client.staging_tables() == [], "nothing staged, staging dropped"


def incompressible(size: int, seed: int = 0) -> str:
    """Text of ``size`` characters that gzip shrinks only to about three quarters."""
    source = random.Random(seed)
    return base64.b64encode(source.randbytes(size * 3 // 4)).decode()[:size]


def test_no_spool_file_passes_its_disk_bound_even_by_its_first_row(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With 4 MiB free a spool file may hold 1 MiB. A row that cannot fit a fresh file under that
    bound, even alone, fails the call with the disk error, saying the free space, the bound and
    the row's size; one whose text is larger than the bound but compresses under it is spooled,
    in a file within it, as are the rows around it."""
    free_disk(monkeypatch, 4 * MiB)
    client = Warehouse()
    asset = declare(MODES["latest"])
    huge = row(incompressible(int(2.8 * MiB)), 1, DAYS[0], 1.0)
    with pytest.raises(SpoolDiskFull) as raised:
        with leg(client, 1, None, file_max_bytes=64 * MiB) as current:
            current.stage(page(asset, "latest", [*noisy_rows(3), huge], ()))
    message = str(raised.value)
    assert raised.value.errno == errno.ENOSPC
    assert "4,194,304 bytes" in message and "1,048,576 bytes" in message, message
    assert re.search(r"row 4 takes [\d,]+ bytes compressed", message), message
    assert all(size is not None and size <= MiB for _, size in client.uploads), client.uploads
    assert client.staging_tables() == []

    client = Warehouse()
    noisy = noisy_rows(4_000)
    repetitive = row("x" * (3 * MiB), 10_000, DAYS[0], 1.0)
    rows = [*noisy[:2_000], repetitive, *noisy[2_000:]]
    with leg(client, 1, None, file_max_bytes=64 * MiB) as current:
        current.stage(page(asset, "latest", rows, ()))
        result = current.finish()
    assert result.row_count == len(rows)
    assert all(size is not None and size <= MiB for _, size in client.uploads), client.uploads


class FullDisk:
    """A file on a disk that fills after ``room`` bytes: a write past it fails with ENOSPC, and
    so does closing it, which flushes what it buffered."""

    def __init__(self, path: Path, room: int) -> None:
        path.touch()
        self.name = str(path)
        self.room = room
        self.written = 0

    def write(self, data: bytes) -> int:
        if self.written + len(data) > self.room:
            raise OSError(errno.ENOSPC, "No space left on device (write)")
        self.written += len(data)
        return len(data)

    def tell(self) -> int:
        return self.written

    def flush(self) -> None:
        return None

    def close(self) -> None:
        raise OSError(errno.ENOSPC, "No space left on device (close)")


def test_running_out_of_disk_while_cleaning_up_does_not_hide_the_first_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The disk fills while a spool file is written, and the cleanup that closes the file fails
    the same way: the call fails with the write's error, in a leg and in one call alike."""
    opened = Path.open

    def opening(path: Path, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        if "x" in mode and path.parent.name == "spool":
            return FullDisk(path, room=4_096)
        return opened(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", opening)
    asset = declare(MODES["latest"])
    client = Warehouse()
    with pytest.raises(OSError) as raised:
        with leg(client, 1, None, file_max_bytes=64 * MiB) as current:
            current.stage(page(asset, "latest", noisy_rows(2_000), ()))
    assert "(write)" in str(raised.value), raised.value
    assert client.staging_tables() == []
    with pytest.raises(OSError) as raised:
        spool_resource(page(asset, "latest", noisy_rows(2_000), ()), directory=tmp_path / "spool")
    assert "(write)" in str(raised.value), raised.value


def test_a_leg_end_extends_the_staging_tables_expiry_by_a_day() -> None:
    client = Warehouse()
    with leg(client, 1, None) as current:
        current.stage(page(declare(MODES["latest"]), "latest", *PAGES[0]))
        current.end_leg()
    (staging,) = client.staging_tables()
    assert (staging, ("expires",)) in client.updated
    assert client.tables[staging].expires >= datetime.now(UTC) + timedelta(hours=23, minutes=59)


def test_a_count_mismatch_at_a_legs_end_fails_retryably_with_both_numbers() -> None:
    client = Warehouse()
    with pytest.raises(TransientWarehouseError, match="holds 2 rows, but 3 were extracted"):
        with leg(client, 1, None, file_max_bytes=1_000) as current:
            current.stage(page(declare(MODES["latest"]), "latest", *PAGES[0]))
            client.lose_rows = 1
            current.stage(page(declare(MODES["latest"]), "latest", *PAGES[1]))
            current.end_leg()
    assert client.staging_tables() == [], "a failure drops the staging table"


def test_a_missing_staging_table_at_a_later_leg_fails_retryably() -> None:
    client = Warehouse()
    asset = declare(MODES["latest"])
    with leg(client, 1, None) as first:
        first.stage(page(asset, "latest", *PAGES[0]))
        state = carry(first.end_leg())
    for name in client.staging_tables():
        client.delete_table(name, not_found_ok=True)
    with pytest.raises(TransientWarehouseError, match="is gone"):
        with leg(client, 2, state) as second:
            second.stage(page(asset, "latest", *PAGES[1]))


def test_a_load_whose_answer_was_lost_is_found_by_its_id_and_not_loaded_again() -> None:
    client = Warehouse()
    current = leg(client, 1, None, file_max_bytes=1_000)
    client.lost_answers.add(adapter(client).load_job_id(ADDRESS, KEY, 1, 0))
    with current:
        current.stage(page(declare(MODES["latest"]), "latest", *PAGES[0]))
        result = current.finish()
    assert result.row_count == 2 and len(client.rows[TARGET]) == 2
    assert client.loads == client.submitted == [result.load_job_ids[0]]


def test_a_repeated_load_id_waits_on_the_known_job_instead_of_loading_twice(
    tmp_path: Path,
) -> None:
    client = Warehouse()
    ingestion = adapter(client)
    staging = ingestion.staging_table(ADDRESS, KEY)
    schema = ibis.schema(SCHEMA)
    ingestion.create_staging(staging, schema)
    spooled = tmp_path / "part-00000.ndjson"
    spooled.write_text('{"account":"a","id":1,"day":null,"amount":null}\n')
    job_id = ingestion.load_job_id(ADDRESS, KEY, 2, 0)
    file = SpoolFile(spooled, spooled.stat().st_size)
    for _ in range(2):
        assert ingestion.load_staging(staging, schema, file, job_id) == job_id
    assert client.submitted == [job_id, job_id] and client.loads == [job_id]
    assert len(client.rows[staging.qualified_name]) == 1


def test_load_ids_derive_from_the_key_the_leg_and_the_file() -> None:
    ingestion = adapter(Warehouse())
    ids = {
        ingestion.load_job_id(ADDRESS, key, number, file)
        for key in (KEY, f"{RUN}/{ASSET}/2")
        for number in (1, 2)
        for file in (0, 1)
    }
    assert len(ids) == 8
    assert ingestion.load_job_id(ADDRESS, KEY, 2, 1) == ingestion.load_job_id(ADDRESS, KEY, 2, 1)
    assert all(re.fullmatch(r"segmentstream_ingestion_load_[0-9a-f]{32}_l\d_f\d", i) for i in ids)


def test_a_leg_end_and_leg_ended_keep_staging_and_the_finishing_call_drops_it() -> None:
    client = Warehouse()
    asset = declare(MODES["latest"])
    with leg(client, 1, None) as first:
        first.stage(page(asset, "latest", *PAGES[0]))
        state = carry(first.end_leg())
    (staging,) = client.staging_tables()

    with pytest.raises(LegEnded):
        with leg(client, 2, state) as second:
            second.stage(page(asset, "latest", *PAGES[1]))
            raise LegEnded
    assert client.staging_tables() == [staging] and staging not in client.deleted

    @contextmanager
    def budget_spent_in_the_fence():
        raise LegEnded
        yield

    with pytest.raises(LegEnded):
        with leg(client, 2, state) as again:
            again.stage(page(asset, "latest", *PAGES[1]))
            again.finish(publishing=budget_spent_in_the_fence)
    assert client.staging_tables() == [staging], "a signal is not a failure"
    resumed = carry(again.state)
    assert resumed["rows"] == 3 and len(resumed["leg_files"]) == 2

    with leg(client, 3, resumed) as last:
        assert last.finish().row_count == 3
    assert client.staging_tables() == [] and client.deleted == [staging]


def test_leaving_a_leg_without_ending_it_is_a_mistake_that_drops_staging() -> None:
    client = Warehouse()
    with pytest.raises(RuntimeError, match="end_leg"):
        with leg(client, 1, None) as current:
            current.stage(page(declare(MODES["latest"]), "latest", *PAGES[0]))
    assert client.staging_tables() == []


def test_an_authors_error_drops_staging_and_passes_unwrapped() -> None:
    client = Warehouse()
    asset = declare(MODES["latest"])

    def failing() -> Iterator[dict[str, Any]]:
        yield row("a", 1, DAYS[0], 1.0)
        raise RuntimeError("the provider is down")

    with leg(client, 1, None) as first:
        first.stage(page(asset, "latest", *PAGES[0]))
        state = carry(first.end_leg())
    with pytest.raises(RuntimeError, match="provider is down"):
        with leg(client, 2, state) as second:
            second.stage(page(asset, "latest", failing(), ()))
    assert client.staging_tables() == []


def test_a_retry_starts_with_a_new_staging_table_and_refuses_another_attempts_state() -> None:
    client = Warehouse()
    asset = declare(MODES["latest"])
    with leg(client, 1, None) as first:
        first.stage(page(asset, "latest", *PAGES[0]))
        state = carry(first.end_leg())
    retry_key = f"{RUN}/{ASSET}/2"
    with leg(client, 1, None, key=retry_key) as retry:
        retry.stage(page(asset, "latest", *PAGES[1]))
        assert retry.row_count == 1, "nothing carried over"
        retry.end_leg()
    assert len(client.staging_tables()) == 2
    with pytest.raises(WarehouseMaterializationError, match="another attempt"):
        leg(client, 2, state, key=retry_key)


def test_a_call_that_declares_another_schema_is_refused() -> None:
    client = Warehouse()
    with leg(client, 1, None) as first:
        first.stage(page(declare(MODES["latest"]), "latest", *PAGES[0]))
        state = carry(first.end_leg())

    @s.ingestion(
        tier=s.Tier.Bronze,
        mode=s.IngestionMode.Latest(),
        schema={**SCHEMA, "extra": "string"},
        primary_key=("account", "id"),
    )
    def events() -> Iterator[s.IngestionRow]:
        yield from ()

    other = adapt_result(events, [row("a", 1, DAYS[0], 1.0)])
    with pytest.raises(
        WarehouseMaterializationError, match="cannot change within an attempt"
    ) as refused:
        with leg(client, 2, state) as second:
            second.stage(other)
    assert not refused.value.transient
    assert client.staging_tables() == []


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda state: state.update(version=2), "version"),
        (lambda state: state["resource"]["schema"].pop(), "fingerprint"),
        (lambda state: state.update(rows=-1), "count"),
        (lambda state: state.update(leg_files=[1, 1]), "follows 2 legs"),
    ],
)
def test_a_carried_state_this_sdk_did_not_write_is_refused(change, reason: str) -> None:
    client = Warehouse()
    with leg(client, 1, None) as first:
        first.stage(page(declare(MODES["latest"]), "latest", *PAGES[0]))
        state = carry(first.end_leg())
    change(state)
    with pytest.raises(WarehouseMaterializationError, match=reason):
        leg(client, 2, state)


def test_the_state_is_plain_json_and_states_its_size() -> None:
    client = Warehouse()
    with leg(client, 1, None) as first:
        first.stage(page(declare(MODES["scoped-snapshot"]), "scoped-snapshot", *PAGES[1]))
        state = first.end_leg()
        assert first.encoded_size == json_size(state) < 2_048
    assert carry(state) == state
    assert state["scopes"] == [{"account": "b"}, {"account": "d"}]
    assert state["snapshot_at"] == "2026-01-01T12:00:00+00:00"


def test_legs_are_numbered_from_one_and_only_the_first_starts_without_state() -> None:
    client = Warehouse()
    with pytest.raises(ValueError, match="first leg"):
        leg(client, 2, None)
    with pytest.raises(ValueError, match="numbered from 1"):
        leg(client, 0, None)


# ---- the resource's entry point ---------------------------------------------------------


def test_the_warehouse_resource_ensures_the_namespace_on_the_first_leg_only() -> None:
    client = Warehouse()
    namespaces: list[str] = []
    warehouse = s.WarehouseResource(
        engine="bigquery", catalog="ss-dev-workspace", default_namespace="bronze", location="EU"
    )
    object.__setattr__(
        warehouse,
        "_backend",
        SimpleNamespace(
            client=client, create_database=lambda name, **options: namespaces.append(name)
        ),
    )
    asset = declare(MODES["partitioned"])
    options = {"run_id": RUN, "asset_key": ASSET, "partition_column": "day"}
    with warehouse.ingestion_leg(
        address=ADDRESS, key=KEY, leg=1, carried=None, partition_dates=DAYS, **options
    ) as first:
        first.stage(page(asset, "partitioned", *PAGES[0]))
        state = carry(first.end_leg())
    with warehouse.ingestion_leg(
        address=ADDRESS, key=KEY, leg=2, carried=state, partition_dates=DAYS, **options
    ) as second:
        result = second.finish()
    assert namespaces == ["bronze"] and result.row_count == 2
    with pytest.raises(WarehouseMaterializationError, match="at least one selected date"):
        warehouse.ingestion_leg(
            address=ADDRESS, key=KEY, leg=1, carried=None, partition_dates=(), **options
        )
