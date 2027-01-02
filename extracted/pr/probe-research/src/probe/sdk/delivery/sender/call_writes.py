"""What the outbox did with one call's writes (`track_call_writes`), read by that call alone: never a client-wide
counter that another thread or a delivery poll moves meanwhile (review of #6881 L2, #7035 I1 and F1)."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from ....foundation.compat.compat import StrEnum


class WriteOutcome(StrEnum):
    """Where one write of a call went."""

    LANDED = "landed"  # in the outbox
    SENT = "sent"  # to Probe now, around the outbox (below its free-space floor)
    DROPPED = "dropped"  # reached neither: on the client's `dropped_writes`
    REFUSED = "refused"  # refused for good before queueing (another run's, a refused slug), or set aside


class CallWrites:
    """The writes of one `track_call_writes()` block, counted by outcome. ``handed_back``: writes the outbox could
    not take that the caller promised to send itself (``should_hand_back``): nobody counted or reported them."""

    def __init__(self, *, should_hand_back: bool = False, is_queue_only: bool = False,
                 parent: CallWrites | None = None) -> None:
        self.n_landed = 0
        self.n_sent = 0
        self.n_dropped = 0
        self.n_refused = 0
        #: Why the last dropped one was (`notices.DropCause`): what a caller that must not lose a write says.
        self.drop_cause: str | None = None
        self.handed_back: list[str] = []
        self.should_hand_back = should_hand_back
        #: Inside `queue_only()`: journal appends only, never a send (inherited by an inner block).
        self.is_queue_only = is_queue_only
        #: False once the block has ended: a write that fails later is the client's loss, not this call's to send.
        self.is_open = True
        self._parent = parent
        #: Held across a hand-back and the block's end, which run on different threads (the backlog's, the call's):
        #: a write is taken back before the call reads `handed_back`, or refused and counted, never neither.
        self._hand_back_lock = threading.RLock()

    @property
    def is_all_landed(self) -> bool:
        """Whether a write landed in the outbox and none was dropped (nothing reached it: not landed)."""
        return self.n_landed > 0 and self.n_dropped == 0

    @property
    def is_lost(self) -> bool:
        """Whether a write of this call was dropped or refused: neither queued nor sent."""
        return self.n_dropped > 0 or self.n_refused > 0

    def count(self, outcome: WriteOutcome) -> None:
        """Count one write's outcome here and on every enclosing block."""
        call: CallWrites | None = self
        while call is not None:
            setattr(call, f"n_{outcome.value}", getattr(call, f"n_{outcome.value}") + 1)
            call = call._parent

    def take_back(self, what: str) -> bool:
        """Hand a write the outbox could not take back to this call, which sends it itself; False when this call
        made no such promise or has ended (the write is then lost, and counted where it failed)."""
        with self._hand_back_lock:
            if not (self.should_hand_back and self.is_open):
                return False
            self.handed_back.append(what)
            return True

    def end(self) -> None:
        """End the block: a write that fails from now on is counted where it failed, not handed back."""
        with self._hand_back_lock:
            self.is_open = False


#: The innermost open `track_call_writes()` block of this thread or task.
_call_writes: ContextVar[CallWrites | None] = ContextVar("probe_call_writes", default=None)


@contextmanager
def track_call_writes(*, should_hand_back: bool = False) -> Iterator[CallWrites]:
    """Count where this block's writes go. ``should_hand_back``: the caller sends any write the outbox cannot take
    itself, so the outbox makes no send of its own and hands it back (`CallWrites.handed_back`) uncounted and unsaid:
    only the last attempt says a write was lost. Counts reach enclosing blocks too; a hand-back promise does not."""
    parent = _call_writes.get()
    call = CallWrites(should_hand_back=should_hand_back, is_queue_only=parent is not None and parent.is_queue_only,
                      parent=parent)
    token = _call_writes.set(call)
    try:
        yield call
    finally:
        call.end()
        _call_writes.reset(token)


def get_call_writes() -> CallWrites | None:
    """The innermost open `track_call_writes()` block here, or None."""
    return _call_writes.get()


def count_call_write(outcome: WriteOutcome, call: CallWrites | None = None) -> None:
    """Count one write's outcome on ``call`` (default: the enclosing block, if any). A write that fails on another
    thread (a held write, `AppendBacklog`) passes the block it was made in."""
    call = call if call is not None else _call_writes.get()
    if call is not None:
        call.count(outcome)
