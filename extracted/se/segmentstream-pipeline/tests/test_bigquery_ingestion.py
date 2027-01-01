from __future__ import annotations

import json
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import ibis
import pytest
from google.api_core.exceptions import Conflict, NotFound
from google.cloud import bigquery

from segmentstream import (
    IngestionResource,
    SchemaEvolution,
    WarehouseMaterializationError,
    resource,
)
from segmentstream._ingestion._spool import SpoolPackage, spool_resource
from segmentstream.warehouse._bigquery_ingestion import (
    BigQueryIngestionAdapter,
    _bigquery_schema,
    _schema_additions,
)
from segmentstream.warehouse._relations import RelationAddress


class MissingTableError(Exception):
    code = 404


class RecordingJob:
    def __init__(self, job_id: str, rows: list[object] | None = None) -> None:
        self.job_id = job_id
        self._rows = rows or []

    def result(self) -> list[object]:
        return self._rows


class RecordingBigQueryClient:
    def __init__(self) -> None:
        self.tables: dict[str, bigquery.Table] = {}
        self.created: list[str] = []
        self.deleted: list[str] = []
        self.loads: list[dict[str, object]] = []
        self.copies: list[tuple[str, str]] = []
        self.queries: list[str] = []
        self.updated: list[str] = []
        self.duplicate_keys = False
        self.null_keys = False
        self.outside_partition = False
        self._job_number = 0
        self.named_jobs: dict[str, RecordingJob] = {}
        self.waited: list[str] = []

    def create_table(self, table: bigquery.Table) -> bigquery.Table:
        table._properties["numRows"] = "0"
        name = _table_name(table)
        self.tables[name] = table
        self.created.append(name)
        return table

    def get_table(self, name: str) -> bigquery.Table:
        try:
            return self.tables[name]
        except KeyError as error:
            raise MissingTableError from error

    def load_table_from_file(
        self,
        stream: Any,
        destination: str,
        **kwargs: object,
    ) -> RecordingJob:
        rows = [json.loads(line) for line in stream]
        table = self.tables[destination]
        table._properties["numRows"] = str(int(table.num_rows or 0) + len(rows))
        self.loads.append({"destination": destination, "rows": rows, **kwargs})
        return self._job("load")

    def query(self, query: str, **kwargs: object) -> RecordingJob:
        del kwargs
        self.queries.append(query)
        if "HAVING COUNT(*) > 1" in query and self.duplicate_keys:
            return self._job("query", [object()])
        if "IS NULL" in query and "GROUP BY" not in query:
            if "outside" in query:
                return self._job("query")
            if " OR " in query and "DATE '" in query and self.outside_partition:
                return self._job("query", [object()])
            if "DATE '" not in query and self.null_keys:
                return self._job("query", [object()])
        return self._job("query")

    def copy_table(
        self,
        source: str,
        destination: str,
        **kwargs: object,
    ) -> RecordingJob:
        job_id = kwargs.get("job_id")
        if isinstance(job_id, str):
            if job_id in self.named_jobs:
                raise Conflict(job_id)
            self.copies.append((source, destination))
            self.named_jobs[job_id] = RecordingJob(job_id)
            return self.named_jobs[job_id]
        self.copies.append((source, destination))
        return self._job("copy")

    def get_job(self, job_id: str, *, location: str | None = None) -> RecordingJob:
        if job_id not in self.named_jobs:
            raise NotFound(job_id)
        self.waited.append(job_id)
        return self.named_jobs[job_id]

    def update_table(self, table: bigquery.Table, fields: list[str]) -> bigquery.Table:
        assert fields == ["schema"]
        name = _table_name(table)
        self.tables[name] = table
        self.updated.append(name)
        return table

    def delete_table(self, name: str, *, not_found_ok: bool) -> None:
        assert not_found_ok
        self.deleted.append(name)
        self.tables.pop(name, None)

    def _job(self, prefix: str, rows: list[object] | None = None) -> RecordingJob:
        self._job_number += 1
        return RecordingJob(f"{prefix}-{self._job_number}", rows)


def address() -> RelationAddress:
    return RelationAddress(
        catalog="ss-dev-workspace",
        namespace="bronze",
        name="events",
    )


def adapter(client: RecordingBigQueryClient) -> BigQueryIngestionAdapter:
    return BigQueryIngestionAdapter(
        backend=SimpleNamespace(client=client),
        location="EU",
    )


def _table_name(table: bigquery.Table) -> str:
    reference = table.reference
    return f"{reference.project}.{reference.dataset_id}.{reference.table_id}"


def package_for(tmp_path: Path, stream: IngestionResource) -> SpoolPackage:
    return spool_resource(stream, directory=tmp_path / "spool")


def test_bigquery_schema_maps_json_and_exact_decimals() -> None:
    fields = _bigquery_schema(
        ibis.schema(
            {
                "id": "!int64",
                "amount": "decimal(18, 6)",
                "wide_amount": "decimal(38, 20)",
                "payload": "json",
            }
        )
    )

    assert [(field.name, field.field_type, field.mode) for field in fields] == [
        ("id", "INT64", "REQUIRED"),
        ("amount", "NUMERIC", "NULLABLE"),
        ("wide_amount", "BIGNUMERIC", "NULLABLE"),
        ("payload", "JSON", "NULLABLE"),
    ]
    assert (fields[1].precision, fields[1].scale) == (18, 6)


def test_bigquery_arrays_are_repeated_and_load_as_lists(tmp_path: Path) -> None:
    @resource(schema={"urls": "array<string>", "amounts": "array<decimal(18, 6)>"})
    def rows():
        yield {"urls": ["a", "b"], "amounts": []}

    stream = rows()
    fields = _bigquery_schema(stream.schema)
    assert [(f.field_type, f.mode) for f in fields] == [
        ("STRING", "REPEATED"),
        ("NUMERIC", "REPEATED"),
    ]
    assert (fields[1].precision, fields[1].scale) == (18, 6)
    client = RecordingBigQueryClient()
    adapter(client).ingest(
        address=address(),
        resource=stream,
        package=package_for(tmp_path, stream),
        partition_column=None,
        partition_dates=None,
    )
    assert client.loads[0]["rows"] == [{"urls": ["a", "b"], "amounts": []}]
    assert client.loads[0]["job_config"].schema == fields


def test_array_schema_evolution() -> None:
    fields = _bigquery_schema(ibis.schema({"urls": "array<string>"}))
    assert (
        _schema_additions(
            actual=[], expected=fields, evolution=SchemaEvolution.ADDITIVE, address=address()
        )
        == fields
    )
    assert (
        _schema_additions(
            actual=fields, expected=fields, evolution=SchemaEvolution.FREEZE, address=address()
        )
        == []
    )
    for actual in (
        [],
        _bigquery_schema(ibis.schema({"urls": "string"})),
        _bigquery_schema(ibis.schema({"urls": "array<int64>"})),
    ):
        with pytest.raises(WarehouseMaterializationError):
            _schema_additions(
                actual=actual, expected=fields, evolution=SchemaEvolution.FREEZE, address=address()
            )


def test_bigquery_schema_rejects_decimal_ranges_it_cannot_represent() -> None:
    with pytest.raises(WarehouseMaterializationError, match=r"decimal\(76, 0\)"):
        _bigquery_schema(ibis.schema({"amount": "decimal(76, 0)"}))


def test_bigquery_adapter_loads_then_replaces_an_unpartitioned_table(
    tmp_path: Path,
) -> None:
    @resource(schema={"id": "!int64", "payload": "json"}, primary_key=("id",))
    def events():
        yield {"id": 1, "payload": {"new": True}}

    stream = events()
    package = package_for(tmp_path, stream)
    client = RecordingBigQueryClient()

    result = adapter(client).ingest(
        address=address(),
        resource=stream,
        package=package,
        partition_column=None,
        partition_dates=None,
    )

    assert result.row_count == 1
    assert len(client.loads) == 1
    assert client.loads[0]["rows"] == [{"id": 1, "payload": {"new": True}}]
    assert client.copies[0][1] == address().qualified_name
    assert client.deleted[-1].startswith("ss-dev-workspace.bronze._segmentstream_ingestion_")
    assert result.load_job_ids[-1].startswith("copy-")


def test_bigquery_adapter_publishes_inside_the_given_context(tmp_path: Path) -> None:
    """Staging loads and checks come first; the target is created and written inside it."""

    @resource(schema={"id": "!int64"}, primary_key=("id",))
    def events():
        yield {"id": 1}

    stream = events()
    client = RecordingBigQueryClient()
    marks: list[tuple[str, int, int, list[str]]] = []

    @contextmanager
    def publishing():
        marks.append(("enter", len(client.loads), len(client.copies), list(client.created)))
        yield
        marks.append(("leave", len(client.loads), len(client.copies), list(client.created)))

    adapter(client).ingest(
        address=address(),
        resource=stream,
        package=package_for(tmp_path, stream),
        partition_column=None,
        partition_dates=None,
        publishing=publishing,
    )

    target = address().qualified_name
    (_, loads, copies, created), (_, _, copies_after, created_after) = marks
    assert (loads, copies, target in created) == (1, 0, False), "staged before it, target after"
    assert (copies_after, target in created_after) == (1, True)


def test_bigquery_adapter_commits_under_publication_jobs(tmp_path: Path) -> None:
    """Older jobs end first; the target's copy runs under the publication's id, once."""

    @resource(schema={"id": "!int64"}, primary_key=("id",))
    def events():
        yield {"id": 1}

    client = RecordingBigQueryClient()
    client.named_jobs["older_m0"] = RecordingJob("older_m0")
    named = iter(["newer_m0", "newer_m0"])
    ended: list[str] = []
    jobs = SimpleNamespace(
        prior=lambda: (("older_m0", "EU"),),
        next_id=lambda location: next(named),
        ended=ended.append,
    )

    @contextmanager
    def publishing():
        yield jobs

    for turn in range(2):  # the second publication repeats the first one's job id
        stream = events()
        result = adapter(client).ingest(
            address=address(),
            resource=stream,
            package=spool_resource(stream, directory=tmp_path / f"spool-{turn}"),
            partition_column=None,
            partition_dates=None,
            publishing=publishing,
        )
        assert result.load_job_ids[-1] == "newer_m0"
    assert len(client.copies) == 1, "a repeated id waits on the job instead of copying again"
    assert client.waited == ["older_m0", "older_m0", "newer_m0"]
    assert ended == ["newer_m0", "newer_m0"], "each publication heard its job end"


def test_bigquery_adapter_leaves_the_target_alone_when_publishing_refuses(tmp_path: Path) -> None:
    @resource(schema={"id": "!int64"}, primary_key=("id",))
    def events():
        yield {"id": 1}

    stream = events()
    client = RecordingBigQueryClient()

    @contextmanager
    def refuses():
        raise RuntimeError("superseded")
        yield

    with pytest.raises(WarehouseMaterializationError):
        adapter(client).ingest(
            address=address(),
            resource=stream,
            package=package_for(tmp_path, stream),
            partition_column=None,
            partition_dates=None,
            publishing=refuses,
        )
    assert client.copies == [] and address().qualified_name not in client.created
    assert client.deleted[-1].startswith("ss-dev-workspace.bronze._segmentstream_ingestion_")


@pytest.mark.parametrize("precision", [20, 30])
@pytest.mark.parametrize("existing_table", [False, True])
def test_bigquery_adapter_reloads_zero_scale_decimal_after_api_round_trip(
    tmp_path: Path,
    precision: int,
    existing_table: bool,
) -> None:
    @resource(schema={"id": "!int64", "units": f"decimal({precision}, 0)"})
    def rows():
        yield {"id": 1, "units": Decimal("10")}

    stream = rows()
    package = package_for(tmp_path, stream)
    client = RecordingBigQueryClient()
    target_name = address().qualified_name
    if existing_table:
        client.create_table(
            bigquery.Table(target_name, schema=[bigquery.SchemaField("id", "INT64", "REQUIRED")])
        )
    ingestion = adapter(client)

    first = ingestion.ingest(
        address=address(),
        resource=stream,
        package=package,
        partition_column=None,
        partition_dates=None,
    )
    target_repr = client.tables[target_name].to_api_repr()
    units_repr = target_repr["schema"]["fields"][1]
    assert int(units_repr.pop("scale")) == 0
    # BigQuery can omit a zero scale when it returns the persisted schema.
    client.tables[target_name] = bigquery.Table.from_api_repr(target_repr)
    assert client.tables[target_name].schema[1].scale is None

    second = ingestion.ingest(
        address=address(),
        resource=stream,
        package=package,
        partition_column=None,
        partition_dates=None,
    )

    assert first.row_count == second.row_count == 1
    assert len(client.loads) == len(client.copies) == 2
    assert client.loads[1]["rows"] == [{"id": 1, "units": "10"}]
    assert client.updated == ([target_name] if existing_table else [])
    assert target_name not in client.deleted


@pytest.mark.parametrize("selected", [(date(2026, 9, 1), date(2026, 9, 3)), ()])
def test_bigquery_adapter_authoritatively_replaces_an_empty_partition(
    tmp_path: Path,
    selected,
) -> None:
    @resource(schema={"id": "!int64", "metric_date": "!date"})
    def events():
        return iter(())

    stream = events()
    package = package_for(tmp_path, stream)
    client = RecordingBigQueryClient()
    target = bigquery.Table(
        address().qualified_name,
        schema=_bigquery_schema(stream.schema),
    )
    target.time_partitioning = bigquery.TimePartitioning(
        type_=bigquery.TimePartitioningType.DAY,
        field="metric_date",
    )
    client.create_table(target)

    result = adapter(client).ingest(
        address=address(),
        resource=stream,
        package=package,
        partition_column="metric_date",
        partition_dates=selected,
    )

    assert result.row_count == 0
    if not selected:
        assert client.queries == []
        assert client.loads == []
        assert client.copies == []
        assert client.deleted == []
        return
    assert len(client.queries) == 1
    merge = client.queries[0]
    assert merge.startswith("MERGE `ss-dev-workspace.bronze.events` AS target\n")
    assert "ON FALSE\nWHEN NOT MATCHED BY SOURCE" in merge
    assert "target.`metric_date` IN (DATE '2026-09-01', DATE '2026-09-03') THEN DELETE" in merge
    assert "source.`metric_date` IN (DATE '2026-09-01', DATE '2026-09-03') THEN" in merge
    assert "2026-09-02" not in merge
    assert "INSERT (`id`, `metric_date`)" in merge
    assert client.copies == []
    assert client.deleted[-1].startswith("ss-dev-workspace.bronze._segmentstream_ingestion_")


def _partitioned_events_target(client: RecordingBigQueryClient, stream: IngestionResource) -> None:
    target = bigquery.Table(address().qualified_name, schema=_bigquery_schema(stream.schema))
    target.time_partitioning = bigquery.TimePartitioning(
        type_=bigquery.TimePartitioningType.DAY, field="metric_date"
    )
    client.create_table(target)


@pytest.mark.parametrize(
    ("refusal", "transient"),
    [
        (
            {
                "reason": "resourcesExceeded",
                "message": "Resources exceeded during query execution: Too many DML statements "
                "outstanding against table ss-dev-workspace:bronze.events, limit is 20.",
            },
            True,
        ),
        (
            {
                "reason": "rateLimitExceeded",
                "message": "Exceeded rate limits: too many table dml insert operations for this "
                "table.",
            },
            True,
        ),
        ({"reason": "invalidQuery", "message": "Unrecognized name: metric_dat"}, False),
    ],
    ids=["dml-outstanding", "dml-rate", "invalid-query"],
)
def test_a_refused_partition_merge_says_whether_it_passes(
    tmp_path: Path, refusal: dict[str, str], transient: bool
) -> None:
    """The live 30-day fan-out: BigQuery refused merges into one table; those pass, SQL does not."""
    from google.cloud.bigquery.job.base import _error_result_to_exception

    @resource(schema={"id": "!int64", "metric_date": "!date"})
    def events():
        yield {"id": 1, "metric_date": date(2026, 9, 1)}

    class RefusingMerges(RecordingBigQueryClient):
        def query(self, query: str, **kwargs: object) -> RecordingJob:
            if query.startswith("MERGE"):
                raise _error_result_to_exception(refusal)
            return super().query(query, **kwargs)

    stream = events()
    client = RefusingMerges()
    _partitioned_events_target(client, stream)
    with pytest.raises(WarehouseMaterializationError) as raised:
        adapter(client).ingest(
            address=address(),
            resource=stream,
            package=package_for(tmp_path, stream),
            partition_column="metric_date",
            partition_dates=[date(2026, 9, 1)],
        )
    assert raised.value.transient is transient
    assert refusal["message"] in str(raised.value.__cause__), "the reason stays with the error"
    assert client.deleted[-1].startswith("ss-dev-workspace.bronze._segmentstream_ingestion_")


class CreatedMeanwhile(RecordingBigQueryClient):
    """Another step creates the target between this step's lookup and its creation."""

    def __init__(self, existing: bigquery.Table) -> None:
        super().__init__()
        self.existing = existing

    def create_table(self, table: bigquery.Table) -> bigquery.Table:
        name = _table_name(table)
        if name == _table_name(self.existing) and name not in self.tables:
            super().create_table(self.existing)
            raise Conflict(f"Already Exists: Table {name}")
        return super().create_table(table)


def test_a_target_another_step_created_meanwhile_is_written_as_existing(tmp_path: Path) -> None:
    """Days of a wide fan-out find the target missing at once; one creates it, all write it."""

    @resource(schema={"id": "!int64", "metric_date": "!date"})
    def events():
        yield {"id": 1, "metric_date": date(2026, 9, 1)}

    stream = events()
    existing = bigquery.Table(address().qualified_name, schema=_bigquery_schema(stream.schema))
    existing.time_partitioning = bigquery.TimePartitioning(
        type_=bigquery.TimePartitioningType.DAY, field="metric_date"
    )
    client = CreatedMeanwhile(existing)
    adapter(client).ingest(
        address=address(),
        resource=stream,
        package=package_for(tmp_path, stream),
        partition_column="metric_date",
        partition_dates=[date(2026, 9, 1)],
    )
    assert any(q.startswith("MERGE `ss-dev-workspace.bronze.events`") for q in client.queries)

    # The target the other step created is checked as any existing one.
    unpartitioned = bigquery.Table(address().qualified_name, schema=_bigquery_schema(stream.schema))
    again = events()
    with pytest.raises(WarehouseMaterializationError, match="native daily DATE partitioning"):
        adapter(CreatedMeanwhile(unpartitioned)).ingest(
            address=address(),
            resource=again,
            package=package_for(tmp_path / "again", again),
            partition_column="metric_date",
            partition_dates=[date(2026, 9, 1)],
        )


def test_bigquery_adapter_rejects_duplicate_keys_before_commit(tmp_path: Path) -> None:
    @resource(schema={"id": "!int64"}, primary_key=("id",))
    def events():
        yield {"id": 1}
        yield {"id": 1}

    stream = events()
    package = package_for(tmp_path, stream)
    client = RecordingBigQueryClient()
    client.duplicate_keys = True

    with pytest.raises(WarehouseMaterializationError, match="duplicate"):
        adapter(client).ingest(
            address=address(),
            resource=stream,
            package=package,
            partition_column=None,
            partition_dates=None,
        )

    assert client.copies == []
    assert client.deleted[-1].startswith("ss-dev-workspace.bronze._segmentstream_ingestion_")


def test_bigquery_adapter_rejects_null_keys_before_commit(tmp_path: Path) -> None:
    @resource(schema={"id": "int64"}, primary_key=("id",))
    def events():
        yield {"id": None}

    stream = events()
    package = package_for(tmp_path, stream)
    client = RecordingBigQueryClient()
    client.null_keys = True

    with pytest.raises(WarehouseMaterializationError, match="null ingestion primary key"):
        adapter(client).ingest(
            address=address(),
            resource=stream,
            package=package,
            partition_column=None,
            partition_dates=None,
        )

    assert client.copies == []


def test_bigquery_adapter_rejects_rows_outside_the_assigned_partition(
    tmp_path: Path,
) -> None:
    @resource(schema={"id": "!int64", "metric_date": "!date"})
    def events():
        yield {"id": 1, "metric_date": date(2026, 9, 2)}

    stream = events()
    package = package_for(tmp_path, stream)
    client = RecordingBigQueryClient()
    client.outside_partition = True

    with pytest.raises(WarehouseMaterializationError, match="outside the assigned"):
        adapter(client).ingest(
            address=address(),
            resource=stream,
            package=package,
            partition_column="metric_date",
            partition_dates=(date(2026, 9, 1), date(2026, 9, 3)),
        )

    assert not any(query.startswith("MERGE") for query in client.queries)
    assert any(
        "NOT (`metric_date` IN (DATE '2026-09-01', DATE '2026-09-03'))" in query
        for query in client.queries
    )


def test_explicit_additive_schema_allows_only_new_nullable_columns() -> None:
    actual = [bigquery.SchemaField("id", "INT64", mode="REQUIRED")]
    expected = [
        bigquery.SchemaField("id", "INT64", mode="REQUIRED"),
        bigquery.SchemaField("payload", "JSON", mode="NULLABLE"),
    ]

    additions = _schema_additions(
        actual=actual,
        expected=expected,
        evolution=SchemaEvolution.ADDITIVE,
        address=address(),
    )

    assert [field.name for field in additions] == ["payload"]


def test_schema_reconciliation_accepts_bigquery_type_aliases() -> None:
    additions = _schema_additions(
        actual=[
            bigquery.SchemaField("active", "BOOLEAN", mode="REQUIRED"),
            bigquery.SchemaField("count", "INTEGER", mode="REQUIRED"),
            bigquery.SchemaField("ratio", "FLOAT", mode="REQUIRED"),
        ],
        expected=[
            bigquery.SchemaField("active", "BOOL", mode="REQUIRED"),
            bigquery.SchemaField("count", "INT64", mode="REQUIRED"),
            bigquery.SchemaField("ratio", "FLOAT64", mode="REQUIRED"),
        ],
        evolution=SchemaEvolution.ADDITIVE,
        address=address(),
    )

    assert additions == []


@pytest.mark.parametrize(
    ("stored_type", "declared_type"),
    [
        ("NUMERIC", "NUMERIC"),
        ("DECIMAL", "NUMERIC"),
        ("BIGNUMERIC", "BIGNUMERIC"),
        ("BIGDECIMAL", "BIGNUMERIC"),
    ],
)
@pytest.mark.parametrize("mode", ["NULLABLE", "REQUIRED", "REPEATED"])
@pytest.mark.parametrize("evolution", [SchemaEvolution.ADDITIVE, SchemaEvolution.FREEZE])
def test_schema_reconciliation_accepts_omitted_zero_decimal_scale(
    stored_type: str,
    declared_type: str,
    mode: str,
    evolution: SchemaEvolution,
) -> None:
    stored = bigquery.SchemaField.from_api_repr(
        {"name": "units", "type": stored_type, "mode": mode, "precision": "20"}
    )
    declared = bigquery.SchemaField("units", declared_type, mode, precision=20, scale=0)

    assert (
        _schema_additions(
            actual=[stored], expected=[declared], evolution=evolution, address=address()
        )
        == []
    )


@pytest.mark.parametrize("field_type", ["NUMERIC", "BIGNUMERIC"])
@pytest.mark.parametrize(
    ("stored_precision", "stored_scale", "declared_scale"),
    [(20, None, 1), (20, 1, 0), (19, None, 0), (None, None, 0)],
)
def test_schema_reconciliation_rejects_decimal_constraint_changes(
    field_type: str,
    stored_precision: int | None,
    stored_scale: int | None,
    declared_scale: int,
) -> None:
    with pytest.raises(WarehouseMaterializationError, match="changed: units"):
        _schema_additions(
            actual=[
                bigquery.SchemaField(
                    "units", field_type, precision=stored_precision, scale=stored_scale
                )
            ],
            expected=[
                bigquery.SchemaField("units", field_type, precision=20, scale=declared_scale)
            ],
            evolution=SchemaEvolution.ADDITIVE,
            address=address(),
        )


@pytest.mark.parametrize(
    ("actual", "expected", "evolution", "difference"),
    [
        (
            [bigquery.SchemaField("id", "INT64")],
            [bigquery.SchemaField("id", "INT64"), bigquery.SchemaField("new", "STRING")],
            SchemaEvolution.FREEZE,
            "added: new",
        ),
        (
            [bigquery.SchemaField("id", "INT64")],
            [bigquery.SchemaField("id", "STRING")],
            SchemaEvolution.ADDITIVE,
            "changed: id",
        ),
        (
            [bigquery.SchemaField("id", "INT64"), bigquery.SchemaField("old", "STRING")],
            [bigquery.SchemaField("id", "INT64")],
            SchemaEvolution.ADDITIVE,
            "removed: old",
        ),
        (
            [bigquery.SchemaField("id", "INT64")],
            [
                bigquery.SchemaField("id", "INT64"),
                bigquery.SchemaField("required", "STRING", mode="REQUIRED"),
            ],
            SchemaEvolution.ADDITIVE,
            "new required: required",
        ),
    ],
)
def test_schema_reconciliation_rejects_incompatible_changes(
    actual: list[bigquery.SchemaField],
    expected: list[bigquery.SchemaField],
    evolution: SchemaEvolution,
    difference: str,
) -> None:
    with pytest.raises(WarehouseMaterializationError, match=difference):
        _schema_additions(
            actual=actual,
            expected=expected,
            evolution=evolution,
            address=address(),
        )


class UndroppableStagingClient(RecordingBigQueryClient):
    """Its staging tables cannot be deleted: the service account may not."""

    def delete_table(self, name: str, *, not_found_ok: bool) -> None:
        from google.api_core.exceptions import Forbidden

        raise Forbidden(f"Access Denied: Table {name}")


def test_an_ingestion_keeps_its_own_outcome_when_its_staging_cannot_be_dropped(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A retryable failure stays retryable, and a committed ingestion stands; the staging table
    expires on its own, and its failed drop is logged apart."""
    from segmentstream.engine.runner import PublicationUnavailable

    @resource(schema={"id": "!int64"}, primary_key=("id",))
    def events():
        yield {"id": 1}

    unavailable = PublicationUnavailable("No publication seat came free in time")

    @contextmanager
    def unavailable_publication():
        raise unavailable
        yield

    client = UndroppableStagingClient()
    stream = events()
    with pytest.raises(PublicationUnavailable) as raised:
        adapter(client).ingest(
            address=address(),
            resource=stream,
            package=package_for(tmp_path / "first", stream),
            partition_column=None,
            partition_dates=None,
            publishing=unavailable_publication,
        )
    assert raised.value is unavailable and raised.value.transient
    assert "Could not drop ingestion staging table" in caplog.text
    caplog.clear()
    stream = events()
    result = adapter(client).ingest(
        address=address(),
        resource=stream,
        package=package_for(tmp_path / "second", stream),
        partition_column=None,
        partition_dates=None,
    )
    assert result.row_count == 1 and client.copies[-1][1] == address().qualified_name
    assert "Could not drop ingestion staging table" in caplog.text


def test_a_staging_drop_inside_a_leg_keeps_to_the_legs_ending_deadline(caplog) -> None:
    """Inside a leg (a deadline in force), BigQuery answering every drop with a 503 holds the
    worker for the cleanup's 30 seconds at most, each request without the client's own retry;
    outside one (the Dagster path) the drop goes as it always has, under the client's retry."""
    from google.api_core.exceptions import ServiceUnavailable

    from segmentstream import _deadline
    from segmentstream.warehouse._leg import CLEANUP_SECONDS

    class Clock:
        now = 50.0

        def __call__(self) -> float:
            return self.now

        def sleep(self, seconds: float) -> None:
            self.now += seconds

    clock = Clock()
    sent: list[dict[str, object]] = []

    class Unreachable(RecordingBigQueryClient):
        def delete_table(self, name: str, *, not_found_ok: bool, **options: object) -> None:
            sent.append(options)
            raise ServiceUnavailable("Service Unavailable")

    staging = address()
    leg = _deadline.Deadline(clock() + 600.0, clock, clock.sleep, end=clock() + 700.0)
    with _deadline.within(leg):
        adapter(Unreachable()).drop_staging(staging)
    assert clock() <= 50.0 + CLEANUP_SECONDS
    assert len(sent) > 2 and all(options["retry"] is None for options in sent)
    assert "expires on its own" in caplog.text

    sent.clear()
    adapter(Unreachable()).drop_staging(staging)
    assert sent == [{}], "outside a leg, the client's own retry, as before"
