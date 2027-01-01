from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import timedelta
from typing import ClassVar

from sqlalchemy import text
from sqlalchemy.engine import URL, Connection
from typing_extensions import override

from elementary_runtime.warehouses.clients.base import BaseConnectionParams
from elementary_runtime.warehouses.clients.sqlalchemy_client import (
    SQLAlchemyWarehouseClient,
)


@dataclass(frozen=True)
class PostgresConnectionParams(BaseConnectionParams):
    host: str
    user: str
    dbname: str
    port: int = 5432
    password: str | None = field(default=None, repr=False)
    db_schema: str | None = None
    sslmode: str | None = None
    connect_timeout_seconds: int = 10

    @property
    def database_name(self) -> str:
        return self.dbname

    @property
    def schema_name(self) -> str | None:
        return self.db_schema


class PostgresClient(SQLAlchemyWarehouseClient[PostgresConnectionParams]):
    _DRIVER_NAME: ClassVar[str] = "postgresql+psycopg2"

    @property
    def warehouse(self) -> str:
        return "postgres"

    @property
    @override
    def supports_statement_timeout(self) -> bool:
        return True

    @property
    def user(self) -> str:
        return self._params.user

    @override
    def _set_connection_timeout(self, conn: Connection, timeout: timedelta) -> None:
        timeout_ms = int(timeout.total_seconds() * 1000)
        conn.execute(text(f"SET statement_timeout TO {timeout_ms}"))

    def _resolve_endpoint(self) -> tuple[str, int]:
        return self._params.host, self._params.port

    def _get_connection_query_args(self) -> dict[str, str]:
        params = self._params
        query: dict[str, str] = {"connect_timeout": str(params.connect_timeout_seconds)}
        if params.sslmode:
            query["sslmode"] = params.sslmode
        return query

    @override
    def _get_connection_url(self) -> URL | str:
        params = self._params
        host, port = self._resolve_endpoint()
        return URL.create(
            self._DRIVER_NAME,
            username=params.user,
            password=params.password,
            host=host,
            port=port,
            database=params.dbname,
            query=self._get_connection_query_args(),
        )

    _AUTHENTICATION_ERROR_PATTERNS = (
        re.compile(r"authentication failed", re.IGNORECASE),
        re.compile(r"invalid credential", re.IGNORECASE),
    )

    _PERMISSION_ERROR_PATTERNS = (
        re.compile(r"permission denied", re.IGNORECASE),
        re.compile(r"access denied", re.IGNORECASE),
        re.compile(r"not authorized", re.IGNORECASE),
    )

    _TIMEOUT_ERROR_PATTERNS = (
        re.compile(r"canceling statement due to statement timeout", re.IGNORECASE),
    )
