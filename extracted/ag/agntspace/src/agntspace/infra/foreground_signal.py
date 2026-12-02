"""Foreground-activity signal — let background CPU work yield to live user requests.

The load-bearing rule (user, 2026-06-06): *user clicking on things and rapid
functionality must ALWAYS be prioritized* over background work.

The knowledge-graph build (and any other CPU-bound background pass) runs in a
worker thread, but CPU-bound Python holds the GIL — so even work in a dedicated
thread pool starves the asyncio event loop, making every HTTP request queue
behind it. The cure is cooperative: the background loop must yield the GIL the
instant a foreground request arrives, and run fast when the user is idle.

This module is the shared signal that makes that decision cheap:

- The outermost HTTP middleware calls ``mark()`` on every request (one float
  write).
- The background build calls ``is_active(window)`` between chunks of work and
  does a *real* micro-sleep when the answer is True, definitively handing the
  GIL to the loop thread so the queued request runs immediately.

**Thread safety**: ``_last`` is a single float. In CPython, a plain attribute
read and a plain attribute write are each a single, GIL-atomic bytecode op —
there are no torn reads, so the single-writer (loop thread) / many-reader
(worker threads) pattern needs no lock. (If a free-threaded build ever becomes
the default, wrap the two accessors in a ``threading.Lock``; the public surface
stays identical.)
"""

from __future__ import annotations

import time

# Default "a user is actively interacting" window. A request within this many
# seconds means the build should back off. ~2s comfortably spans the gap
# between a page nav and its fan-out of follow-up fetches without keeping the
# build throttled long after the user goes idle.
DEFAULT_ACTIVE_WINDOW_SECONDS: float = 2.0


class ForegroundActivitySignal:
    """Records when a foreground (user-facing) HTTP request last arrived.

    Constructed once in the lifespan, exposed on ``app.state.foreground_signal``
    (written by middleware) and injected onto background services that need to
    yield to live traffic (read by their worker threads).
    """

    __slots__ = ("_last",)

    def __init__(self) -> None:
        # Initialise far enough in the past that a fresh signal reads as
        # "idle" — the build should run at full speed until the first request.
        self._last: float = time.monotonic() - 3600.0

    def mark(self) -> None:
        """Stamp 'a user request just arrived'. Called per HTTP request.

        Single float write — GIL-atomic, lock-free, ~nanoseconds.
        """
        self._last = time.monotonic()

    def age_seconds(self) -> float:
        """Seconds since the most recent foreground request."""
        return time.monotonic() - self._last

    def is_active(self, window: float = DEFAULT_ACTIVE_WINDOW_SECONDS) -> bool:
        """True iff a foreground request arrived within ``window`` seconds."""
        return self.age_seconds() < window
