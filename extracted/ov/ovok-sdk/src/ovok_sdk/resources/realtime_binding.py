"""The token that binds a websocket Subscription to the API's realtime socket."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from urllib.parse import SplitResult, urlsplit

from ovok_sdk.clock import MS_PER_SECOND
from ovok_sdk.errors import OvokErrorDetails, OvokServiceError
from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import HttpRequest
from ovok_sdk.http.url import path_segment
from ovok_sdk.resources.fhir import READ_HEADERS
from ovok_sdk.resources.measurement_services import parse_date

SOCKET_PATH = "/ws/subscriptions-r4"
SOCKET_SCHEME_FOR_API_SCHEME = {"https": "wss", "http": "ws"}
DEFAULT_PORTS = {"https": 443, "wss": 443, "http": 80, "ws": 80}

INCOMPLETE_BINDING = "The realtime binding response is missing its token, URL, or expiry."
INVALID_EXPIRY = "The realtime binding response has an invalid expiry."
INVALID_SOCKET_URL = "The realtime binding response has an invalid WebSocket URL."
FOREIGN_SOCKET_URL = "The realtime WebSocket URL must use the configured API host."


@dataclass(frozen=True)
class RealtimeBinding:
    """A binding token, the socket it binds on and when it expires.

    Attributes:
        token: Sent on the socket to bind the Subscription; never shown in `repr`.
        url: The API host's realtime WebSocket URL.
        expires_at_ms: Expiry in epoch milliseconds.
    """

    token: str = field(repr=False)
    url: str
    expires_at_ms: int


def fetch_realtime_binding(http: HttpClient, subscription_id: str, base_url: str) -> RealtimeBinding:
    """Fetch the binding token of a websocket Subscription.

    Args:
        http: The FHIR HTTP client.
        subscription_id: The Subscription's ID.
        base_url: The API base URL the socket must stay on.

    Returns:
        The binding.

    Raises:
        OvokServiceError: The response lacks a token, URL or expiry, or its URL leaves the API host.
    """
    path = f"Subscription/{path_segment(subscription_id)}/$get-ws-binding-token"
    parameters = http.send(HttpRequest("GET", path, headers=READ_HEADERS)) or {}
    token = _parameter(parameters, "token", "valueString")
    url = _parameter(parameters, "websocket-url", "valueUrl")
    expires = _parameter(parameters, "expiration", "valueDateTime")
    if not token or not url or not expires:
        raise OvokServiceError(OvokErrorDetails(INCOMPLETE_BINDING))
    socket_url = _api_socket_url(url, base_url)
    expires_at = parse_date(expires)
    if expires_at is None:
        raise OvokServiceError(OvokErrorDetails(INVALID_EXPIRY))
    return RealtimeBinding(token, socket_url, round(expires_at.timestamp() * MS_PER_SECOND))


def _parameter(parameters: dict[str, Any], name: str, value_key: str) -> Any:
    matches = (each for each in parameters.get("parameter") or [] if each.get("name") == name)
    return next(matches, {}).get(value_key)


def _api_socket_url(value: str, base_url: str) -> str:
    socket_url = urlsplit(value)
    api_url = urlsplit(base_url)
    if not socket_url.scheme or not socket_url.netloc:
        raise OvokServiceError(OvokErrorDetails(INVALID_SOCKET_URL))
    on_api_host = (
        socket_url.scheme == SOCKET_SCHEME_FOR_API_SCHEME.get(api_url.scheme)
        and _host(socket_url) == _host(api_url)
        and socket_url.path == SOCKET_PATH
    )
    if not on_api_host:
        raise OvokServiceError(OvokErrorDetails(FOREIGN_SOCKET_URL))
    return value


def _host(url: SplitResult) -> tuple[str | None, int | None]:
    try:
        port = url.port
    except ValueError as error:
        raise OvokServiceError(OvokErrorDetails(INVALID_SOCKET_URL)) from error
    return url.hostname, port or DEFAULT_PORTS.get(url.scheme)
