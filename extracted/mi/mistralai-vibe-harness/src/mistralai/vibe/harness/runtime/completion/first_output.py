"""The stream guard of the model call that runs in this task."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from .profile.stream_guard import StreamGuard

# The code that consumes the stream owns the guard, but each provider owns its retry loop
# and its HTTP timeouts. The task context carries the guard between them, so no provider
# API changes.
active_stream_guard: ContextVar[StreamGuard | None] = ContextVar(
    "active_stream_guard", default=None
)


@contextmanager
def activate_stream_guard(guard: StreamGuard) -> Iterator[StreamGuard]:
    """Make `guard` the active stream guard until the block exits, even when cancelled."""
    token = active_stream_guard.set(guard)
    try:
        yield guard
    finally:
        active_stream_guard.reset(token)
