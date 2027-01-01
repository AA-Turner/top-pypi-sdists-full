"""Cekura SDK exceptions."""

from __future__ import annotations

from typing import Any, Optional


class CekuraError(Exception):
    """Base exception for all Cekura SDK errors."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class AuthenticationError(CekuraError):
    """Raised when the API key is invalid or missing."""

    def __init__(self, message: str = "Authentication failed. Check your CEKURA_API_KEY.") -> None:
        super().__init__(message)


class APIError(CekuraError):
    """Raised when the API returns an error response."""

    def __init__(
        self,
        message: str,
        status_code: int,
        response_body: Optional[Any] = None,
    ) -> None:
        self.status_code = status_code
        self.response_body = response_body
        if response_body:
            detail = response_body if isinstance(response_body, str) else str(response_body)
            message = f"{message}: {detail}"
        super().__init__(message)


class NotFoundError(APIError):
    """Raised when a resource is not found (404)."""

    def __init__(self, message: str = "Resource not found.", response_body: Optional[Any] = None) -> None:
        super().__init__(message, status_code=404, response_body=response_body)


class RateLimitError(APIError):
    """Raised when the API rate limit is exceeded (429)."""

    def __init__(
        self,
        message: str = "Rate limit exceeded.",
        retry_after: Optional[str] = None,
        response_body: Optional[Any] = None,
    ) -> None:
        self.retry_after = retry_after
        super().__init__(message, status_code=429, response_body=response_body)


class ServerError(APIError):
    """Raised when the API returns a 5xx error."""

    def __init__(
        self,
        message: str = "Server error.",
        status_code: int = 500,
        response_body: Optional[Any] = None,
    ) -> None:
        super().__init__(message, status_code=status_code, response_body=response_body)
