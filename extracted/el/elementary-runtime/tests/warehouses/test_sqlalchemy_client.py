from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import event, text
from sqlalchemy.engine import URL
from sqlalchemy.pool import QueuePool
from typing_extensions import override

from elementary_runtime.warehouses import (
    BaseConnectionParams,
    ElementaryComponent,
    EngineSettings,
    PostgresConnectionParams,
    SQLAlchemyWarehouseClient,
    WarehouseStatement,
)


class SqliteWarehouseClient(SQLAlchemyWarehouseClient):
    def __init__(
        self,
        params: BaseConnectionParams,
        database_path: Path,
        *,
        component: ElementaryComponent = ElementaryComponent.RUNTIME,
        engine_settings: EngineSettings | None = None,
    ) -> None:
        super().__init__(params, component=component, engine_settings=engine_settings)
        self._database_path = database_path

    @property
    def warehouse(self) -> str:
        return "sqlite"

    def _get_connection_url(self) -> URL | str:
        return f"sqlite:///{self._database_path}"


def make_client(database_path: Path, **kwargs: object) -> SqliteWarehouseClient:
    params = PostgresConnectionParams(host="warehouse", user="u", dbname="analytics")
    component = kwargs.get("component", ElementaryComponent.RUNTIME)
    engine_settings = kwargs.get("engine_settings")
    assert isinstance(component, ElementaryComponent)
    assert engine_settings is None or isinstance(engine_settings, EngineSettings)
    return SqliteWarehouseClient(
        params, database_path, component=component, engine_settings=engine_settings
    )


@pytest.fixture
def sqlite_client(tmp_path: Path) -> Iterator[SqliteWarehouseClient]:
    client = make_client(tmp_path / "warehouse.db")
    with client:
        yield client


def seed_orders(client: SqliteWarehouseClient, row_count: int) -> None:
    with client.connect() as conn:
        conn.execute(text("create table orders (id integer, label text)"))
        for index in range(row_count):
            conn.execute(
                text("insert into orders values (:id, :label)"),
                {"id": index, "label": f"row-{index}"},
            )
        conn.commit()


def observe_statements(client: SqliteWarehouseClient) -> list[str]:
    observed: list[str] = []
    assert client._engine is not None

    def record(
        conn: object,
        cursor: object,
        statement: str,
        parameters: object,
        context: object,
        executemany: bool,
    ) -> None:
        observed.append(statement)

    event.listen(client._engine, "after_cursor_execute", record)
    return observed


class TestRunQuery:
    def test_returns_a_frame_with_the_selected_columns(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        seed_orders(sqlite_client, 3)

        frame = sqlite_client.run_query("select id, label from orders order by id")

        assert list(frame.columns) == ["id", "label"]
        assert frame["label"].tolist() == ["row-0", "row-1", "row-2"]

    def test_returns_an_empty_frame_with_columns_when_there_are_no_rows(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        seed_orders(sqlite_client, 0)

        frame = sqlite_client.run_query("select id, label from orders")

        assert frame.empty
        assert list(frame.columns) == ["id", "label"]

    def test_bound_parameters_are_passed_through(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        seed_orders(sqlite_client, 5)

        frame = sqlite_client.run_query(
            "select id from orders where id >= :floor order by id", {"floor": 3}
        )

        assert frame["id"].tolist() == [3, 4]

    def test_a_timeout_is_ignored_when_the_warehouse_cannot_apply_one(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        seed_orders(sqlite_client, 1)

        frame = sqlite_client.run_query(
            "select id from orders", timeout=timedelta(seconds=30)
        )

        assert len(frame) == 1

    def test_a_query_type_the_warehouse_cannot_tag_is_rejected(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        seed_orders(sqlite_client, 1)

        with pytest.raises(NotImplementedError):
            sqlite_client.run_query(
                "select id from orders",
                elementary_query_type="table_row_count",
            )

    def test_non_executable_queries_are_rejected(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        with pytest.raises(TypeError, match="executable SQL statement"):
            sqlite_client.run_query(1)  # type: ignore[arg-type]


class TestRunQueryChunks:
    def test_rows_arrive_in_chunks_of_the_requested_size(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        seed_orders(sqlite_client, 5)

        chunks = list(
            sqlite_client.run_query_chunks(
                "select id from orders order by id", chunk_size=2
            )
        )

        assert [len(chunk) for chunk in chunks] == [2, 2, 1]
        assert all(list(chunk.columns) == ["id"] for chunk in chunks)

    def test_a_non_positive_chunk_size_is_rejected(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        seed_orders(sqlite_client, 1)

        with pytest.raises(ValueError, match="chunk_size must be positive"):
            list(sqlite_client.run_query_chunks("select id from orders", chunk_size=0))


class TestStreamQueryChunksToCsv:
    def test_writes_one_header_across_several_chunks(
        self, sqlite_client: SqliteWarehouseClient, tmp_path: Path
    ) -> None:
        seed_orders(sqlite_client, 5)
        output = tmp_path / "orders.csv"

        wrote_rows = sqlite_client.stream_query_chunks_to_csv(
            "select id from orders order by id", output, chunk_size=2
        )

        lines = output.read_text().splitlines()
        assert wrote_rows
        assert lines[0] == "id"
        assert lines[1:] == ["0", "1", "2", "3", "4"]

    def test_reports_no_rows_and_writes_nothing_for_an_empty_result(
        self, sqlite_client: SqliteWarehouseClient, tmp_path: Path
    ) -> None:
        seed_orders(sqlite_client, 0)
        output = tmp_path / "orders.csv"

        wrote_rows = sqlite_client.stream_query_chunks_to_csv(
            "select id from orders", output
        )

        assert not wrote_rows
        assert not output.exists()

    def test_each_chunk_can_be_transformed(
        self, sqlite_client: SqliteWarehouseClient, tmp_path: Path
    ) -> None:
        seed_orders(sqlite_client, 3)
        output = tmp_path / "orders.csv"

        sqlite_client.stream_query_chunks_to_csv(
            "select id from orders order by id",
            output,
            lambda chunk: chunk.rename(columns={"id": "order_id"}),
        )

        assert output.read_text().splitlines()[0] == "order_id"


class TestExecuteStatements:
    def test_statements_run_in_order_on_one_connection(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        observed = observe_statements(sqlite_client)

        sqlite_client.execute_statements(
            [
                WarehouseStatement("create table totals (value integer)"),
                WarehouseStatement("insert into totals values (7)"),
            ]
        )

        assert [statement.splitlines()[0] for statement in observed] == [
            "create table totals (value integer)",
            "insert into totals values (7)",
        ]

    def test_an_empty_sequence_never_opens_a_connection(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        observed = observe_statements(sqlite_client)

        sqlite_client.execute_statements([])

        assert observed == []


class TestFetchColumns:
    def test_column_names_are_lowercased(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        with sqlite_client.connect() as conn:
            conn.execute(text("create table shipments (ID integer, Label text)"))
            conn.commit()

        assert sqlite_client.fetch_columns("main", "SHIPMENTS") == ["id", "label"]


class TestMetadataComment:
    def test_every_query_is_attributed_to_the_runtime(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        observed = observe_statements(sqlite_client)

        sqlite_client.run_query("select 1 as one")

        assert any('"elementary_component": "RUNTIME"' in s for s in observed)

    def test_the_component_is_configurable(self, tmp_path: Path) -> None:
        client = make_client(
            tmp_path / "warehouse.db", component=ElementaryComponent.CLOUD
        )

        with client:
            observed = observe_statements(client)
            client.run_query("select 1 as one")

        assert any('"elementary_component": "CLOUD"' in s for s in observed)


class TestLifecycle:
    def test_the_engine_is_built_on_enter_and_disposed_on_exit(
        self, tmp_path: Path
    ) -> None:
        client = make_client(tmp_path / "warehouse.db")

        assert client._engine is None
        with client as opened:
            assert opened is client
            assert client._engine is not None
        assert not client._is_open

    def test_a_query_opens_the_client_on_demand(self, tmp_path: Path) -> None:
        client = make_client(tmp_path / "warehouse.db")

        frame = client.run_query("select 1 as one")

        assert frame["one"].tolist() == [1]
        client.close()

    def test_pool_settings_reach_the_engine(self, tmp_path: Path) -> None:
        client = make_client(
            tmp_path / "warehouse.db",
            engine_settings=EngineSettings(pool_size=3, max_overflow=1),
        )

        with client:
            assert client._engine is not None
            pool = client._engine.pool
            assert isinstance(pool, QueuePool)
            assert pool.size() == 3

    def test_a_subclass_can_wrap_open_and_close_to_manage_resources(
        self, tmp_path: Path
    ) -> None:
        class ResourceClient(SqliteWarehouseClient):
            def __init__(
                self,
                params: BaseConnectionParams,
                database_path: Path,
            ) -> None:
                super().__init__(params, database_path)
                self.events: list[str] = []

            @override
            def open(self) -> None:
                self.events.append("tunnel opened")
                super().open()

            @override
            def close(self) -> None:
                super().close()
                self.events.append("tunnel closed")

        client = ResourceClient(
            PostgresConnectionParams(host="h", user="u", dbname="d"),
            tmp_path / "warehouse.db",
        )

        with client:
            assert client.events == ["tunnel opened"]
            assert client._engine is not None

        assert client.events == ["tunnel opened", "tunnel closed"]


class TestCheckConnection:
    def test_reports_success_when_a_trivial_query_runs(
        self, sqlite_client: SqliteWarehouseClient
    ) -> None:
        assert sqlite_client.check_connection()

    def test_reports_failure_after_exhausting_retries(self, tmp_path: Path) -> None:
        attempts = 0

        class BrokenClient(SqliteWarehouseClient):
            def run_query(self, *args: object, **kwargs: object) -> pd.DataFrame:
                nonlocal attempts
                attempts += 1
                raise RuntimeError("warehouse unreachable")

        client = BrokenClient(
            PostgresConnectionParams(host="h", user="u", dbname="d"),
            tmp_path / "warehouse.db",
        )

        assert not client.check_connection()
        assert attempts == 3
