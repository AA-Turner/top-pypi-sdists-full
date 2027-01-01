from abc import ABC, abstractmethod
from collections.abc import Sequence
from threading import Lock
from types import TracebackType
from typing import Self

from elementary_runtime.config.connections import WarehouseConnection
from elementary_runtime.warehouses.clients.base import WarehouseClient
from elementary_runtime.warehouses.exceptions import UnknownWarehouseConnectionError
from elementary_runtime.warehouses.factory import WarehouseClientFactory


class BaseWarehouseClientRegistry(ABC):
    @abstractmethod
    def get(self, warehouse_connection_id: str) -> WarehouseClient: ...


class WarehouseClientRegistry(BaseWarehouseClientRegistry):
    def __init__(
        self,
        connections: Sequence[WarehouseConnection],
        factory: WarehouseClientFactory | None = None,
    ) -> None:
        self._factory = factory if factory is not None else WarehouseClientFactory()
        self._connections = {
            connection.warehouse_connection_id: connection for connection in connections
        }
        self._clients: dict[str, WarehouseClient] = {}
        self._lock = Lock()

    def get(self, warehouse_connection_id: str) -> WarehouseClient:
        with self._lock:
            client = self._clients.get(warehouse_connection_id)
            if client is not None:
                return client
            try:
                connection = self._connections[warehouse_connection_id]
            except KeyError:
                raise UnknownWarehouseConnectionError(warehouse_connection_id) from None
            client = self._factory.create(connection)
            self._clients[warehouse_connection_id] = client
            return client

    def list_connection_ids(self) -> list[str]:
        return list(self._connections)

    def close(self) -> None:
        with self._lock:
            clients = list(self._clients.values())
            self._clients.clear()
        for client in clients:
            client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.close()
