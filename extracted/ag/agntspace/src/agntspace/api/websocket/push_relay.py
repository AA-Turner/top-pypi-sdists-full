"""Web-process relay — turns cross-process ``ws_push_signal`` rows into
live chat-socket reloads.

Channel messages are stored by the SCHEDULER process, but the chat
WebSocket registry (``chat_sockets``) is in-memory in the WEB process, so
the scheduler cannot push to an open browser socket directly. This
background loop (started only where HTTP is served — web / singleton)
polls the shared ``ws_push_signal`` table and, for each conversation that
received a channel message, pushes a ``{"type": "background_result"}``
frame to any open socket for that conversation. The UI already handles
that frame by reloading the conversation's messages
(``ui/src/hooks/useChat.ts``), so no client change is needed.

Conversations with no open socket are a no-op — the persisted rows are
the durable truth and render on next open. The signal is drained (deleted)
on read, so it fires at most once regardless of how many web tabs exist.
"""

from __future__ import annotations

import asyncio
import logging

log = logging.getLogger(__name__)

_DEFAULT_INTERVAL = 1.5  # seconds between polls — near-instant, negligible cost when idle


class WsPushRelay:
    """Polls ``ws_push_signal`` and nudges open chat sockets to reload."""

    def __init__(
        self,
        memory: object,
        chat_sockets: object,
        *,
        interval: float = _DEFAULT_INTERVAL,
    ) -> None:
        self._memory = memory
        self._chat_sockets = chat_sockets
        self._interval = interval
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
        self._task = None

    async def _tick(self) -> int:
        """One drain→push cycle. Returns the number of sockets nudged.

        Extracted from the loop so it can be unit-tested deterministically
        without relying on sleep timing.
        """
        pushed = 0
        conv_ids = await self._memory.drain_ws_push_signals()
        for cid in conv_ids:
            # Only touch conversations someone actually has open — everything
            # else is a durable-row no-op (it renders on next open).
            if self._chat_sockets.open_count(cid) > 0:
                await self._chat_sockets.push(cid, {"type": "background_result"})
                pushed += 1
        return pushed

    async def _loop(self) -> None:
        log.debug("ws push relay started (interval=%.1fs)", self._interval)
        while True:
            try:
                await self._tick()
            except asyncio.CancelledError:
                break
            except Exception:
                log.debug("ws push relay iteration failed", exc_info=True)
            await asyncio.sleep(self._interval)
        log.debug("ws push relay stopped")
