from __future__ import annotations

from typing import Any, Generic, TypeVar
from weakref import WeakSet

from .base import ConnectorClient

ClientT = TypeVar("ClientT", bound=ConnectorClient)


class ConnectorFactory(Generic[ClientT]):
    """Creates isolated connector clients using the parent HCSDK transport context."""

    def __init__(self, gateway_url: str, access_token: str | None, timeout: float) -> None:
        self._gateway_url = gateway_url
        self._access_token = access_token
        self._timeout = timeout
        self._clients: WeakSet[ConnectorClient] = WeakSet()

    def _build(self, client_type: type[ClientT], **connector_config: Any) -> ClientT:
        client = client_type(
            self._gateway_url,
            access_token=self._access_token,
            timeout=self._timeout,
            **connector_config,
        )
        self._clients.add(client)
        return client

    def set_access_token(self, token: str | None) -> None:
        self._access_token = token
        for client in list(self._clients):
            client.set_access_token(token)

    def close(self) -> None:
        for client in list(self._clients):
            client.close()
        self._clients.clear()
