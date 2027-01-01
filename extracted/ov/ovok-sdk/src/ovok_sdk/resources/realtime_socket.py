"""One websocket that carries every realtime binding: keeps it alive and hands notifications on."""

from __future__ import annotations

import json
import logging
import math
import time
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any

from ovok_sdk.errors import OvokConfigError, OvokErrorDetails

if TYPE_CHECKING:
    from ovok_sdk.resources.realtime import RealtimeNotificationHandler

PING_INTERVAL_SECONDS = 5.0
SOCKET_HANDSHAKE_TIMEOUT_SECONDS = 10.0
NO_WEBSOCKET_SUPPORT = "Realtime needs the websockets package: install ovok-sdk[realtime]."

WebSocketConnect = Callable[..., Any]

_LOGGER = logging.getLogger(__name__)


def websocket_connect() -> WebSocketConnect:
    """Return the `websockets` sync client's `connect`.

    Returns:
        The function that opens a websocket.

    Raises:
        OvokConfigError: The `realtime` extra is not installed.
    """
    try:
        from websockets.sync.client import connect
    except ImportError as error:
        raise OvokConfigError(OvokErrorDetails(NO_WEBSOCKET_SUPPORT)) from error
    return connect


class RealtimeSocket:
    """An open websocket bound with every token; pings it and closes it when the server goes quiet.

    Args:
        websocket: The open `websockets` sync connection.
        handler: Called with each event notification.
        on_handshake: Called when the server confirms a binding.
    """

    def __init__(
        self,
        websocket: Any,
        handler: RealtimeNotificationHandler,
        on_handshake: Callable[[], None],
    ) -> None:
        self._websocket = websocket
        self._handler = handler
        self._on_handshake = on_handshake
        opened_at = time.monotonic()
        self._next_ping_at = opened_at + PING_INTERVAL_SECONDS
        self._handshake_deadline: float | None = opened_at + SOCKET_HANDSHAKE_TIMEOUT_SECONDS
        self._waiting_for_pong = False
        self._open = True

    @property
    def is_open(self) -> bool:
        """Whether the socket is still open."""
        return self._open

    def bind(self, tokens: Iterable[str]) -> None:
        """Bind each token to this socket in turn."""
        for token in tokens:
            self._send({"type": "bind-with-token", "payload": {"token": token}})

    def close(self, unbind_tokens: Iterable[str] = ()) -> None:
        """Unbind `unbind_tokens`, then close the socket."""
        if self._open:
            try:
                for token in unbind_tokens:
                    self._websocket.send(json.dumps(_unbind(token)))
            except Exception:  # the socket closes either way
                _LOGGER.debug("realtime.unbind_failed", exc_info=True)
        self._open = False
        self._websocket.close()

    def serve_until(self, deadline: float) -> None:
        """Keep the socket alive and hand on one message, waiting until `deadline` or the next ping at most.

        Args:
            deadline: A `time.monotonic()` time to return by.
        """
        self._keep_alive()
        if not self._open:
            return
        handshake_deadline = math.inf if self._handshake_deadline is None else self._handshake_deadline
        wait = min(deadline, self._next_ping_at, handshake_deadline) - time.monotonic()
        message = self._receive(max(wait, 0))
        if isinstance(message, str) and self._open:
            self._handle(message)

    def _keep_alive(self) -> None:
        now = time.monotonic()
        if self._handshake_deadline is not None and now >= self._handshake_deadline:
            self.close()
        elif now >= self._next_ping_at:
            self._next_ping_at = now + PING_INTERVAL_SECONDS
            self._ping()

    def _ping(self) -> None:
        if self._waiting_for_pong:
            self.close()
            return
        self._send({"type": "ping"})
        self._waiting_for_pong = True

    def _receive(self, timeout: float) -> Any:
        try:
            return self._websocket.recv(timeout=timeout)
        except TimeoutError:
            return None
        except Exception:  # any failure of the socket means it is closed
            self._open = False
            return None

    def _send(self, message: dict[str, Any]) -> None:
        try:
            self._websocket.send(json.dumps(message))
        except Exception:  # a socket that cannot send is closed and reconnected
            self.close()

    def _handle(self, text: str) -> None:
        try:
            message = json.loads(text)
        except ValueError:
            self.close()
            return
        if isinstance(message, dict) and message.get("type") == "pong":
            self._waiting_for_pong = False
            return
        status = _status_of(message)
        if status is None:
            self.close()
        elif status["type"] == "handshake":
            self._handshake_deadline = None
            self._on_handshake()
        elif status["type"] == "event-notification":
            self._notify({**status, "resources": _changed_resources(message["entry"][1:])})

    def _notify(self, notification: dict[str, Any]) -> None:
        try:
            self._handler(notification)
        except Exception:
            subscription = notification["subscription"]["reference"]
            _LOGGER.exception("realtime.handler_failed", extra={"subscription": subscription})


def _unbind(token: str) -> dict[str, Any]:
    return {"type": "unbind-from-token", "payload": {"token": token}}


def _status_of(message: Any) -> dict[str, Any] | None:
    """The SubscriptionStatus that opens a notification Bundle, or None when `message` is no such Bundle."""
    if not isinstance(message, dict) or message.get("resourceType") != "Bundle":
        return None
    entries = message.get("entry")
    first = entries[0] if isinstance(entries, list) and entries else None
    status = first.get("resource") if isinstance(first, dict) else None
    return status if _is_subscription_status(status) else None


def _is_subscription_status(value: Any) -> bool:
    if not isinstance(value, dict) or not isinstance(value.get("subscription"), dict):
        return False
    return (
        value.get("resourceType") == "SubscriptionStatus"
        and isinstance(value.get("type"), str)
        and isinstance(value["subscription"].get("reference"), str)
    )


def _changed_resources(entries: list[Any]) -> list[dict[str, Any]]:
    resources = (entry.get("resource") for entry in entries if isinstance(entry, dict))
    return [resource for resource in resources if _is_resource(resource)]


def _is_resource(value: Any) -> bool:
    return isinstance(value, dict) and isinstance(value.get("resourceType"), str)
