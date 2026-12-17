"""Lock-free replay and live tailing for saved local Sessions."""

import asyncio
from collections import deque
from collections.abc import Awaitable, Callable, Sequence
from pathlib import Path

from ...runtime.logging import get_logger
from .local_event_log_reader import wait_for_poll_or_signal
from .local_record import (
    LocalSessionEventCursorError,
    LocalSessionEventCursorExpiredError,
    LockFreeTailPrepareStatus,
    LockFreeTailStepStatus,
    _event_id,
    _require_event_number,
    compute_saved_event_retention,
)
from .local_saved import (
    DEFAULT_SAVED_EVENTS_READ_POLICY,
    SavedEventsReadPolicy,
)
from .local_store import (
    SavedEventsEnd,
    SavedSessionFence,
    read_saved_event_delta,
    read_saved_event_window,
)
from .models.common import EventId
from .models.events import (
    ClientEvent,
    SessionTerminatedEvent,
    SessionUpdatedEvent,
)
from .procedures.session import EventsReadParams

logger = get_logger(__name__)


def _is_terminal_session_event(event: ClientEvent) -> bool:
    payload = event.payload
    return isinstance(payload, SessionTerminatedEvent) or (
        isinstance(payload, SessionUpdatedEvent) and payload.session.status == "terminated"
    )


class SavedEventsTailSource:
    """``LockFreeTailSource`` backed by bounded ``<stem>.events.<n>.jsonl`` saved event files."""

    def __init__(
        self,
        journal_path: Path,
        params: EventsReadParams,
        *,
        initial_fence: SavedSessionFence,
        read_fence: Callable[[], Awaitable[SavedSessionFence | None]],
        max_retained_events: int,
        read_policy: SavedEventsReadPolicy = DEFAULT_SAVED_EVENTS_READ_POLICY,
        wake_signals: Sequence[asyncio.Event] = (),
        next_wake_signal: Callable[[], asyncio.Event] | None = None,
    ) -> None:
        self._journal_path = journal_path
        self._session_id = params.session_id
        self._fence = initial_fence
        self._pinned_created_at = initial_fence.created_at
        self._read_fence = read_fence
        self._max_retained_events = max_retained_events
        self._read_policy = read_policy
        self._wake_signals = wake_signals
        self._next_wake_signal = next_wake_signal
        self._cur_end: SavedEventsEnd | None = None
        self._after = 0
        self._latest_event_number = 0
        self._pending: deque[ClientEvent] = deque()
        self._terminated = False
        self._needs_post_start_refresh = True

    @property
    def poll_interval_seconds(self) -> float:
        return self._read_policy.poll_interval_seconds

    @property
    def latest_event_id(self) -> EventId:
        return _event_id(self._session_id, self._latest_event_number)

    def _expire(self, cursor: str, *, reason: str) -> LocalSessionEventCursorExpiredError:
        logger.warning(
            "local_session_saved_events_cursor_expired",
            session_id=self._session_id,
            cursor=cursor,
            reason=reason,
        )
        return LocalSessionEventCursorExpiredError(cursor, self._session_id)

    async def _load_verified_window(
        self, fence: SavedSessionFence
    ) -> tuple[SavedSessionFence | None, list[ClientEvent], SavedEventsEnd | None, bool]:
        """Return ``(fence, events, loaded_end, settled_failure)``."""
        current = fence
        for _ in range(self._read_policy.window_retries):
            end = current.saved_events
            if end is None or end.through != current.event_count:
                return current, [], None, current.event_count > 0
            window = await asyncio.to_thread(
                read_saved_event_window,
                self._journal_path,
                self._session_id,
                end,
                max_retained_events=self._max_retained_events,
                max_bytes=self._read_policy.max_event_file_bytes,
            )
            if window.events is not None:
                return current, window.events, end, False
            if not window.retryable:
                return current, [], None, True
            refreshed = await self._read_fence()
            if refreshed is None or refreshed.created_at != self._pinned_created_at:
                return None, [], None, False
            if refreshed.saved_events == end:
                return refreshed, [], None, True
            current = refreshed
        return current, [], None, False

    async def prepare(
        self,
        after: int,
        cursor_str: str,
        *,
        should_stop: Callable[[], bool],
    ) -> LockFreeTailPrepareStatus:
        if after > self._fence.event_count:
            raise LocalSessionEventCursorError(cursor_str, self._session_id)
        self._after = after
        self._latest_event_number = after

        fence = self._fence
        while True:
            (
                loaded_fence,
                initial_events,
                cur_end,
                settled_failure,
            ) = await self._load_verified_window(fence)
            if loaded_fence is None:
                return "ended"
            fence = loaded_fence
            if cur_end is not None or settled_failure or fence.event_count == 0:
                self._fence = fence
                self._cur_end = cur_end
                break
            if should_stop():
                return "stopped"
            dynamic_wake = self._next_wake_signal() if self._next_wake_signal is not None else None
            all_signals = (
                self._wake_signals if dynamic_wake is None else (*self._wake_signals, dynamic_wake)
            )
            await wait_for_poll_or_signal(self._read_policy.poll_interval_seconds, all_signals)
            if should_stop():
                return "stopped"
            refreshed = await self._read_fence()
            if refreshed is None or refreshed.created_at != self._pinned_created_at:
                return "ended"
            fence = refreshed

        retained, trimmed_through, reads_on_through = compute_saved_event_retention(
            initial_events,
            self._fence.event_count,
            max_retained_events=self._max_retained_events,
            refuses_cursors_before_saved_events=True,
        )
        if after < trimmed_through and trimmed_through > reads_on_through:
            raise self._expire(cursor_str, reason="initial_window_trimmed")
        self._pending = deque(
            event for event in retained if _require_event_number(event.event_id) > after
        )
        return "ready"

    def _pop_chunk(self, batch_size: int) -> tuple[list[ClientEvent], LockFreeTailStepStatus]:
        chunk_limit = min(max(1, batch_size), self._read_policy.max_batch_size)
        chunk: list[ClientEvent] = []
        while self._pending and len(chunk) < chunk_limit:
            event = self._pending.popleft()
            if _is_terminal_session_event(event):
                self._terminated = True
            chunk.append(event)
        if chunk:
            self._after = _require_event_number(chunk[-1].event_id)
            self._latest_event_number = self._after
        if self._terminated:
            return chunk, "ended"
        if self._pending:
            return chunk, "more"
        if self._fence.terminated and self._fence.event_count <= self._latest_event_number:
            return chunk, "ended"
        if (
            self._fence.saved_events != self._cur_end
            or self._fence.event_count > self._latest_event_number
        ):
            return chunk, "more"
        return chunk, "wait"

    async def read_next(self, batch_size: int) -> tuple[list[ClientEvent], LockFreeTailStepStatus]:
        refreshed_now = False
        if self._needs_post_start_refresh:
            self._needs_post_start_refresh = False
            post_start_fence = await self._read_fence()
            if post_start_fence is None or post_start_fence.created_at != self._pinned_created_at:
                self._pending.clear()
                return [], "ended"
            self._fence = post_start_fence
            refreshed_now = True

        if self._pending:
            return self._pop_chunk(batch_size)

        if not refreshed_now:
            next_fence = await self._read_fence()
            if next_fence is None or next_fence.created_at != self._pinned_created_at:
                return [], "ended"
            self._fence = next_fence
        next_fence = self._fence

        new_end = next_fence.saved_events
        if (
            new_end is not None
            and new_end.through == next_fence.event_count
            and new_end != self._cur_end
        ):
            delta_events: list[ClientEvent] | None = None
            if self._cur_end is not None:
                delta_events = await asyncio.to_thread(
                    read_saved_event_delta,
                    self._journal_path,
                    self._session_id,
                    self._cur_end,
                    new_end,
                    max_bytes=self._read_policy.max_event_file_bytes,
                )
            if delta_events is not None:
                if len(delta_events) > self._max_retained_events:
                    delta_trimmed = _require_event_number(
                        delta_events[-self._max_retained_events - 1].event_id
                    )
                    if self._after < delta_trimmed:
                        raise self._expire(
                            _event_id(self._session_id, self._after),
                            reason="delta_trimmed",
                        )
                    delta_events = delta_events[-self._max_retained_events :]
                self._cur_end = new_end
                new_events = [
                    event
                    for event in delta_events
                    if _require_event_number(event.event_id) > self._after
                ]
            else:
                (
                    reloaded_fence,
                    window_events,
                    loaded_end,
                    settled_failure,
                ) = await self._load_verified_window(next_fence)
                if reloaded_fence is None:
                    return [], "ended"
                self._fence = reloaded_fence
                if loaded_end is None:
                    if (
                        settled_failure or reloaded_fence.terminated
                    ) and reloaded_fence.event_count > self._after:
                        raise self._expire(
                            _event_id(self._session_id, self._after),
                            reason="window_unavailable",
                        )
                    return [], ("ended" if reloaded_fence.terminated else "wait")
                win_retained, win_trimmed, win_reads_on = compute_saved_event_retention(
                    window_events,
                    reloaded_fence.event_count,
                    max_retained_events=self._max_retained_events,
                    refuses_cursors_before_saved_events=True,
                )
                if self._after < win_trimmed and win_trimmed > win_reads_on:
                    raise self._expire(
                        _event_id(self._session_id, self._after),
                        reason="window_trimmed",
                    )
                self._cur_end = loaded_end
                new_events = [
                    event
                    for event in win_retained
                    if _require_event_number(event.event_id) > self._after
                ]
            if new_events:
                self._pending.extend(new_events)
                return self._pop_chunk(batch_size)
        elif next_fence.event_count > self._latest_event_number and (
            new_end is None or new_end.through != next_fence.event_count
        ):
            # Fence advanced without matching saved-event metadata (e.g. an older writer saved
            # without updating `saved_events`): expire immediately instead of polling forever.
            raise self._expire(
                _event_id(self._session_id, self._latest_event_number),
                reason="missing_saved_events_metadata",
            )

        if self._fence.terminated:
            if self._fence.event_count > self._latest_event_number:
                raise self._expire(
                    _event_id(self._session_id, self._latest_event_number),
                    reason="terminated_ahead_of_cursor",
                )
            return [], "ended"
        return [], "wait"


__all__ = [
    "SavedEventsTailSource",
    "compute_saved_event_retention",
]
