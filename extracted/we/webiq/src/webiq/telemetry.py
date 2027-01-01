"""Telemetry support for tracking API requests."""

import logging
from dataclasses import dataclass
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TelemetryEvent:
    """
    Event emitted for each API request attempt.

    Attributes:
        method: HTTP method (GET, POST, etc.)
        path: API path
        transport: Transport type (e.g. 'http')
        attempt: Attempt number (1-based)
        status_code: HTTP status code (if available)
        request_id: Request ID from response headers
        trace_id: Trace ID from response body
        retry_after: Retry-after value (if rate limited)
        elapsed_ms: Request duration in milliseconds
        response_size_bytes: Size of the response body in bytes (if a response
            was received)
        error: Exception (if request failed)
        error_body: Error response body (if status >= 400)
    """

    method: str
    path: str
    transport: str
    attempt: int
    status_code: Optional[int] = None
    request_id: Optional[str] = None
    trace_id: Optional[str] = None
    retry_after: Optional[str] = None
    elapsed_ms: Optional[int] = None
    response_size_bytes: Optional[int] = None
    error: Optional[Exception] = None
    error_body: Optional[Any] = None


TelemetryHook = Callable[[TelemetryEvent], None]


def safe_call(hook: Optional[TelemetryHook], event: TelemetryEvent) -> None:
    """Safely invoke a telemetry hook, ignoring any exceptions."""
    if hook:
        try:
            hook(event)
        except Exception as e:
            # Silently ignore telemetry errors to prevent affecting main functionality
            logger.debug(f"Telemetry hook failed: {e}")
