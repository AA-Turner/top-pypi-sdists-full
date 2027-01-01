from __future__ import annotations

import base64
import logging
import re
import urllib.parse
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

import sqlalchemy.exc
from sqlalchemy import text
from sqlalchemy.engine import URL, Connection
from typing_extensions import override

from elementary_runtime.warehouses.clients.base import BaseConnectionParams
from elementary_runtime.warehouses.clients.sqlalchemy_client import (
    SQLAlchemyWarehouseClient,
)
from elementary_runtime.warehouses.exceptions import (
    WarehouseAuthenticationError,
    WarehouseConnectivityError,
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
)

logger = logging.getLogger(__name__)

PEM_BEGIN_MARKER = "-----BEGIN"
SNOWFLAKE_NETWORK_TIMEOUT_SECONDS = 600  # 10 minutes
SNOWFLAKE_HOST_SUFFIX = ".snowflakecomputing.com"
SNOWFLAKE_PRIVATE_LINK_SUFFIX = ".privatelink"

# Snowflake error code for "Cannot perform SELECT. This session does not have a current
# database."  Raised when ``information_schema.columns`` is queried without a database
# qualifier and the session has no current database set (e.g. because the configured
# database doesn't exist or the role lacks USAGE).
_NO_CURRENT_DATABASE_ERRNO = 90105


def normalize_account_name(account: str) -> str:
    # Account name should not contain the host suffix
    if account.endswith(SNOWFLAKE_HOST_SUFFIX):
        account = account[: -len(SNOWFLAKE_HOST_SUFFIX)]
    # The SQLAlchemy dialect is parsing wrongly the account name if it contains
    # the private link suffix (treats '.privatelink' as region and removes it).
    # We remove it here to avoid this issue.
    if account.endswith(SNOWFLAKE_PRIVATE_LINK_SUFFIX):
        account = account[: -len(SNOWFLAKE_PRIVATE_LINK_SUFFIX)]
    return account


@dataclass(frozen=True)
class SnowflakeConnectionParams(BaseConnectionParams):
    account: str
    user: str
    warehouse: str
    database: str
    db_schema: str | None = None
    role: str | None = None
    password: str | None = field(default=None, repr=False)
    private_key: str | None = field(default=None, repr=False)
    private_key_passphrase: str | None = field(default=None, repr=False)
    connect_timeout_seconds: int = 10
    network_timeout_seconds: int = SNOWFLAKE_NETWORK_TIMEOUT_SECONDS

    def __post_init__(self) -> None:
        if self.password and self.private_key:
            raise ValueError("Snowflake accepts a password or a private key, not both")
        if not self.password and not self.private_key:
            raise ValueError("Snowflake requires a password or a private key")

    @property
    def database_name(self) -> str:
        return self.database

    @property
    def schema_name(self) -> str | None:
        return self.db_schema


class SnowflakeClient(SQLAlchemyWarehouseClient[SnowflakeConnectionParams]):
    @property
    def warehouse(self) -> str:
        return "snowflake"

    @property
    @override
    def supports_statement_timeout(self) -> bool:
        return True

    @property
    def role(self) -> str | None:
        return self._params.role

    @override
    def _set_connection_timeout(self, conn: Connection, timeout: timedelta) -> None:
        timeout_seconds = int(timeout.total_seconds())
        conn.execute(
            text(f"ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = {timeout_seconds}")
        )

    def _load_private_key(self, raw_private_key: str, passphrase: str | None) -> bytes:
        from cryptography.hazmat.primitives import serialization

        key_stripped = raw_private_key.strip()
        password_bytes = passphrase.encode() if passphrase else None

        if key_stripped.startswith(PEM_BEGIN_MARKER):
            private_key = serialization.load_pem_private_key(
                key_stripped.encode(),
                password=password_bytes,
            )
        else:
            private_key = serialization.load_der_private_key(
                data=base64.b64decode(key_stripped),
                password=password_bytes,
            )

        # The driver expects the private key in PKCS#8 DER format
        private_key_bytes: bytes = private_key.private_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        return private_key_bytes

    @override
    def _get_extra_engine_args(self) -> dict[str, Any]:
        params = self._params
        if not params.private_key:
            return {}

        private_key_bytes = self._load_private_key(
            params.private_key, params.private_key_passphrase
        )

        host = params.account
        if not host.endswith(SNOWFLAKE_HOST_SUFFIX):
            host = host + SNOWFLAKE_HOST_SUFFIX

        return {
            "connect_args": {
                "private_key": private_key_bytes,
                "host": host,
            },
        }

    @override
    def _get_connection_url(self) -> URL | str:
        from snowflake.sqlalchemy import URL as SnowflakeURL

        params = self._params
        url_params: dict[str, Any] = {
            "account": normalize_account_name(params.account),
            "user": params.user,
            "database": params.database,
            "schema": params.db_schema,
            "warehouse": params.warehouse,
            "role": params.role,
            "password": (
                urllib.parse.quote(params.password) if params.password else None
            ),
            "application": "elementary",
            "client_session_keep_alive": True,
            "login_timeout": params.connect_timeout_seconds,
            "network_timeout": params.network_timeout_seconds,
        }
        url: str = SnowflakeURL(
            **{key: value for key, value in url_params.items() if value is not None}
        )
        return url

    _AUTHENTICATION_ERROR_CODES = frozenset(
        {
            "250001",  # Failed to connect to DB (expired trial, invalid credentials)
            "250003",  # Failed to get the response (auth timeout)
            "390100",  # Incorrect username or password
            "390101",  # User access disabled
            "390114",  # Authentication token has expired
            "390144",  # JWT token is invalid
            "390507",  # Account has been locked
            "390913",  # Free trial ended / warehouses suspended
            "093182",  # Account or organization is inactive (suspended/closed)
        }
    )

    _PERMISSION_ERROR_CODES = frozenset(
        {
            "002003",  # SQL compilation error (schema/object not authorized)
            "003001",  # Insufficient privileges
        }
    )

    # HTTP 404 from the account endpoint: the account URL does not exist anymore
    # (account dropped/renamed, private link removed). Retrying never helps.
    _CONNECTIVITY_ERROR_CODES = frozenset({"290404"})

    # snowflake-sqlalchemy rejects account/region values with characters that cannot
    # appear in the connection URL (e.g. scheme prefixes, whitespace, placeholders).
    _CONNECTIVITY_ERROR_PATTERNS = (
        re.compile(r"cannot be safely placed in the connection URL", re.IGNORECASE),
    )

    _PERMISSION_ERROR_PATTERNS = (
        re.compile(r"not authorized", re.IGNORECASE),
        re.compile(r"insufficient privileges", re.IGNORECASE),
    )

    _TIMEOUT_ERROR_PATTERNS = (
        re.compile(
            r"Statement reached its statement or warehouse timeout", re.IGNORECASE
        ),
    )

    @override
    def _classify_error(self, error: Exception) -> Exception | None:
        error_str = str(error)
        error_code = self._extract_snowflake_error_code(error)

        if error_code in self._AUTHENTICATION_ERROR_CODES:
            return WarehouseAuthenticationError(error_str)

        if error_code in self._CONNECTIVITY_ERROR_CODES:
            return WarehouseConnectivityError(error_str)

        if isinstance(error, sqlalchemy.exc.ArgumentError) and any(
            pattern.search(error_str) for pattern in self._CONNECTIVITY_ERROR_PATTERNS
        ):
            return WarehouseConnectivityError(error_str)

        if error_code in self._PERMISSION_ERROR_CODES:
            return WarehousePermissionError(error_str)

        if any(pattern.search(error_str) for pattern in self._TIMEOUT_ERROR_PATTERNS):
            return WarehouseQueryTimeoutError(error_str)

        if any(
            pattern.search(error_str) for pattern in self._PERMISSION_ERROR_PATTERNS
        ):
            return WarehousePermissionError(error_str)

        return None

    @staticmethod
    def _extract_snowflake_error_code(error: Exception) -> str | None:
        original_error = getattr(error, "orig", None)
        error_number = getattr(original_error, "errno", None)
        if isinstance(error_number, int | str):
            normalized_error_number = str(error_number)
            if normalized_error_number.isdigit():
                return normalized_error_number.zfill(6)

        match = re.search(r"(?<!\d)(\d{6})(?:\s+\(|\s*:)", str(error))
        return match.group(1) if match else None

    @override
    def fetch_columns(self, schema_name: str, table_name: str) -> list[str]:
        """Return column names, gracefully handling missing database context.

        Snowflake's ``information_schema.columns`` query requires a current
        database on the session.  If the database is inaccessible (dropped,
        wrong role, etc.) the connector raises error 090105.  We catch it here
        and return an empty list so the caller can skip the table.
        """
        try:
            return super().fetch_columns(schema_name, table_name)
        except sqlalchemy.exc.ProgrammingError as exc:
            errno: int | None = getattr(exc.orig, "errno", None)
            if errno == _NO_CURRENT_DATABASE_ERRNO:
                logger.warning(
                    "No current database set for Snowflake session while "
                    "introspecting table %s.%s: %s, skipping.",
                    schema_name,
                    table_name,
                    exc,
                )
                return []
            raise
