from __future__ import annotations

from datetime import timedelta
from typing import cast

from sqlalchemy.engine import Connection

from elementary_runtime.warehouses.clients.sqlalchemy_client import (
    SQLAlchemyWarehouseClient,
)


class RecordingConnection:
    def __init__(self) -> None:
        self.statements: list[str] = []

    def execute(self, statement: object) -> None:
        self.statements.append(str(statement))


class DriverOrig:
    def __init__(self, errno: int | str) -> None:
        self.errno = errno


class DriverError(Exception):
    orig: DriverOrig | None

    def __init__(self, message: str, errno: int | str | None = None) -> None:
        super().__init__(message)
        self.orig = DriverOrig(errno) if errno is not None else None


def timeout_sql(client: SQLAlchemyWarehouseClient, timeout: timedelta) -> list[str]:
    connection = RecordingConnection()
    client._set_connection_timeout(cast(Connection, connection), timeout)
    return connection.statements
