from __future__ import annotations

from datetime import timedelta
from typing import Any, cast

import pytest
from sqlalchemy.engine import URL, ExecutionContext
from sqlalchemy.engine.interfaces import DBAPICursor

from elementary_runtime.warehouses import (
    DatabricksClient,
    DatabricksConnectionParams,
    WarehouseAuthenticationError,
    WarehouseConnectivityError,
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
    WarehouseUnsupportedConfigError,
)
from elementary_runtime.warehouses.clients.databricks import (
    _OAuthM2MCredentialsProvider,
    normalize_databricks_host,
)
from elementary_runtime.warehouses.query_execution import (
    ELEMENTARY_QUERY_TYPE_EXECUTION_OPTION,
)

from ._support import DriverError, timeout_sql

HEADERS = {"Authorization": "Bearer issued-token"}


def databricks_client(**overrides: object) -> DatabricksClient:
    values: dict[str, object] = {
        "host": "dbc-1.cloud.databricks.com",
        "http_path": "/sql/1.0/warehouses/abc",
        "token": "dapi",
    }
    values.update(overrides)
    return DatabricksClient(DatabricksConnectionParams(**values))  # type: ignore[arg-type]


class TestConnectionParams:
    def test_token_is_absent_from_repr(self) -> None:
        params = DatabricksConnectionParams(
            host="dbc-1.cloud.databricks.com",
            http_path="/sql/1.0/warehouses/abc",
            token="dapi-secret",
        )

        assert "dapi-secret" not in repr(params)

    def test_client_secret_is_absent_from_repr(self) -> None:
        params = DatabricksConnectionParams(
            host="dbc-1.cloud.databricks.com",
            http_path="/sql/1.0/warehouses/abc",
            auth_type="oauth",
            client_id="client",
            client_secret="oauth-secret",
        )

        assert "oauth-secret" not in repr(params)

    def test_token_auth_requires_a_token(self) -> None:
        with pytest.raises(ValueError, match="requires a token"):
            DatabricksConnectionParams(
                host="dbc-1.cloud.databricks.com",
                http_path="/sql/1.0/warehouses/abc",
            )

    def test_oauth_requires_client_id_and_secret(self) -> None:
        with pytest.raises(ValueError, match="client id and secret"):
            DatabricksConnectionParams(
                host="dbc-1.cloud.databricks.com",
                http_path="/sql/1.0/warehouses/abc",
                auth_type="oauth",
                client_id="client",
            )

    def test_catalog_is_the_database(self) -> None:
        params = DatabricksConnectionParams(
            host="dbc-1.cloud.databricks.com",
            http_path="/sql/1.0/warehouses/abc",
            token="dapi",
            catalog="main",
            db_schema="analytics",
        )

        assert params.database_name == "main"
        assert params.schema_name == "analytics"


class TestConnectionUrl:
    def test_host_normalization(self) -> None:
        assert (
            normalize_databricks_host("https://dbc-1.cloud.databricks.com/")
            == "dbc-1.cloud.databricks.com"
        )

    def test_token_auth_puts_the_token_in_the_url(self) -> None:
        client = databricks_client(
            token="dapi-secret", catalog="main", db_schema="analytics"
        )

        url = client._get_connection_url()

        assert isinstance(url, URL)
        assert url.username == "token"
        assert url.password == "dapi-secret"
        assert url.query["http_path"] == "/sql/1.0/warehouses/abc"
        assert url.query["catalog"] == "main"
        assert url.query["schema"] == "analytics"

    def test_oauth_leaves_credentials_out_of_the_url(self) -> None:
        client = DatabricksClient(
            DatabricksConnectionParams(
                host="dbc-1.cloud.databricks.com",
                http_path="/sql/1.0/warehouses/abc",
                auth_type="oauth",
                client_id="client",
                client_secret="oauth-secret",
            )
        )

        url = client._get_connection_url()

        assert isinstance(url, URL)
        assert url.username is None
        assert url.password is None
        assert "oauth-secret" not in str(url)


class TestOAuth:
    @pytest.fixture
    def fake_sdk(self, monkeypatch: pytest.MonkeyPatch) -> Any:
        sdk = pytest.importorskip("databricks.sdk.core")

        def fake_config(**kwargs: object) -> dict[str, object]:
            return kwargs

        def fake_oauth_service_principal(config: object) -> Any:
            def provider() -> dict[str, str]:
                return HEADERS

            return provider

        monkeypatch.setattr(sdk, "Config", fake_config)
        monkeypatch.setattr(
            sdk, "oauth_service_principal", fake_oauth_service_principal
        )
        return sdk

    def oauth_client(self) -> DatabricksClient:
        return DatabricksClient(
            DatabricksConnectionParams(
                host="https://dbc-1.cloud.databricks.com/",
                http_path="/sql/1.0/warehouses/abc",
                auth_type="oauth",
                client_id="client",
                client_secret="oauth-secret",
            )
        )

    def test_it_reports_itself_as_token_authentication(self, fake_sdk: Any) -> None:
        provider = _OAuthM2MCredentialsProvider("host", "client", "secret")

        assert provider.auth_type() == "token"

    def test_calling_it_returns_a_header_factory_rather_than_headers(
        self, fake_sdk: Any
    ) -> None:
        provider = _OAuthM2MCredentialsProvider("host", "client", "secret")

        header_factory = provider()

        assert callable(header_factory)
        assert header_factory() == HEADERS

    def test_the_host_is_passed_to_the_sdk_as_a_url(self, fake_sdk: Any) -> None:
        captured: list[dict[str, object]] = []

        def capturing_oauth(config: dict[str, object]) -> Any:
            captured.append(config)
            return lambda: HEADERS

        fake_sdk.oauth_service_principal = capturing_oauth

        _OAuthM2MCredentialsProvider("dbc-1.cloud.databricks.com", "client", "secret")

        assert captured[0]["host"] == "https://dbc-1.cloud.databricks.com"

    def test_oauth_supplies_a_credentials_provider(self, fake_sdk: Any) -> None:
        args = self.oauth_client()._get_extra_engine_args()

        provider = args["connect_args"]["credentials_provider"]

        assert isinstance(provider, _OAuthM2MCredentialsProvider)
        assert provider()() == HEADERS

    def test_token_auth_enables_cloud_fetch_by_default(self) -> None:
        assert databricks_client()._get_extra_engine_args() == {
            "connect_args": {"use_cloud_fetch": True}
        }

    def test_cloud_fetch_can_be_disabled(self) -> None:
        args = databricks_client(use_cloud_fetch=False)._get_extra_engine_args()

        assert args["connect_args"]["use_cloud_fetch"] is False

    def test_oauth_passes_cloud_fetch_setting(self, fake_sdk: Any) -> None:
        args = self.oauth_client()._get_extra_engine_args()

        assert args["connect_args"]["use_cloud_fetch"] is True


class TestQueryTagging:
    class RecordingCursor:
        def __init__(self) -> None:
            self.calls: list[tuple[str, object, dict[str, Any]]] = []

        def execute(
            self, statement: str, parameters: object = None, **kwargs: Any
        ) -> None:
            self.calls.append((statement, parameters, kwargs))

    class FakeExecutionContext:
        def __init__(self, execution_options: dict[str, Any]) -> None:
            self.execution_options = execution_options

    def tag_query(
        self, execution_options: dict[str, Any]
    ) -> tuple[RecordingCursor, bool | None]:
        cursor = self.RecordingCursor()
        handled = databricks_client()._execute_with_elementary_query_tags(
            cast(DBAPICursor, cursor),
            "select 1",
            None,
            cast(ExecutionContext, self.FakeExecutionContext(execution_options)),
        )
        return cursor, handled

    def test_a_typed_query_is_executed_with_a_query_tag(self) -> None:
        cursor, handled = self.tag_query(
            {ELEMENTARY_QUERY_TYPE_EXECUTION_OPTION: "table_row_count"}
        )

        assert handled is True
        assert cursor.calls == [
            (
                "select 1",
                None,
                {"query_tags": {"elementary_query_type": "table_row_count"}},
            )
        ]

    def test_an_untyped_query_is_left_to_the_dialect(self) -> None:
        cursor, handled = self.tag_query({})

        assert handled is None
        assert cursor.calls == []

    def test_a_non_query_type_is_rejected(self) -> None:
        with pytest.raises(TypeError, match="Invalid Elementary query type"):
            self.tag_query({ELEMENTARY_QUERY_TYPE_EXECUTION_OPTION: 1})


class TestStatementTimeout:
    def test_timeouts_are_supported(self) -> None:
        assert databricks_client().supports_statement_timeout

    def test_sets_the_statement_timeout_in_seconds(self) -> None:
        assert timeout_sql(databricks_client(), timedelta(seconds=30)) == [
            "SET `STATEMENT_TIMEOUT` = `30`"
        ]


class TestErrorClassification:
    @pytest.mark.parametrize(
        ("message", "error_type"),
        [
            ("Invalid access token", WarehouseAuthenticationError),
            ("HTTP 401 Unauthorized", WarehouseAuthenticationError),
            ("authentication failed", WarehouseAuthenticationError),
            ("API tokens are disabled", WarehouseAuthenticationError),
            ("oauth-m2m: discovery failed", WarehouseAuthenticationError),
            (
                "(databricks.sql.exc.RequestError) Error during request to server. "
                "unauthorized_client: Unauthorized client",
                WarehouseAuthenticationError,
            ),
            ("INVALID_CLIENT: Invalid client", WarehouseAuthenticationError),
            ("User does not have SELECT privilege", WarehousePermissionError),
            ("permission_denied", WarehousePermissionError),
            ("HTTP 403 Forbidden", WarehousePermissionError),
            ("INSUFFICIENT_PRIVILEGES", WarehousePermissionError),
            ("principal is not authorized", WarehousePermissionError),
            ("UC_NOT_ENABLED", WarehouseUnsupportedConfigError),
            (
                "Error during request to server: ENDPOINT_NOT_FOUND: SQL warehouse "
                "(…) does not exist at all in the database.",
                WarehouseConnectivityError,
            ),
            ("query cancelled SQLSTATE: 57014", WarehouseQueryTimeoutError),
            ("cancelled (57014)", WarehouseQueryTimeoutError),
            ("failed 000630 abort", WarehouseQueryTimeoutError),
            ("access denied SQLSTATE: 57014", WarehouseQueryTimeoutError),
        ],
    )
    def test_classifies_error(self, message: str, error_type: type[Exception]) -> None:
        classified = databricks_client()._classify_error(DriverError(message))

        assert isinstance(classified, error_type)

    def test_does_not_classify_unresolved_oauth_named_column(self) -> None:
        error = DriverError(
            "[UNRESOLVED_COLUMN.WITH_SUGGESTION] A column, variable, or function "
            "parameter with name `invalid_client` cannot be resolved. "
            "Did you mean one of the following? [`client_id`]."
        )

        assert databricks_client()._classify_error(error) is None
