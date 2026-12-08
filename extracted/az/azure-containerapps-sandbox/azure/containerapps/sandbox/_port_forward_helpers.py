"""Shared validation and wire protocol for ACA Sandboxes TCP tunnels."""

from __future__ import annotations

import json

from azure.core.exceptions import AzureError

from azure.containerapps.sandbox._url_helpers import _sandbox_url
from azure.containerapps.sandbox._websocket_helpers import _validate_timeout


class PortForwardError(AzureError):
    """The WebSocket upgrade, TCP handshake, or port-forward stream failed."""


def _port_forward_url(
    endpoint: str,
    subscription_id: str,
    resource_group: str,
    sandbox_group: str,
    sandbox_id: str,
    api_version: str,
    port: int,
    container_name: str | None,
    *,
    connect_timeout: float,
    handshake_timeout: float,
    close_timeout: float,
) -> str:
    """Validate all inputs before obtaining a credential or opening a socket."""
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("port must be an integer between 1 and 65535.")
    for value, name in (
        (connect_timeout, "connect_timeout"),
        (handshake_timeout, "handshake_timeout"),
        (close_timeout, "close_timeout"),
    ):
        _validate_timeout(value, name)
    return _sandbox_url(
        endpoint, subscription_id, resource_group, sandbox_group, sandbox_id,
        api_version, "portforward/stream", container_name,
    ).replace("https://", "wss://", 1)


def _start_message(port: int) -> str:
    return json.dumps({"type": "start", "port": port}, separators=(",", ":"))


def _check_control_message(message: str | bytes, *, handshake: bool) -> None:
    if not isinstance(message, str):
        raise PortForwardError("Expected a JSON text connected response, received binary data.")
    try:
        payload = json.loads(message)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise PortForwardError("Invalid JSON in port-forward response.") from exc
    if not isinstance(payload, dict):
        raise PortForwardError("Port-forward response must be a JSON object.")
    if payload.get("type") == "error":
        detail = payload.get("data")
        if not isinstance(detail, str):
            raise PortForwardError("Malformed port-forward error response.")
        raise PortForwardError(f"Port-forward server error: {detail}")
    if handshake and payload.get("type") == "connected":
        return
    raise PortForwardError("Unexpected port-forward control response.")


def _binary_payload(data: bytes | bytearray | memoryview) -> bytes:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError("Port-forward writes require bytes, bytearray, or memoryview.")
    return bytes(data)
