from __future__ import annotations

import re

_WAREHOUSE_TIMEOUT_SECONDS_PATTERN = re.compile(
    r"timeout of (\d+) second", re.IGNORECASE
)


class WarehouseError(Exception):
    pass


class WarehouseAuthenticationError(WarehouseError):
    pass


class WarehousePermissionError(WarehouseError):
    pass


class WarehouseUnsupportedConfigError(WarehouseError):
    pass


# The warehouse endpoint itself is unreachable (host/account does not exist or is not
# routable), so no credentials or grants can make the connection succeed.
class WarehouseConnectivityError(WarehouseError):
    pass


class WarehouseQueryTimeoutError(WarehouseError):
    def __init__(self, message: str = "") -> None:
        self.warehouse_timeout_seconds = _parse_warehouse_timeout_seconds(message)
        super().__init__(message)


class WarehouseStatementTimeoutUnsupportedError(WarehouseError):
    def __init__(self, warehouse: str) -> None:
        self.warehouse = warehouse
        super().__init__(
            f"SQL tests cannot run on {warehouse}: "
            "statement timeouts are not supported."
        )


def _parse_warehouse_timeout_seconds(message: str) -> int | None:
    match = _WAREHOUSE_TIMEOUT_SECONDS_PATTERN.search(message)
    return int(match.group(1)) if match else None


class WarehouseDriverNotInstalledError(WarehouseError):
    def __init__(self, warehouse: str, extra: str) -> None:
        self.warehouse = warehouse
        self.extra = extra
        super().__init__(f"{warehouse} support requires the {extra!r} extra")


class UnknownWarehouseConnectionError(WarehouseError):
    def __init__(self, warehouse_connection_id: str) -> None:
        self.warehouse_connection_id = warehouse_connection_id
        super().__init__(f"unknown warehouse connection {warehouse_connection_id}")
