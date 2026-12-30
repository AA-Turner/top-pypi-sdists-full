"""Whether a span failed. Its `status` says only that it is over; a tool call can be `completed` and have failed.

Standard library only."""

from __future__ import annotations

from ...compat import StrEnum


class SpanStatus(StrEnum):
    """The statuses our own writers send. Senders may use other words."""

    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CRASHED = "crashed"
    ERROR = "error"


class SpanOutcome(StrEnum):
    """`attributes.outcome`: whether the span's work succeeded, as its producer recorded it."""

    SUCCEEDED = "succeeded"
    FAILED = "failed"
    UNKNOWN = "unknown"


FAILED_SPAN_STATUSES = frozenset({SpanStatus.FAILED, SpanStatus.CRASHED, SpanStatus.ERROR})


def is_failed_span(status: str, outcome: object) -> bool:
    """The call finished and did not work (`outcome`), or did not finish (`status`)."""
    return status in FAILED_SPAN_STATUSES or outcome == SpanOutcome.FAILED
