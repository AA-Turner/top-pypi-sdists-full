"""Errors the SDK raises, one class per kind of failure."""

from __future__ import annotations

from dataclasses import dataclass

FIRST_SERVER_ERROR_STATUS = 500


@dataclass(frozen=True)
class FieldError:
    """One invalid part of a request, named by its path.

    Attributes:
        message: What is wrong with the value.
        path: Location of the value in the request body, such as `("name", "0")`.
        code: Machine-readable error code, when the API sends one.
        validation: Name of the failed validation rule, when the API sends one.
    """

    message: str
    path: tuple[str, ...] = ()
    code: str | None = None
    validation: str | None = None


@dataclass(frozen=True)
class OvokErrorDetails:
    """Everything known about one failure; the fields of an `OvokError`.

    Attributes:
        message: Human-readable description.
        status: HTTP status, or None when no response arrived.
        code: Machine-readable error code from the response.
        type: Error type from the response.
        trace_id: Server trace ID; quote it when reporting the failure.
        request_id: Server request ID.
        retry_after_ms: How long to wait before retrying, from `Retry-After`.
        field_errors: Invalid parts of the request.
    """

    message: str
    status: int | None = None
    code: str | None = None
    type: str | None = None
    trace_id: str | None = None
    request_id: str | None = None
    retry_after_ms: int | None = None
    field_errors: tuple[FieldError, ...] = ()


class OvokError(Exception):
    """Every SDK failure; quote `trace_id` when reporting one.

    Catch this class to handle any SDK error. Its attributes copy `OvokErrorDetails`.

    Args:
        details: Everything known about the failure.

    Attributes:
        message: Human-readable description.
        status: HTTP status, or None when no response arrived.
        code: Machine-readable error code from the response.
        type: Error type from the response.
        trace_id: Server trace ID.
        request_id: Server request ID.
        retry_after_ms: How long to wait before retrying, from `Retry-After`.
        field_errors: Invalid parts of the request.
    """

    def __init__(self, details: OvokErrorDetails) -> None:
        super().__init__(details.message)
        self.message = details.message
        self.status = details.status
        self.code = details.code
        self.type = details.type
        self.trace_id = details.trace_id
        self.request_id = details.request_id
        self.retry_after_ms = details.retry_after_ms
        self.field_errors = details.field_errors


class OvokValidationError(OvokError):
    """The request was malformed or failed validation (400, 422)."""


class OvokAuthenticationError(OvokError):
    """Credentials are missing, invalid or expired (401)."""


class OvokPermissionError(OvokError):
    """The caller is signed in but not allowed to do this (403)."""


class OvokNotFoundError(OvokError):
    """The resource does not exist (404)."""


class OvokConflictError(OvokError):
    """The request conflicts with the current state, such as a duplicate (409) or a stale version (412)."""


class OvokRateLimitError(OvokError):
    """Too many requests (429); wait `retry_after_ms` before retrying."""


class OvokServiceError(OvokError):
    """The server failed or was unavailable (5xx)."""


class OvokConnectionError(OvokError):
    """No response arrived: the connection failed or timed out."""


class OvokTimeoutError(OvokConnectionError):
    """No response arrived before the request timed out."""


class OvokConfigError(OvokError):
    """A client option is invalid; raised when the client is constructed."""


ERROR_CLASS_BY_STATUS: dict[int, type[OvokError]] = {
    400: OvokValidationError,
    401: OvokAuthenticationError,
    403: OvokPermissionError,
    404: OvokNotFoundError,
    409: OvokConflictError,
    412: OvokConflictError,
    422: OvokValidationError,
    429: OvokRateLimitError,
}


def error_for_status(details: OvokErrorDetails) -> OvokError:
    """Build the `OvokError` subclass that matches `details.status`.

    Args:
        details: The failure, with its HTTP status.

    Returns:
        `OvokServiceError` for 5xx, a status-specific class where one exists, else `OvokError`.
    """
    status = details.status or 0
    if status >= FIRST_SERVER_ERROR_STATUS:
        return OvokServiceError(details)
    return ERROR_CLASS_BY_STATUS.get(status, OvokError)(details)


REGISTRATION_FAILED_MESSAGE = "Registration failed."
BAD_REQUEST = 400


def is_registration_failed(error: BaseException) -> bool:
    """Whether `error` is the API's generic refusal of a sign-up, such as an email already in use.

    Args:
        error: Any exception raised by `ovok.auth.register` or `register_practitioner`.

    Returns:
        True for the 400 `Registration failed.` answer.
    """
    return (
        isinstance(error, OvokValidationError)
        and error.status == BAD_REQUEST
        and error.message == REGISTRATION_FAILED_MESSAGE
    )


ACCOUNT_ERROR_MESSAGES = {
    "account_not_found": "Saved account was not found.",
    "account_expired": "This account's session has expired. Sign in again.",
}


class OvokAccountError(Exception):
    """A saved account cannot be used: `code` is `account_not_found` or `account_expired`.

    Args:
        code: Why the account cannot be used.

    Attributes:
        code: Why the account cannot be used.
    """

    def __init__(self, code: str) -> None:
        super().__init__(ACCOUNT_ERROR_MESSAGES[code])
        self.code = code
