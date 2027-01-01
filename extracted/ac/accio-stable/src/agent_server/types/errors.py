from __future__ import annotations

from enum import Enum
from typing import Any, Mapping, Optional


class ErrorCode(str, Enum):
    """Agent Server-owned API and Turn settlement errors."""

    REQUEST_ERROR = "request_error"
    NOT_FOUND = "not_found"
    CLEANUP_FAILED = "cleanup_failed"
    NATIVE_HISTORY_WRITE_FAILED = "native_history_write_failed"
    TRAJECTORY_WRITE_FAILED = "trajectory_write_failed"
    CANCELLED = "cancelled"
    CREATE_ALREADY_CALLED = "create_already_called"
    BACKEND_ERROR = "backend_error"
    STOP_UNCONFIRMED = "stop_unconfirmed"
    PROXY_SCOPE_FAILED = "proxy_scope_failed"
    BACKEND_TIMEOUT = "backend_timeout"
    PROXY_DRAIN_FAILED = "proxy_drain_failed"


class ApiError(Exception):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: Optional[Mapping[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = dict(details) if details is not None else None


class HarnessError(Exception):
    """A Harness failure with optional structured diagnostic facts."""

    def __init__(self, message: str, details: Optional[Mapping[str, Any]] = None) -> None:
        super().__init__(message)
        self.details = dict(details or {})


class HarnessTransportError(HarnessError):
    """The native Harness process or endpoint could not be reached."""


class HarnessProcessError(HarnessError):
    """The native Harness process exited with a nonzero status."""
