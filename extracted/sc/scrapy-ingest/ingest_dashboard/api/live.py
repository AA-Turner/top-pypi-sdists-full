"""WebSocket push when ingest job data changes (replaces browser polling)."""

from __future__ import annotations

import asyncio
import json
from contextlib import suppress
from dataclasses import dataclass
from hashlib import sha256
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect
from starlette.websockets import WebSocketState

from ..queries import IngestReader

# Crawl writes land in SQL/search from another process — hub polls for diffs (push only on change).
POLL_INTERVAL_SEC = 1.0


def _fingerprint(payload: dict[str, Any]) -> str:
    return sha256(
        json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()


def _snapshot(settings, sub: dict[str, Any]) -> dict[str, Any] | None:
    reader = IngestReader(settings)
    try:
        return reader.live_payload(sub)
    finally:
        reader.close()


@dataclass
class _Client:
    subscription: dict[str, Any] | None = None
    last_fp: str | None = None
    paused: bool = False


class LiveHub:
    def __init__(self, settings):
        self.settings = settings
        self._clients: dict[WebSocket, _Client] = {}
        self._poll_task: asyncio.Task | None = None

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._clients[websocket] = _Client()
        if self._poll_task is None or self._poll_task.done():
            self._poll_task = asyncio.create_task(self._poll_loop())

    async def disconnect(self, websocket: WebSocket) -> None:
        self._clients.pop(websocket, None)
        if not self._clients and self._poll_task is not None:
            self._poll_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._poll_task
            self._poll_task = None

    async def handle(self, websocket: WebSocket, message: dict[str, Any]) -> None:
        client = self._clients.get(websocket)
        if client is None:
            return
        op = message.get("op")
        if op == "pause":
            client.paused = bool(message.get("paused", True))
            if not client.paused:
                client.last_fp = None
            return
        if op != "subscribe" or message.get("channel") not in ("home", "job"):
            return
        client.subscription = message
        client.last_fp = None
        await self._push(websocket, client, force=True)

    async def _push(
        self, websocket: WebSocket, client: _Client, *, force: bool
    ) -> None:
        if client.paused or not client.subscription:
            return
        if websocket.client_state != WebSocketState.CONNECTED:
            return
        try:
            payload = await asyncio.to_thread(
                _snapshot, self.settings, client.subscription
            )
        except Exception as exc:
            with suppress(Exception):
                await websocket.send_json(
                    {"error": str(exc), "channel": client.subscription.get("channel")}
                )
            return
        if not payload:
            return
        fp = _fingerprint(payload)
        if force or fp != client.last_fp:
            client.last_fp = fp
            await websocket.send_json(payload)

    async def _poll_loop(self) -> None:
        try:
            while self._clients:
                for websocket, client in list(self._clients.items()):
                    await self._push(websocket, client, force=False)
                await asyncio.sleep(POLL_INTERVAL_SEC)
        except asyncio.CancelledError:
            raise


async def live_websocket(websocket: WebSocket, hub: LiveHub) -> None:
    await hub.connect(websocket)
    try:
        while True:
            message = await websocket.receive_json()
            if isinstance(message, dict):
                await hub.handle(websocket, message)
    except (WebSocketDisconnect, ValueError):
        pass
    finally:
        await hub.disconnect(websocket)