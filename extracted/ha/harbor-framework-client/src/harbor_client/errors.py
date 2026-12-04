# The two transport-failure types are re-exported, not defined here: this module holds the classes
# named for a RESPONSE status, and neither a timeout (FSDK-1585) nor a failed connection
# (FSDK-1573) has one. Importing them keeps `from <sdk>.errors import ...` the one place a caller
# looks for the SDK's error types.
from .net.transport.api_error import ApiConnectionError, ApiError, ApiTimeoutError
from typing import Any, Dict, Optional, Type


class BadRequestError(ApiError):
    """Raised on HTTP 400 responses."""

    def __init__(self, body: Any = None, headers: Optional[Dict[str, str]] = None):
        super().__init__(
            status=400,
            status_code=400,
            headers=headers,
            body=body,
        )


class UnauthorizedError(ApiError):
    """Raised on HTTP 401 responses."""

    def __init__(self, body: Any = None, headers: Optional[Dict[str, str]] = None):
        super().__init__(
            status=401,
            status_code=401,
            headers=headers,
            body=body,
        )


class ForbiddenError(ApiError):
    """Raised on HTTP 403 responses."""

    def __init__(self, body: Any = None, headers: Optional[Dict[str, str]] = None):
        super().__init__(
            status=403,
            status_code=403,
            headers=headers,
            body=body,
        )


class NotFoundError(ApiError):
    """Raised on HTTP 404 responses."""

    def __init__(self, body: Any = None, headers: Optional[Dict[str, str]] = None):
        super().__init__(
            status=404,
            status_code=404,
            headers=headers,
            body=body,
        )


class ConflictError(ApiError):
    """Raised on HTTP 409 responses."""

    def __init__(self, body: Any = None, headers: Optional[Dict[str, str]] = None):
        super().__init__(
            status=409,
            status_code=409,
            headers=headers,
            body=body,
        )


class GoneError(ApiError):
    """Raised on HTTP 410 responses."""

    def __init__(self, body: Any = None, headers: Optional[Dict[str, str]] = None):
        super().__init__(
            status=410,
            status_code=410,
            headers=headers,
            body=body,
        )


class TooManyRequestsError(ApiError):
    """Raised on HTTP 429 responses."""

    def __init__(self, body: Any = None, headers: Optional[Dict[str, str]] = None):
        super().__init__(
            status=429,
            status_code=429,
            headers=headers,
            body=body,
        )


class InternalServerError(ApiError):
    """Raised on HTTP 500 responses."""

    def __init__(self, body: Any = None, headers: Optional[Dict[str, str]] = None):
        super().__init__(
            status=500,
            status_code=500,
            headers=headers,
            body=body,
        )


class BadGatewayError(ApiError):
    """Raised on HTTP 502 responses."""

    def __init__(self, body: Any = None, headers: Optional[Dict[str, str]] = None):
        super().__init__(
            status=502,
            status_code=502,
            headers=headers,
            body=body,
        )


class ServiceUnavailableError(ApiError):
    """Raised on HTTP 503 responses."""

    def __init__(self, body: Any = None, headers: Optional[Dict[str, str]] = None):
        super().__init__(
            status=503,
            status_code=503,
            headers=headers,
            body=body,
        )


class GatewayTimeoutError(ApiError):
    """Raised on HTTP 504 responses."""

    def __init__(self, body: Any = None, headers: Optional[Dict[str, str]] = None):
        super().__init__(
            status=504,
            status_code=504,
            headers=headers,
            body=body,
        )


_STATUS_TO_ERROR: Dict[int, Type[ApiError]] = {
    400: BadRequestError,
    401: UnauthorizedError,
    403: ForbiddenError,
    404: NotFoundError,
    409: ConflictError,
    410: GoneError,
    429: TooManyRequestsError,
    500: InternalServerError,
    502: BadGatewayError,
    503: ServiceUnavailableError,
    504: GatewayTimeoutError,
}


def subclass_for_code(status_code: int) -> Type[ApiError]:
    """Return the typed exception class for an HTTP status code, or ApiError if unmapped."""
    return _STATUS_TO_ERROR.get(status_code, ApiError)
