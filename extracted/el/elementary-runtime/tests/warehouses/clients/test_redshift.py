from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy.engine import URL
from typing_extensions import override

from elementary_runtime.warehouses import (
    PostgresConnectionParams,
    RedshiftClient,
    RedshiftConnectionParams,
    WarehouseAuthenticationError,
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
)

from ._support import DriverError, timeout_sql

TUNNEL_BIND = ("127.0.0.1", 54329)


def redshift_client(**overrides: object) -> RedshiftClient:
    values: dict[str, object] = {
        "host": "cluster.redshift.amazonaws.com",
        "user": "u",
        "dbname": "analytics",
    }
    values.update(overrides)
    return RedshiftClient(RedshiftConnectionParams(**values))  # type: ignore[arg-type]


class TestConnectionParams:
    def test_password_is_absent_from_repr(self) -> None:
        params = RedshiftConnectionParams(
            host="cluster.redshift.amazonaws.com",
            user="u",
            dbname="analytics",
            password="rs-secret",
        )

        assert "rs-secret" not in repr(params)

    def test_defaults_to_verified_tls(self) -> None:
        params = RedshiftConnectionParams(
            host="cluster.redshift.amazonaws.com", user="u", dbname="analytics"
        )

        assert params.port == 5439
        assert params.sslmode == "verify-ca"

    def test_schema_is_exposed_when_set(self) -> None:
        params = RedshiftConnectionParams(
            host="cluster.redshift.amazonaws.com",
            user="u",
            dbname="analytics",
            db_schema="public",
        )

        assert params.database_name == "analytics"
        assert params.schema_name == "public"

    def test_is_not_a_postgres_params_subclass(self) -> None:
        params = RedshiftConnectionParams(
            host="cluster.redshift.amazonaws.com", user="u", dbname="analytics"
        )

        assert not isinstance(params, PostgresConnectionParams)


class TestConnectionUrl:
    def test_url_uses_the_redshift_dialect_and_verifies_tls(self) -> None:
        client = redshift_client(password="rs-secret")

        url = client._get_connection_url()

        assert isinstance(url, URL)
        assert url.drivername == "redshift+psycopg2"
        assert url.port == 5439
        assert url.query["sslmode"] == "verify-ca"
        assert client.user == "u"


class TestStatementTimeout:
    def test_timeouts_are_supported(self) -> None:
        assert redshift_client().supports_statement_timeout

    def test_sets_the_statement_timeout_in_milliseconds(self) -> None:
        assert timeout_sql(redshift_client(), timedelta(seconds=30)) == [
            "SET statement_timeout TO 30000"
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
        classified = redshift_client()._classify_error(DriverError(message))

        assert isinstance(classified, error_type)


class TestEndpointHooks:
    class TunnelledClient(RedshiftClient):
        @override
        def _resolve_endpoint(self) -> tuple[str, int]:
            host, _ = super()._resolve_endpoint()
            return host, TUNNEL_BIND[1]

        @override
        def _get_connection_query_args(self) -> dict[str, str]:
            return {
                **super()._get_connection_query_args(),
                "hostaddr": TUNNEL_BIND[0],
            }

    def test_keeps_the_real_host_and_redirects_via_hostaddr(self) -> None:
        client = self.TunnelledClient(
            RedshiftConnectionParams(
                host="cluster.redshift.amazonaws.com", user="u", dbname="analytics"
            )
        )

        url = client._get_connection_url()

        assert isinstance(url, URL)
        assert url.host == "cluster.redshift.amazonaws.com"
        assert url.port == TUNNEL_BIND[1]
        assert url.query["hostaddr"] == TUNNEL_BIND[0]
        assert url.query["sslmode"] == "verify-ca"
