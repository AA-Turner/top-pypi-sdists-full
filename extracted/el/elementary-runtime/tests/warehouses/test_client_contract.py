from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import pytest

from elementary_runtime.warehouses import BaseConnectionParams, WarehouseClient


@dataclass(frozen=True)
class FakeConnectionParams(BaseConnectionParams):
    project: str

    @property
    def database_name(self) -> str:
        return self.project

    @property
    def schema_name(self) -> str | None:
        return None


class FakeWarehouseClient(WarehouseClient):
    def __init__(self, params: FakeConnectionParams, environment: str) -> None:
        super().__init__(params)
        self.environment = environment

    @property
    def warehouse(self) -> str:
        return "bigquery"

    @property
    def concurrency_supported(self) -> bool:
        return False

    def run_query(self, *args: object, **kwargs: object) -> pd.DataFrame:
        frame: pd.DataFrame = pd.DataFrame({"one": [1]})
        return frame


class TestForeignClient:
    def test_a_foreign_client_needs_nothing_from_this_package_but_the_abc(
        self,
    ) -> None:
        client = FakeWarehouseClient(FakeConnectionParams(project="analytics"), "prod")

        with client as opened:
            assert isinstance(opened, WarehouseClient)
            assert opened.warehouse == "bigquery"
            assert opened.database_name == "analytics"
            assert opened.schema_name is None
            assert not opened.concurrency_supported
            assert not opened.supports_statement_timeout

    def test_the_inherited_surface_still_works(self) -> None:
        client = FakeWarehouseClient(FakeConnectionParams(project="analytics"), "prod")

        assert client.check_connection()

    def test_optional_capabilities_are_refused_rather_than_faked(self) -> None:
        client = FakeWarehouseClient(FakeConnectionParams(project="analytics"), "prod")

        with pytest.raises(NotImplementedError):
            list(client.run_query_chunks("select 1"))
        with pytest.raises(NotImplementedError):
            client.fetch_columns("analytics", "orders")
