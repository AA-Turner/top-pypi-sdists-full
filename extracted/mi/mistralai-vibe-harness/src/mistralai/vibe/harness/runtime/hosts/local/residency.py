"""Operator-owned residency policy; Session semantics remain in Runtime."""

import math
from dataclasses import dataclass


def validate_max_retained_events(value: int) -> None:
    """Reject non-integer, boolean, or non-positive event retention limits."""
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError("Local max retained events must be an integer of at least 1")


@dataclass(frozen=True, slots=True)
class LocalSessionResidencyPolicy:
    """Operator-owned residency and in-memory event retention policy for local Sessions.

    ``idle_timeout_seconds`` releases safely idle executions after the delay (``None`` keeps
    them loaded). ``max_retained_events`` caps retained durable events in
    ``LocalSessionRecord.events`` while leaving any on-disk ``SessionEventLog`` complete;
    in-flight transient deltas and partial results are dropped when their entry completes,
    when their Turn ends, or if durable eviction passes them.
    """

    idle_timeout_seconds: float | None = 60.0
    max_retained_events: int = 2_000

    def __post_init__(self) -> None:
        delay = self.idle_timeout_seconds
        if delay is not None and (not math.isfinite(delay) or delay < 0):
            raise ValueError("Local idle timeout must be finite and non-negative")
        validate_max_retained_events(self.max_retained_events)


DEFAULT_LOCAL_SESSION_RESIDENCY_POLICY = LocalSessionResidencyPolicy()
