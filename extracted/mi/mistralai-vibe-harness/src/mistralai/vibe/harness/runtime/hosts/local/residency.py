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
    when their Turn ends, or if durable eviction passes them. ``resident_history_bytes``, when
    set, keeps in memory only the newest history entries of a reopened Session's saved read
    model that fit in that many bytes, and the Turns from the first one that has not ended, lists
    one of them, or is the newest; the older entries, and the oldest Turns before that one, stay
    in the file and are read back when asked for (``None`` reads the whole history). Without
    ``restore_runtime_on_reopen``, a reopened root with no work to resume
    (``RuntimeSessionState.has_work_to_resume``) restores its Runtime only at its first command, so
    a Session only read or listed never restores it.
    ``max_retained_sessions``, when set, caps how many unheld ended root Session Trees stay in
    memory, forgetting the oldest first (``None`` keeps them until manager close).
    """

    idle_timeout_seconds: float | None = 60.0
    max_retained_events: int = 2_000
    resident_history_bytes: int | None = None
    restore_runtime_on_reopen: bool = True
    max_retained_sessions: int | None = None

    def __post_init__(self) -> None:
        delay = self.idle_timeout_seconds
        if delay is not None and (not math.isfinite(delay) or delay < 0):
            raise ValueError("Local idle timeout must be finite and non-negative")
        validate_max_retained_events(self.max_retained_events)
        if self.resident_history_bytes is not None and self.resident_history_bytes < 1:
            raise ValueError("Resident history bytes must be positive")
        if self.max_retained_sessions is not None and (
            isinstance(self.max_retained_sessions, bool)
            or not isinstance(self.max_retained_sessions, int)
            or self.max_retained_sessions < 0
        ):
            raise ValueError("Local max retained sessions must be a non-negative integer")


DEFAULT_LOCAL_SESSION_RESIDENCY_POLICY = LocalSessionResidencyPolicy()
