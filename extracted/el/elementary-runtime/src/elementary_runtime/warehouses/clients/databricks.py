from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any, Literal

from sqlalchemy import text
from sqlalchemy.engine import URL, Connection, ExecutionContext
from sqlalchemy.engine.interfaces import DBAPICursor
from typing_extensions import override

from elementary_runtime.warehouses.clients.base import BaseConnectionParams
from elementary_runtime.warehouses.clients.sqlalchemy_client import (
    SQLAlchemyWarehouseClient,
)
from elementary_runtime.warehouses.exceptions import (
    WarehouseConnectivityError,
    WarehouseQueryTimeoutError,
)
from elementary_runtime.warehouses.query_execution import (
    ELEMENTARY_QUERY_TYPE_EXECUTION_OPTION,
)

ELEMENTARY_QUERY_TYPE_TAG_KEY = "elementary_query_type"


def normalize_databricks_host(host: str) -> str:
    """Strip protocol prefix and trailing slashes from a Databricks host."""
    host = host.rstrip("/")
    if host.startswith(("https://", "http://")):
        host = host.split("://", 1)[1]
    return host


class _OAuthM2MCredentialsProvider:
    """Adapter between databricks-sdk OAuth and databricks-sql-connector.

    The SQL connector's ``ExternalAuthProvider`` calls
    ``credentials_provider()`` and expects a *HeaderFactory*
    (``Callable[[], dict[str, str]]``).  The SDK's
    ``oauth_service_principal(config)`` returns an
    ``OAuthCredentialsProvider`` whose ``__call__`` returns the headers
    dict directly.  This wrapper returns a closure so the interface
    matches.
    """

    def __init__(self, host: str, client_id: str, client_secret: str) -> None:
        from databricks.sdk.core import Config, oauth_service_principal

        config = Config(
            host=f"https://{host}",
            client_id=client_id,
            client_secret=client_secret,
        )
        self._sdk_provider = oauth_service_principal(config)

    def auth_type(self) -> str:
        return "token"

    def __call__(self) -> Callable[[], dict[str, str]]:
        sdk_provider = self._sdk_provider

        def header_factory() -> dict[str, str]:
            headers: dict[str, str] = sdk_provider()
            return headers

        return header_factory


@dataclass(frozen=True)
class DatabricksConnectionParams(BaseConnectionParams):
    host: str
    http_path: str
    catalog: str | None = None
    db_schema: str | None = None
    auth_type: Literal["token", "oauth"] = "token"
    token: str | None = field(default=None, repr=False)
    client_id: str | None = None
    client_secret: str | None = field(default=None, repr=False)
    # Cloud Fetch downloads large results straight from the workspace's cloud
    # storage, which may be blocked by a storage firewall, so this allows
    # disabling it if needed
    use_cloud_fetch: bool = True

    def __post_init__(self) -> None:
        if self.auth_type == "token" and not self.token:
            raise ValueError("Databricks token authentication requires a token")
        if self.auth_type == "oauth" and not (self.client_id and self.client_secret):
            raise ValueError(
                "Databricks OAuth authentication requires a client id and secret"
            )

    @property
    def database_name(self) -> str | None:
        return self.catalog

    @property
    def schema_name(self) -> str | None:
        return self.db_schema


class DatabricksClient(SQLAlchemyWarehouseClient[DatabricksConnectionParams]):
    @property
    def warehouse(self) -> str:
        return "databricks"

    @property
    @override
    def supports_statement_timeout(self) -> bool:
        return True

    @override
    def _get_connection_url(self) -> URL | str:
        params = self._params
        query: dict[str, str] = {"http_path": params.http_path}
        if params.db_schema is not None:
            query["schema"] = params.db_schema
        if params.catalog:
            query["catalog"] = params.catalog

        if params.auth_type == "oauth":
            # For OAuth M2M, create URL without credentials.
            # Authentication is handled via credentials_provider in connect_args.
            return URL.create("databricks", host=params.host, query=query)

        return URL.create(
            "databricks",
            username="token",
            password=params.token,
            host=params.host,
            query=query,
        )

    @override
    def _get_extra_engine_args(self) -> dict[str, Any]:
        params = self._params
        connect_args: dict[str, Any] = {"use_cloud_fetch": params.use_cloud_fetch}
        if params.auth_type == "oauth":
            connect_args["credentials_provider"] = _OAuthM2MCredentialsProvider(
                host=normalize_databricks_host(params.host),
                client_id=params.client_id or "",
                client_secret=params.client_secret or "",
            )
        return {"connect_args": connect_args}

    @override
    def _execute_with_elementary_query_tags(
        self,
        cursor: DBAPICursor,
        statement: str,
        parameters: Sequence[object] | Mapping[str, object] | None,
        context: ExecutionContext,
    ) -> bool | None:
        query_type = context.execution_options.get(
            ELEMENTARY_QUERY_TYPE_EXECUTION_OPTION
        )
        if query_type is None:
            return None
        if not isinstance(query_type, str):
            raise TypeError("Invalid Elementary query type")

        databricks_cursor: Any = cursor
        databricks_cursor.execute(
            statement,
            parameters,
            query_tags={ELEMENTARY_QUERY_TYPE_TAG_KEY: query_type},
        )
        return True

    @override
    def _set_connection_timeout(self, conn: Connection, timeout: timedelta) -> None:
        timeout_seconds = int(timeout.total_seconds())
        conn.execute(text(f"SET `STATEMENT_TIMEOUT` = `{timeout_seconds}`"))

    _AUTHENTICATION_ERROR_PATTERNS = (
        re.compile(r"invalid access token", re.IGNORECASE),
        re.compile(r"HTTP\s+401\b", re.IGNORECASE),
        re.compile(r"authentication failed", re.IGNORECASE),
        re.compile(r"API tokens are disabled", re.IGNORECASE),
        re.compile(r"\b(?:unauthorized_client|invalid_client):\s", re.IGNORECASE),
        # OAuth M2M setup failures (bad client credentials, or a host that does
        # not resolve to an existing workspace so OIDC discovery returns 400).
        # They are raised while building the engine, before any query runs.
        re.compile(r"oauth-m2m:", re.IGNORECASE),
    )

    _PERMISSION_ERROR_PATTERNS = (
        re.compile(r"does not have .* privilege", re.IGNORECASE),
        re.compile(r"permission[\s_]denied", re.IGNORECASE),
        re.compile(r"access denied", re.IGNORECASE),
        re.compile(r"HTTP\s+403\b", re.IGNORECASE),
        re.compile(r"INSUFFICIENT_PRIVILEGES", re.IGNORECASE),
        re.compile(r"INSUFFICIENT_PERMISSIONS", re.IGNORECASE),
        re.compile(r"is not authorized", re.IGNORECASE),
    )

    _UNSUPPORTED_CONFIG_PATTERNS = (re.compile(r"UC_NOT_ENABLED", re.IGNORECASE),)
    _CONNECTIVITY_ERROR_PATTERN = re.compile(r"ENDPOINT_NOT_FOUND", re.IGNORECASE)

    _TIMEOUT_ERROR_CODES = frozenset({"000630"})
    _TIMEOUT_SQLSTATES = frozenset({"57014"})
    _TIMEOUT_ERROR_PATTERNS = (
        re.compile(r"statement[_\s]?timeout", re.IGNORECASE),
        re.compile(r"query[_\s]?timeout", re.IGNORECASE),
        re.compile(r"exceeded the time limit", re.IGNORECASE),
    )

    @override
    def _classify_error(self, error: Exception) -> Exception | None:
        error_str = str(error)
        if self._is_timeout_error(error_str):
            return WarehouseQueryTimeoutError(error_str)
        classified = super()._classify_error(error)
        if classified is None and self._CONNECTIVITY_ERROR_PATTERN.search(error_str):
            return WarehouseConnectivityError(error_str)
        return classified

    def _is_timeout_error(self, error_str: str) -> bool:
        if self._extract_error_code(error_str) in self._TIMEOUT_ERROR_CODES:
            return True
        if self._extract_sqlstate(error_str) in self._TIMEOUT_SQLSTATES:
            return True
        return any(
            pattern.search(error_str) for pattern in self._TIMEOUT_ERROR_PATTERNS
        )

    @staticmethod
    def _extract_error_code(error_str: str) -> str | None:
        match = re.search(r"\b(\d{6})\b", error_str)
        return match.group(1) if match else None

    @staticmethod
    def _extract_sqlstate(error_str: str) -> str | None:
        match = re.search(r"SQLSTATE[:\s]+(\d{5})", error_str, re.IGNORECASE)
        if match:
            return match.group(1)
        match = re.search(r"\((\d{5})\)", error_str)
        return match.group(1) if match else None
