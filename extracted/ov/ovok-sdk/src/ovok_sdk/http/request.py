"""The description of one API call before it is sent, and the options a caller can set on it."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from ovok_sdk.errors import OvokConfigError, OvokErrorDetails
from ovok_sdk.values import finite_number


@dataclass(frozen=True)
class RequestOptions:
    """Per-request options; every method that calls the API takes them as `options=`.

    Attributes:
        timeout: Seconds each attempt may take, overriding the client's `timeout`; None keeps it.

    Raises:
        OvokConfigError: `timeout` is not a positive number.

    Examples:
        >>> ovok.fhir.read("Patient", patient_id, options=RequestOptions(timeout=5))
    """

    timeout: float | None = None

    def __post_init__(self) -> None:
        """Reject a timeout that is not a positive number."""
        if self.timeout is None or _is_positive(self.timeout):
            return
        raise OvokConfigError(OvokErrorDetails("timeout must be a positive number."))


def timeout_for(options: RequestOptions | None, default: float) -> float:
    """The timeout `options` sets, or `default` when it sets none."""
    return default if options is None or options.timeout is None else options.timeout


def _is_positive(value: object) -> bool:
    number = finite_number(value)
    return number is not None and number > 0


@dataclass(frozen=True)
class HttpRequest:
    """A call on the Ovok API; `idempotent` overrides the method's own retry safety.

    Attributes:
        method: HTTP method.
        path: Path relative to the client's base path, including any query string.
        body: JSON-serialisable body, a pre-encoded string, or None.
        headers: Extra request headers.
        idempotent: Whether the call may be retried; None decides by method.
    """

    method: str
    path: str
    body: Any = None
    headers: Mapping[str, str] = field(default_factory=dict)
    idempotent: bool | None = None
