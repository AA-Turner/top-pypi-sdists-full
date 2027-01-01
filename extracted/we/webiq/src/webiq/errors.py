"""Web IQ SDK error classes."""

import logging
from typing import Any, Optional

from .types import ApiErrorResponse

logger = logging.getLogger(__name__)


class WebIQError(Exception):
    """Base exception for all Web IQ SDK errors."""

    pass


class APIConnectionError(WebIQError):
    """Raised when the SDK cannot connect to the API."""

    pass


class APIStatusError(WebIQError):
    """Raised when the API returns an error status code."""

    def __init__(
        self,
        status_code: int,
        message: str,
        *,
        body: Optional[Any] = None,
        request_id: Optional[str] = None,
        trace_id: Optional[str] = None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.body = body
        self.request_id = request_id
        self.trace_id = trace_id

    def _error_field(self, name: str) -> Optional[str]:
        if not isinstance(self.body, dict):
            return None
        value = self.body.get(name)
        if value is None or isinstance(value, str):
            return value
        logger.warning("Unexpected type for API error field %s: %s", name, type(value).__name__)
        return None

    @property
    def errorCode(self) -> Optional[str]:
        return self._error_field("errorCode")

    @property
    def errorCategory(self) -> Optional[str]:
        return self._error_field("errorCategory")

    @property
    def userMessage(self) -> Optional[str]:
        return self._error_field("userMessage")

    @property
    def technicalDetails(self) -> Optional[str]:
        return self._error_field("technicalDetails")

    @property
    def retryAfter(self) -> Optional[str]:
        return self._error_field("retryAfter")

    @property
    def requestId(self) -> Optional[str]:
        return (
            self.request_id if isinstance(self.request_id, str) else self._error_field("requestId")
        )

    @property
    def traceId(self) -> Optional[str]:
        """Trace ID, preferring transport metadata over the response body."""
        return self.trace_id if isinstance(self.trace_id, str) else self._error_field("traceId")

    @property
    def error(self) -> Optional[ApiErrorResponse]:
        """Return a typed view of recognized fields; the raw body is preserved."""
        if not isinstance(self.body, dict):
            return None
        fields = {
            name: self._error_field(name)
            for name in ApiErrorResponse.model_fields
            if name in self.body
        }
        return ApiErrorResponse(**fields) if fields else None


class RateLimitError(APIStatusError):
    """Raised for rate limits (429) or Browse crawl limits (430)."""

    @property
    def retry_after(self) -> Optional[str]:
        """The retry-after value from the API response body, if available."""
        if isinstance(self.body, dict):
            value = self.body.get("retryAfter")
            if value is not None:
                return str(value)
        return None


class AuthenticationError(APIStatusError):
    """Raised when authentication fails (401)."""

    pass


class BadRequestError(APIStatusError):
    """Raised when the API rejects an invalid request (400).

    This includes malformed or missing parameters and requests that require an
    ``appid`` when the caller is associated with multiple applications.
    """

    pass


class PermissionDeniedError(APIStatusError):
    """Raised when the request is rejected with HTTP 403.

    The caller is authenticated but is not permitted to use the endpoint,
    feature, or content. Inspect ``errorCode`` for the specific reason.
    """

    pass


class NotFoundError(APIStatusError):
    """Raised when the requested resource or Browse document is not found (404)."""

    pass
