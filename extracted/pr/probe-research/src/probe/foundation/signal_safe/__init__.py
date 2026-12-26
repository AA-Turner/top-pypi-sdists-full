"""signal_safe: what a signal handler that logs may interrupt, and still not wait for itself (DESIGN.md)."""

from probe.foundation.signal_safe.signal_safe import (
    HighMark,
    SignalSafeEvent,
    Tally,
    run_uninterrupted,
    get_caller_setup,
    keep_handlers_out,
    log_on_caller,
    post_to_caller,
)

__all__ = [
    "HighMark",
    "SignalSafeEvent",
    "Tally",
    "run_uninterrupted",
    "get_caller_setup",
    "keep_handlers_out",
    "log_on_caller",
    "post_to_caller",
]
