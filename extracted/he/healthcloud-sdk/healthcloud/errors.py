from __future__ import annotations

from typing import Any, Literal, TypedDict


class HealthCloudError(Exception):
    """Base SDK error."""


class V2SocketError(HealthCloudError):
    """Native V2 transport failure with fixed text and no upstream details."""


class EmptyConfigurationExportError(HealthCloudError, ValueError):
    """The server returned no export text, including a whitespace-only body.

    Also a ValueError for compatibility with callers of the previous SDK.
    No HTTP status is inferred from the bodyless transport result.
    """


class HTTPErrorMetadata(TypedDict, total=False):
    instance: str
    bearer: Literal["Bearer", 'Bearer error="invalid_token"']
    allow: list[str]
    retry_after: str


class HealthCloudHTTPError(HealthCloudError):
    """Raised when the gateway returns an HTTP 4xx or 5xx response.

    Attributes
    ----------
    status_code:
        The HTTP status code (400, 401, 404, 502, 504, …).
    message:
        Locally generated message.
    response_text:
        Retained for constructor compatibility. HTTP readers leave it unset.
    parsed_body:
        The status and any approved operation-specific fields.
    metadata:
        Approved correlation and HTTP header values, when present.
    """

    def __init__(
        self,
        status_code: int,
        message: str,
        response_text: str | None = None,
        parsed_body: Any | None = None,
        *,
        metadata: HTTPErrorMetadata | None = None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.response_text = response_text
        self.parsed_body = parsed_body
        self.metadata = metadata


class HealthCloudNetworkError(HealthCloudError):
    """Raised for transport-level failures (connection refused, DNS, timeout, etc.).

    Attributes
    ----------
    message:
        Human-readable description of the failure.
    cause:
        The original exception that triggered this error (e.g. an
        ``httpx.ConnectError`` or ``httpx.TimeoutException``).
    """

    def __init__(self, message: str, cause: BaseException | None = None):
        super().__init__(message)
        self.cause = cause
