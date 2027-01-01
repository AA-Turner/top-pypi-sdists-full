import importlib.util
import pathlib

from segmentstream_connections import (
    ApiKeyConnection,
    BigQueryConnection,
    ClientCredentialsConnection,
    EvaluationConnection,
    OAuth2Connection,
    WhatsAppLinkedDeviceConnection,
)
from segmentstream_connections._managed import _ManagedConnection

ConnectionDeclaration = (
    OAuth2Connection
    | ApiKeyConnection
    | ClientCredentialsConnection
    | _ManagedConnection
    | BigQueryConnection
    | EvaluationConnection
    | WhatsAppLinkedDeviceConnection
)


def connections_path() -> pathlib.Path:
    return pathlib.Path.cwd() / "connections.py"


def load_connections() -> tuple[ConnectionDeclaration, ...]:
    path = connections_path()
    spec = importlib.util.spec_from_file_location(
        "_segmentstream_workspace_connections",
        path,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load connections/connections.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    connections = getattr(module, "connections", None)
    if not isinstance(connections, tuple) or any(
        not isinstance(
            connection,
            (
                OAuth2Connection,
                ApiKeyConnection,
                ClientCredentialsConnection,
                _ManagedConnection,
                BigQueryConnection,
                EvaluationConnection,
                WhatsAppLinkedDeviceConnection,
            ),
        )
        for connection in connections
    ):
        raise TypeError(
            "connections/connections.py must export a tuple of connection declarations "
            "named connections"
        )
    _require_unique_keys(connections)
    return connections


def _require_unique_keys(connections: tuple[ConnectionDeclaration, ...]) -> None:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for connection in connections:
        if connection.key in seen:
            duplicates.add(connection.key)
        seen.add(connection.key)
    if duplicates:
        raise ValueError("connection keys must be unique: " + ", ".join(sorted(duplicates)))


__all__ = ["connections_path", "load_connections"]
