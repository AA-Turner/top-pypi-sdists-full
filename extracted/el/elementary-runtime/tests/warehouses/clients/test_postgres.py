from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy.engine import URL
from typing_extensions import override

from elementary_runtime.warehouses import (
    PostgresClient,
    PostgresConnectionParams,
    WarehouseAuthenticationError,
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
)

from ._support import DriverError, timeout_sql

TUNNEL_BIND = ("127.0.0.1", 54329)


def postgres_client(**overrides: object) -> PostgresClient:
    values: dict[str, object] = {
        "host": "db.internal",
        "user": "u",
        "dbname": "analytics",
    }
    values.update(overrides)
    return PostgresClient(PostgresConnectionParams(**values))  # type: ignore[arg-type]


class TestConnectionParams:
    def test_password_is_absent_from_repr(self) -> None:
        params = PostgresConnectionParams(
            host="db.internal", user="u", dbname="analytics", password="pg-secret"
        )

        assert "pg-secret" not in repr(params)

    def test_defaults(self) -> None:
        params = PostgresConnectionParams(
            host="db.internal", user="u", dbname="analytics"
        )

        assert params.port == 5432
        assert params.sslmode is None
        assert params.database_name == "analytics"
        assert params.schema_name is None

    def test_schema_is_exposed_when_set(self) -> None:
        params = PostgresConnectionParams(
            host="db.internal", user="u", dbname="analytics", db_schema="public"
        )

        assert params.schema_name == "public"


class TestConnectionUrl:
    def test_url_uses_psycopg2_and_carries_connect_timeout(self) -> None:
        client = postgres_client(password="pg-secret", connect_timeout_seconds=7)

        url = client._get_connection_url()

        assert isinstance(url, URL)
        assert url.drivername == "postgresql+psycopg2"
        assert url.host == "db.internal"
        assert url.port == 5432
        assert url.database == "analytics"
        assert url.query["connect_timeout"] == "7"
        assert "sslmode" not in url.query
        assert client.user == "u"

    def test_sslmode_is_included_when_set(self) -> None:
        url = postgres_client(sslmode="require")._get_connection_url()

        assert isinstance(url, URL)
        assert url.query["sslmode"] == "require"


class TestStatementTimeout:
    def test_timeouts_are_supported(self) -> None:
        assert postgres_client().supports_statement_timeout

    def test_sets_the_statement_timeout_in_milliseconds(self) -> None:
        assert timeout_sql(postgres_client(), timedelta(seconds=30)) == [
            "SET statement_timeout TO 30000"
        ]

    def test_sub_second_timeouts_truncate_rather_than_round_up(self) -> None:
        assert timeout_sql(postgres_client(), timedelta(milliseconds=1500)) == [
            "SET statement_timeout TO 1500"
        ]


class TestErrorClassification:
    @pytest.mark.parametrize(
        ("message", "error_type"),
        [
            (
                "password authentication failed for user",
                WarehouseAuthenticationError,
            ),
            ("permission denied for table orders", WarehousePermissionError),
            (
                "canceling statement due to statement timeout",
                WarehouseQueryTimeoutError,
            ),
        ],
    )
    def test_classifies_error(self, message: str, error_type: type[Exception]) -> None:
        classified = postgres_client()._classify_error(DriverError(message))

        assert isinstance(classified, error_type)


class TestEndpointHooks:
    class TunnelledClient(PostgresClient):
        @override
        def _resolve_endpoint(self) -> tuple[str, int]:
            return TUNNEL_BIND

    def test_endpoint_can_be_redirected(self) -> None:
        client = self.TunnelledClient(
            PostgresConnectionParams(host="db.internal", user="u", dbname="analytics")
        )

        url = client._get_connection_url()

        assert isinstance(url, URL)
        assert url.host == TUNNEL_BIND[0]
        assert url.port == TUNNEL_BIND[1]
