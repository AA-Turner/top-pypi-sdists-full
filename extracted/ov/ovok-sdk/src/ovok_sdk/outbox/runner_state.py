"""What the outbox runner remembers between requests."""

from __future__ import annotations

import threading
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

from ovok_sdk.outbox.models import OutboxFailure, OutboxItem, OutboxSentItem, observations_of
from ovok_sdk.outbox.policy import PauseLadder, PauseReason

RECENTLY_SENT_LIMIT = 50


@dataclass(frozen=True)
class RunnerView:
    """What the runner is doing, as a snapshot reports it.

    Attributes:
        sending: Items in the request being sent now.
        offline: Whether the last request could not reach the server.
        paused_until: When sending resumes, in epoch milliseconds.
        last_error: The most recent failure since an item last went through.
    """

    sending: int
    offline: bool
    paused_until: int | None
    last_error: OutboxFailure | None


class RunnerState:
    """Pauses, connectivity, what is planned or sending, and what was sent.

    Args:
        now: Returns the current time, in epoch milliseconds.
    """

    def __init__(self, now: Callable[[], int]) -> None:
        self._now = now
        self._lock = threading.Lock()
        self._pauses = PauseLadder()
        self._claimed: set[str] = set()
        self._sending: set[str] = set()
        self._superseded: set[str] = set()
        self._recent: deque[OutboxSentItem] = deque(maxlen=RECENTLY_SENT_LIMIT)
        self._offline = False
        self._last_error: OutboxFailure | None = None
        self._paused_until = 0

    def view(self) -> RunnerView:
        """Return what the runner is doing now."""
        with self._lock:
            return RunnerView(len(self._sending), self._offline, self._paused_until_time(), self._last_error)

    def paused_until(self) -> int | None:
        """Return when a pause the server asked for ends, or None when there is none."""
        with self._lock:
            return self._paused_until_time()

    def is_offline(self) -> bool:
        """Return whether the last request could not reach the server."""
        return self._offline

    def pause(self, reason: PauseReason, retry_after_ms: int | None, failure: OutboxFailure) -> None:
        """Stop sending for as long as the reason asks."""
        with self._lock:
            self._paused_until = self._now() + self._pauses.duration_ms(reason, retry_after_ms)
            self._last_error = failure

    def went_offline(self, failure: OutboxFailure) -> None:
        """Remember that the server could not be reached."""
        with self._lock:
            self._offline = True
            self._last_error = failure

    def failed(self, failure: OutboxFailure) -> None:
        """Remember the latest failure."""
        with self._lock:
            self._last_error = failure

    def succeeded(self) -> None:
        """A request went through: the outbox is online and its pauses start over."""
        with self._lock:
            self._offline = False
            self._last_error = None
            self._pauses.reset()

    def claim(self, item_id: str) -> None:
        """Mark an item as planned for a request."""
        with self._lock:
            self._claimed.add(item_id)

    def release(self, item_id: str) -> None:
        """Mark an item as no longer planned."""
        with self._lock:
            self._claimed.discard(item_id)

    def start_sending(self, item_id: str) -> None:
        """Mark an item as in the request being sent."""
        with self._lock:
            self._sending.add(item_id)

    def stop_sending(self, item_id: str) -> None:
        """Mark an item as no longer being sent."""
        with self._lock:
            self._sending.discard(item_id)

    def supersede(self, item_id: str) -> None:
        """A stored item was replaced or deleted: whatever is planned or sending for it is stale."""
        with self._lock:
            if item_id in self._claimed:
                self._superseded.add(item_id)

    def was_superseded(self, item_id: str) -> bool:
        """Return True once if the item was superseded since it was planned."""
        with self._lock:
            superseded = item_id in self._superseded
            self._superseded.discard(item_id)
            return superseded

    def remember(self, item: OutboxItem) -> None:
        """Add a sent item to the recently sent list."""
        observations = observations_of(item)
        sent = OutboxSentItem(
            id=item.id,
            kind=item.kind,
            group=item.group,
            seq=item.seq,
            recorded_at=item.recorded_at,
            sent_at=self._now(),
            code=observations[0].get("code") if observations else None,
        )
        with self._lock:
            self._recent.appendleft(sent)

    def recently_sent(self) -> list[OutboxSentItem]:
        """Return the last sent items, newest first."""
        with self._lock:
            return list(self._recent)

    def _paused_until_time(self) -> int | None:
        return self._paused_until if self._now() < self._paused_until else None
