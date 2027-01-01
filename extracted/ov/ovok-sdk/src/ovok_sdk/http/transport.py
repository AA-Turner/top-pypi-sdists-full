"""The pluggable transport that sends HTTP requests."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from http.client import HTTPException
from typing import Any, Protocol
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from ovok_sdk.errors import OvokConnectionError, OvokError, OvokErrorDetails, OvokTimeoutError

FIRST_SUCCESS_STATUS = 200
FIRST_REDIRECT_STATUS = 300
TEXT_ENCODING = "utf-8"
UNREACHABLE_MESSAGE = "Could not reach the Ovok API."
NOT_JSON_MESSAGE = "The Ovok API answered with a body that is not JSON."

# URLError and socket timeouts are OSErrors; HTTPException covers a cut-off response.
CONNECTION_FAILURES = (OSError, HTTPException)

OpenUrl = Callable[..., Any]


@dataclass(frozen=True)
class OvokRequest:
    """An HTTP request ready to send.

    Attributes:
        method: HTTP method.
        url: Absolute URL.
        headers: Request headers; never shown in `repr`.
        body: Encoded body, raw bytes such as a multipart upload, or None.
        timeout: Timeout in seconds.
    """

    method: str
    url: str
    headers: Mapping[str, str] = field(repr=False)
    body: str | bytes | None = field(repr=False)
    timeout: float


@dataclass(frozen=True)
class OvokResponse:
    """An HTTP response of any status.

    Attributes:
        status: HTTP status.
        headers: Response headers; never shown in `repr`.
        body: Decoded body text.
    """

    status: int
    headers: Mapping[str, str] = field(repr=False)
    body: str = field(repr=False)

    @property
    def is_success(self) -> bool:
        """Whether the status is 2xx."""
        return FIRST_SUCCESS_STATUS <= self.status < FIRST_REDIRECT_STATUS

    def header(self, name: str) -> str | None:
        """Return the header `name`, matched case-insensitively, or None."""
        wanted = name.lower()
        return next((value for key, value in self.headers.items() if key.lower() == wanted), None)

    def json(self) -> Any:
        """Parse the body as JSON.

        Returns:
            The parsed body, or None when it is empty.

        Raises:
            OvokError: The body is not JSON.
        """
        if self.body == "":
            return None
        try:
            return json.loads(self.body)
        except ValueError as error:
            raise OvokError(OvokErrorDetails(NOT_JSON_MESSAGE, status=self.status)) from error


class Transport(Protocol):
    """Sends one request; answers every HTTP status, raising only when no answer came."""

    def __call__(self, request: OvokRequest) -> OvokResponse:
        """Send `request` and return its response.

        Raises:
            OvokConnectionError: No response arrived.
        """
        ...


class UrllibTransport:
    """The default `Transport`, built on `urllib.request`.

    Args:
        open_url: Opens a request; defaults to `urllib.request.urlopen`.
    """

    def __init__(self, open_url: OpenUrl = urlopen) -> None:
        self._open_url = open_url

    def __call__(self, request: OvokRequest) -> OvokResponse:
        """Send `request` and return its response, whatever its status.

        Raises:
            OvokTimeoutError: No response arrived within the timeout.
            OvokConnectionError: The connection failed.
        """
        try:
            return self._exchange(request)
        except CONNECTION_FAILURES as error:
            raise _connection_error(error, request.timeout) from error

    def _exchange(self, request: OvokRequest) -> OvokResponse:
        prepared = Request(request.url, _encoded(request.body), dict(request.headers), method=request.method)
        try:
            with self._open_url(prepared, timeout=request.timeout) as reply:
                return _response(reply.status, reply.headers, reply.read())
        except HTTPError as error:
            with error:
                return _response(error.code, error.headers, error.read())


def _encoded(body: str | bytes | None) -> bytes | None:
    return body.encode(TEXT_ENCODING) if isinstance(body, str) else body


def _response(status: int, headers: Any, body: bytes) -> OvokResponse:
    return OvokResponse(status, dict(headers.items()), body.decode(TEXT_ENCODING, errors="replace"))


def _connection_error(error: BaseException, timeout: float) -> OvokConnectionError:
    timed_out = isinstance(error, TimeoutError) or isinstance(getattr(error, "reason", None), TimeoutError)
    if timed_out:
        return OvokTimeoutError(OvokErrorDetails(f"The request timed out after {timeout} s."))
    return OvokConnectionError(OvokErrorDetails(UNREACHABLE_MESSAGE))
