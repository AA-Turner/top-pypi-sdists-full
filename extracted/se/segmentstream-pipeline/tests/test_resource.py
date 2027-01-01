from contextlib import nullcontext
from datetime import date
from types import SimpleNamespace
from typing import Any

import dagster as dg
import ibis
import pytest

from segmentstream import (
    RelationAddress,
    WarehouseMaterializationError,
    WarehouseResource,
)
from segmentstream.warehouse import _resource


class RecordingBackend:
    def __init__(self) -> None:
        self.namespaces: list[dict[str, Any]] = []
        self.tables: list[tuple[str, str]] = []
        self.created: list[dict[str, Any]] = []
        self.executions: list[tuple[object, int | None]] = []
        self.disconnected = False
        self.raw_queries: list[str] = []
        self.dropped: list[dict[str, Any]] = []
        self.client = RecordingClient()

    def create_database(self, name: str, **values: Any) -> None:
        self.namespaces.append({"name": name, **values})

    def table(self, name: str, *, database: str) -> ibis.expr.types.Table:
        self.tables.append((database, name))
        return ibis.table({"id": "int64"}, name=name)

    def create_table(self, name: str, **values: Any) -> ibis.expr.types.Table:
        self.created.append({"name": name, **values})
        return ibis.table(values["obj"].schema(), name=name)

    def execute(self, expression: object, *, limit: int | None) -> int:
        self.executions.append((expression, limit))
        return 42

    def disconnect(self) -> None:
        self.disconnected = True

    def raw_sql(self, query: str) -> None:
        self.raw_queries.append(query)

    def drop_table(self, name: str, **values: Any) -> None:
        self.dropped.append({"name": name, **values})


class MissingTableError(Exception):
    code = 404


class RecordingClient:
    def __init__(self) -> None:
        self.table: object | None = None

    def get_table(self, _name: str) -> object:
        if self.table is None:
            raise MissingTableError
        return self.table


def resource() -> WarehouseResource:
    return WarehouseResource(
        engine="bigquery",
        catalog="ss-dev-workspace",
        default_namespace="workspace_data",
        location="EU",
    )


def test_resource_connects_lazily_and_reuses_the_backend(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backend = RecordingBackend()
    connections: list[str] = []

    def connect(configuration: object) -> RecordingBackend:
        connections.append(str(configuration))
        return backend

    monkeypatch.setattr(_resource, "_connect_bigquery", connect)
    warehouse = resource()

    assert connections == []
    assert warehouse.backend is backend
    assert warehouse.backend is backend
    assert len(connections) == 1


def test_resource_loads_and_replaces_tables(monkeypatch: pytest.MonkeyPatch) -> None:
    backend = RecordingBackend()
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _configuration: backend)
    warehouse = resource()
    expression = ibis.table({"id": "int64", "amount": "float64"}, name="orders")
    address = RelationAddress(
        catalog="ss-dev-workspace",
        namespace="analytics",
        name="normalized_orders",
    )

    loaded = warehouse.table(namespace="raw", name="orders")
    created = warehouse.replace_table(address=address, expression=expression)

    assert isinstance(loaded, ibis.expr.types.Table)
    assert isinstance(created, ibis.expr.types.Table)
    assert backend.tables == [("raw", "orders")]
    assert backend.namespaces == [
        {
            "name": "analytics",
            "catalog": "ss-dev-workspace",
            "force": True,
            "location": "EU",
        }
    ]
    assert backend.created == [
        {
            "name": "normalized_orders",
            "obj": expression,
            "database": "analytics",
            "overwrite": True,
        }
    ]


def test_resource_creates_a_native_daily_partitioned_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backend = RecordingBackend()
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _configuration: backend)
    warehouse = resource()
    address = warehouse.address(namespace="analytics", name="daily_orders")
    expression = ibis.table(
        {"id": "int64", "event_date": "date"},
        name="orders",
    )

    warehouse.replace_date_partitions(
        address=address,
        expression=expression,
        partition_column="event_date",
        partition_dates=(
            date(2026, 8, 1),
            date(2026, 8, 2),
            date(2026, 8, 3),
        ),
    )

    assert len(backend.created) == 1
    created = backend.created[0]
    assert created["name"] == "daily_orders"
    assert created["database"] == "analytics"
    assert created["overwrite"] is False
    assert created["partition_by"] == ["event_date"]
    assert "DATE(2026, 8, 1)" in ibis.to_sql(created["obj"], dialect="bigquery")
    assert "DATE(2026, 8, 3)" in ibis.to_sql(created["obj"], dialect="bigquery")


def test_resource_atomically_replaces_existing_daily_partitions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backend = RecordingBackend()
    backend.client.table = SimpleNamespace(
        time_partitioning=SimpleNamespace(field="event_date", type_="DAY"),
        schema=[SimpleNamespace(name="event_date", field_type="DATE")],
    )
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _configuration: backend)
    monkeypatch.setattr(_resource, "uuid4", lambda: SimpleNamespace(hex="abc123"))
    warehouse = resource()

    warehouse.replace_date_partitions(
        address=warehouse.address(namespace="analytics", name="daily_orders"),
        expression=ibis.table(
            {"id": "int64", "event_date": "date"},
            name="orders",
        ),
        partition_column="event_date",
        partition_dates=(
            date(2026, 8, 1),
            date(2026, 8, 2),
            date(2026, 8, 3),
        ),
    )

    assert backend.created[0]["name"] == "_segmentstream_daily_orders_abc123"
    assert backend.created[0]["overwrite"] is False
    assert backend.raw_queries == [
        "MERGE `ss-dev-workspace.analytics.daily_orders` AS target\n"
        "USING `ss-dev-workspace.analytics._segmentstream_daily_orders_abc123` AS source\n"
        "ON FALSE\n"
        "WHEN NOT MATCHED BY SOURCE\n"
        "  AND target.`event_date` IN (DATE '2026-08-01', DATE '2026-08-02', "
        "DATE '2026-08-03') THEN DELETE\n"
        "WHEN NOT MATCHED\n"
        "  AND source.`event_date` IN (DATE '2026-08-01', DATE '2026-08-02', "
        "DATE '2026-08-03') THEN\n"
        "  INSERT (`id`, `event_date`)\n"
        "  VALUES (source.`id`, source.`event_date`);"
    ]
    assert backend.dropped == [
        {
            "name": "_segmentstream_daily_orders_abc123",
            "database": "analytics",
            "force": True,
        }
    ]


def test_with_publication_jobs_the_partition_merge_runs_under_their_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The engine's commit: older jobs first, then the MERGE as a query job of its own id."""
    backend = RecordingBackend()
    backend.client.table = SimpleNamespace(
        time_partitioning=SimpleNamespace(field="event_date", type_="DAY"),
        schema=[SimpleNamespace(name="event_date", field_type="DATE")],
    )
    calls: list[tuple[str, str]] = []

    class Job:
        state = "DONE"

        def result(self) -> list[object]:
            return []

    def get_job(job_id: str, *, location: str | None) -> Job:
        calls.append(("waited", job_id))
        return Job()

    def query(sql: str, *, location: str | None, job_id: str, job_retry: object) -> Job:
        calls.append(("submitted", job_id))
        assert sql.startswith("MERGE `ss-dev-workspace.analytics.daily_orders`")
        assert job_retry is None
        return Job()

    backend.client.get_job = get_job  # type: ignore[attr-defined]
    backend.client.query = query  # type: ignore[attr-defined]
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _configuration: backend)
    ended: list[str] = []
    jobs = SimpleNamespace(
        prior=lambda: (("older_m0", "EU"),),
        next_id=lambda location: "newer_m0",
        ended=ended.append,
    )
    warehouse = resource()
    warehouse.replace_date_partitions(
        address=warehouse.address(namespace="analytics", name="daily_orders"),
        expression=ibis.table({"id": "int64", "event_date": "date"}, name="orders"),
        partition_column="event_date",
        partition_dates=(date(2026, 8, 1),),
        publishing=lambda: nullcontext(jobs),
    )
    assert calls == [("waited", "older_m0"), ("submitted", "newer_m0")]
    assert ended == ["newer_m0"], "a commit that succeeded is known to have ended"
    assert backend.raw_queries == [], "not through Ibis, which names its own jobs"


def test_resource_rejects_an_incompatible_existing_partitioned_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backend = RecordingBackend()
    backend.client.table = SimpleNamespace(
        time_partitioning=SimpleNamespace(field="created_at", type_="DAY"),
        schema=[SimpleNamespace(name="created_at", field_type="TIMESTAMP")],
    )
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _configuration: backend)
    warehouse = resource()

    with pytest.raises(WarehouseMaterializationError, match="native daily DATE"):
        warehouse.replace_date_partitions(
            address=warehouse.address(namespace="analytics", name="daily_orders"),
            expression=ibis.table(
                {"event_date": "date"},
                name="orders",
            ),
            partition_column="event_date",
            partition_dates=(date(2026, 8, 1),),
        )


@pytest.mark.parametrize("outcome", ["compatible", "incompatible", "missing", "forbidden"])
def test_concurrent_table_creation_still_writes_our_partition(monkeypatch, outcome):
    from google.api_core.exceptions import Conflict, Forbidden

    backend = RecordingBackend()
    create = backend.create_table
    error = Forbidden("Denied") if outcome == "forbidden" else Conflict("Already Exists")

    def create_with_race(name, **values):
        if name == "daily_orders":
            if outcome in {"compatible", "incompatible"}:
                backend.client.table = SimpleNamespace(
                    time_partitioning=SimpleNamespace(
                        field="event_date" if outcome == "compatible" else "wrong_column",
                        type_="DAY",
                    ),
                    schema=[SimpleNamespace(name="event_date", field_type="DATE")],
                )
            raise error
        return create(name, **values)

    monkeypatch.setattr(backend, "create_table", create_with_race)
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _: backend)
    warehouse = resource()
    arguments = dict(
        address=warehouse.address(namespace="analytics", name="daily_orders"),
        expression=ibis.table({"id": "int64", "event_date": "date"}, name="orders"),
        partition_column="event_date",
        partition_dates=(date(2026, 9, 3),),
    )
    if outcome != "compatible":
        with pytest.raises(WarehouseMaterializationError) as raised:
            warehouse.replace_date_partitions(**arguments)
        if outcome != "incompatible":
            assert raised.value.__cause__ is error
        assert backend.raw_queries == []
        return

    result = warehouse.replace_date_partitions(**arguments)
    assert isinstance(result, ibis.expr.types.Table)
    assert len(backend.created) == 1  # Stage this worker's rows, not another target create.
    staged = backend.created[0]
    assert staged["name"].startswith("_segmentstream_daily_orders_")
    assert "DATE(2026, 9, 3)" in ibis.to_sql(staged["obj"], dialect="bigquery")
    assert len(backend.raw_queries) == 1
    query = backend.raw_queries[0]
    assert query.startswith("MERGE `ss-dev-workspace.analytics.daily_orders`")
    assert "AND target.`event_date` IN (DATE '2026-09-03')" in query
    assert "2026-09-04" not in query
    assert "AND source.`event_date` IN (DATE '2026-09-03') THEN" in query
    assert "INSERT (`id`, `event_date`)" in query
    assert backend.dropped[0]["name"] == staged["name"]


@pytest.mark.parametrize("selected", [(), (date(2026, 1, 3), date(2026, 1, 1), date(2026, 1, 3))])
def test_partition_replacement_preserves_gaps_and_empty_selection(monkeypatch, selected):
    backend = RecordingBackend()
    backend.client.table = SimpleNamespace(
        time_partitioning=SimpleNamespace(field="event_date", type_="DAY"),
        schema=[SimpleNamespace(name="event_date", field_type="DATE")],
    )
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _: backend)
    warehouse = resource()
    # An empty expression must still clear selected dates from an existing target.
    expression = ibis.table({"event_date": "date"}, name="orders").filter(ibis.literal(False))
    for _ in range(2):  # Retrying uses the same exact replacement scope.
        warehouse.replace_date_partitions(
            address=warehouse.address(name="orders"),
            expression=expression,
            partition_column="event_date",
            partition_dates=selected,
        )
    if not selected:
        assert backend.namespaces == []
        assert backend.created == []
        assert backend.raw_queries == []
        return
    assert len(backend.raw_queries) == 2
    assert len(backend.dropped) == 2
    for query in backend.raw_queries:
        assert "target.`event_date` IN (DATE '2026-01-01', DATE '2026-01-03') THEN DELETE" in query
        assert "source.`event_date` IN (DATE '2026-01-01', DATE '2026-01-03') THEN" in query
        assert "2026-01-02" not in query


@pytest.mark.parametrize("invalid", ["2026-01-01", None, 1])
def test_invalid_partition_dates_fail_before_warehouse_access(monkeypatch, invalid):
    backend = RecordingBackend()
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _: backend)
    warehouse = resource()
    with pytest.raises(WarehouseMaterializationError, match="datetime.date"):
        warehouse.replace_date_partitions(
            address=warehouse.address(name="orders"),
            expression=ibis.table({"day": "date"}),
            partition_column="day",
            partition_dates=[invalid],
        )
    assert backend.namespaces == []
    assert backend.created == []


def test_resource_ensures_each_namespace_once_per_execution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backend = RecordingBackend()
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _configuration: backend)
    warehouse = resource()

    warehouse.ensure_namespace("bronze")
    warehouse.ensure_namespace("bronze")
    warehouse.ensure_namespace("silver")

    assert [item["name"] for item in backend.namespaces] == ["bronze", "silver"]
    warehouse.teardown_after_execution(dg.build_init_resource_context())
    warehouse.ensure_namespace("bronze")
    assert [item["name"] for item in backend.namespaces] == [
        "bronze",
        "silver",
        "bronze",
    ]


def test_resource_rejects_non_ibis_materializations() -> None:
    warehouse = resource()
    address = warehouse.address(name="orders")

    with pytest.raises(WarehouseMaterializationError, match="Ibis table expression"):
        warehouse.replace_table(address=address, expression=[{"id": 1}])  # type: ignore[arg-type]


def test_resource_bounds_explicit_execution_limits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backend = RecordingBackend()
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _configuration: backend)
    warehouse = resource()
    expression = ibis.literal(1)

    assert warehouse.execute(expression, limit=1) == 42
    assert backend.executions == [(expression, 1)]
    with pytest.raises(ValueError, match="must be positive"):
        warehouse.execute(expression, limit=0)


def test_resource_disconnects_and_drops_cached_backend(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = RecordingBackend()
    second = RecordingBackend()
    backends = iter((first, second))
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _configuration: next(backends))
    warehouse = resource()

    assert warehouse.backend is first
    warehouse.teardown_after_execution(dg.build_init_resource_context())
    assert first.disconnected is True
    assert warehouse.backend is second


def test_a_failed_merge_keeps_its_own_failure_when_its_staging_cannot_be_dropped(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Without a publication too: the merge's transient failure decides, not the drop's."""
    from google.api_core.exceptions import Forbidden, ServiceUnavailable

    from segmentstream.warehouse._errors import TransientWarehouseError

    backend = RecordingBackend()
    backend.client.table = SimpleNamespace(
        time_partitioning=SimpleNamespace(field="event_date", type_="DAY"),
        schema=[SimpleNamespace(name="event_date", field_type="DATE")],
    )

    def merge(query: str) -> None:
        raise ServiceUnavailable("Service unavailable.")

    def drop(name: str, **values: Any) -> None:
        raise Forbidden("Access Denied")

    backend.raw_sql = merge  # type: ignore[method-assign]
    backend.drop_table = drop  # type: ignore[method-assign]
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda _configuration: backend)
    warehouse = resource()
    with pytest.raises(TransientWarehouseError) as raised:
        warehouse.replace_date_partitions(
            address=warehouse.address(namespace="analytics", name="daily_orders"),
            expression=ibis.table({"id": "int64", "event_date": "date"}, name="orders"),
            partition_column="event_date",
            partition_dates=(date(2026, 8, 1),),
        )
    assert isinstance(raised.value.__cause__, ServiceUnavailable)
    assert backend.created[0]["options"]["expiration_timestamp"], "it expires on its own"
    assert "Could not drop warehouse staging table" in caplog.text
