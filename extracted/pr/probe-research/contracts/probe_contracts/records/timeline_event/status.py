"""Whether a span failed. Its `status` says only that it is over; a tool call can be `completed` and have failed.

Standard library only."""

from __future__ import annotations

from ...compat import StrEnum


class TimelineEventStatus(StrEnum):
    """The statuses our own writers send. Senders may use other words."""

    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CRASHED = "crashed"
    ERROR = "error"


class TimelineEventOutcome(StrEnum):
    """`attributes.outcome`: whether the span's work succeeded, as its producer recorded it."""

    SUCCEEDED = "succeeded"
    FAILED = "failed"
    UNKNOWN = "unknown"


FAILED_EVENT_STATUSES = frozenset({TimelineEventStatus.FAILED, TimelineEventStatus.CRASHED, TimelineEventStatus.ERROR})


def is_failed_event(status: str, outcome: object) -> bool:
    """The call finished and did not work (`outcome`), or did not finish (`status`)."""
    return status in FAILED_EVENT_STATUSES or outcome == TimelineEventOutcome.FAILED
