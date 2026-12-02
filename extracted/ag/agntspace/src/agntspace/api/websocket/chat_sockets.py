"""Per-conversation chat WebSocket registry.

Background delegation (Hermes borrow #1) needs a server-initiated push:
when a detached dispatch finishes, the result is persisted to the
conversation first, then any OPEN chat socket for that conversation gets
a lightweight ``{"type": "background_result", ...}`` frame telling the UI
to reload messages. A conversation with zero open sockets simply gets no
push — the persisted row is the durable truth and renders on next open.

Template: CanvasService's ``_connections`` set (api/websocket/canvas.py),
extended to key sockets per conversation. In-memory by design — sockets
die with the process (same stance as TurnRegistry, ADR 2026-04-19).
"""

from __future__ import annotations

import logging

from fastapi import WebSocket

log = logging.getLogger(__name__)


class ChatSocketRegistry:
    """Tracks open chat WebSockets keyed by conversation id."""

    def __init__(self) -> None:
        self._sockets: dict[str, set[WebSocket]] = {}

    def register(self, conversation_id: str, websocket: WebSocket) -> None:
        self._sockets.setdefault(conversation_id, set()).add(websocket)

    def unregister(self, conversation_id: str, websocket: WebSocket) -> None:
        conns = self._sockets.get(conversation_id)
        if not conns:
            return
        conns.discard(websocket)
        if not conns:
            self._sockets.pop(conversation_id, None)

    def open_count(self, conversation_id: str) -> int:
        return len(self._sockets.get(conversation_id, ()))

    async def push(self, conversation_id: str, payload: dict) -> int:
        """Send a JSON frame to every open socket for the conversation.

        Fail-soft per socket: a dead socket is dropped from the registry,
        never raises to the caller. Returns the number of successful sends.
        """
        sent = 0
        for ws in list(self._sockets.get(conversation_id, ())):
            try:
                await ws.send_json(payload)
                sent += 1
            except Exception:
                log.debug("chat_sockets: dropping dead socket for %s", conversation_id)
                self.unregister(conversation_id, ws)
        return sent
