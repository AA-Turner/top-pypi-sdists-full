"""Shared WebSocket connection policy and transport cleanup."""

from __future__ import annotations

import logging
import math
from threading import Timer
from typing import Any

from websockets.asyncio.client import connect as async_connect

from azure.containerapps.sandbox._helpers import SDK_MONIKER

# WebSocket debug logs include the Authorization header and frame payloads.
_WIRE_LOGGER = logging.Logger(__name__, level=logging.CRITICAL + 1)
_WIRE_LOGGER.disabled = True
_WIRE_LOGGER.propagate = False


class _NoRedirectConnect(async_connect):
    def process_redirect(self, exc: Exception) -> Exception:
        # Never replay an authenticated upgrade, even to a same-origin URL.
        return exc


def _validate_timeout(value: float, name: str) -> None:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"{name} must be a positive finite number of seconds.")


def _connection_options(
    token: str,
    *,
    connect_timeout: float,
    close_timeout: float,
) -> dict[str, Any]:
    return {
        "additional_headers": {"Authorization": f"Bearer {token}"},
        "user_agent_header": SDK_MONIKER,
        "open_timeout": connect_timeout,
        "close_timeout": close_timeout,
        "compression": None,
        "max_size": 1024 * 1024,
        "max_queue": 16,
        "logger": _WIRE_LOGGER,
    }


def _close_sync_websocket(connection: Any) -> None:
    """Gracefully close a sync socket, aborting if its close deadline expires."""
    deadline = None
    if connection.close_timeout is not None:
        deadline = Timer(connection.close_timeout, connection.close_socket)
        deadline.daemon = True
        try:
            deadline.start()
        except RuntimeError:
            connection.close_socket()
            raise
    try:
        connection.close()
    except BaseException:
        connection.close_socket()
        raise
    finally:
        if deadline is not None:
            deadline.cancel()
            deadline.join()


async def _close_async_websocket(connection: Any) -> None:
    """Close an async socket, aborting its transport if cleanup is cancelled."""
    try:
        await connection.close()
    except BaseException:
        connection.transport.abort()
        raise
