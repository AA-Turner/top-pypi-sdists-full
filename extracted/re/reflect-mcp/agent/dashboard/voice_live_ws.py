# @scry.entry
# id: code.voice-live-ws~10ac3e96
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:multi-pane", "multi-pane", "websocket",
#        "live-transcript", "push", "mirror", "scope:dashboard", "dashboard",
#        "weblab", "voice-multi-pane"]
# summary: >
#   The push side of the multi-pane Overseer's live transcript (unit U1,
#   weblab voice-multi-pane T1). WS /voice/live/ws sends a pane the same
#   answer GET /voice/live gives, the moment something changes: new rows,
#   the originator's live words, the Overseer's growing reply, call-state
#   changes and remote commands. snapshot() and fill() build that answer
#   for both the GET route and the socket, so the pane's drawing code is
#   one path. The socket wakes on voice_interim_words.notify() (a words
#   post, a row written, a call command or state report) and rechecks every
#   0.2 s for the rest; a heartbeat every 2 s lets the pane see a dead
#   socket. The pane sends hello {cursor, live, call, page, cmd, gen} and
#   state messages when its cursor, generation or command number change.
#   Weblab off answers close code 4404, no session 4401. GET /voice/live
#   stays as the pane's fallback. Also: voice live websocket, /voice/live/ws,
#   push live words, mirror websocket, live transcript push, 1.5 s poll
#   replaced, voice_live_ws, snapshot fill, gen echo, heartbeat.
# rationale: >
#   A pane that was not holding the call drew the live words only when its
#   1.5 s poll came round, so the transcript moved in steps. The server
#   already holds each update the moment the calling pane posts it; this
#   module pushes it to the other panes then.
# applies: >
#   changing how a second Overseer pane gets live words, rows or call state,
#   changing the /voice/live payload, debugging a mirror pane that stops
#   updating, adding a field to the live answer
# seeded_questions:
#   - "How does a second Overseer pane get the live transcript quickly?"
#   - "What does /voice/live/ws send?"
#   - "voice live websocket close codes"
#   - "How does the mirror fall back to polling?"
# depends_on:
#   - "design.overseer-multi-pane-call-sync~383d0d27"
# @scry.entry.end
"""WS /voice/live/ws: the answer of GET /voice/live, pushed on change."""
from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Callable, Optional

from fastapi import WebSocket, WebSocketDisconnect

from agent.dashboard import voice_call_state as _call_state
from agent.dashboard import voice_display as _display
from agent.dashboard import voice_interim_words as _words

_log = logging.getLogger(__name__)

# Rechecked this often when nothing woke the socket (call state changes
# that did not notify, a record written by another process).
TICK_S = 0.2
# A quiet socket sends {"type": "hb"} this often; the pane closes a socket
# that has said nothing for longer than its watchdog.
HEARTBEAT_S = 2.0
CLOSE_UNAUTHED = 4401
CLOSE_OFF = 4404


def snapshot(reg, user: str, ctrl: str, want: str, page: str):
    """What GET /voice/live reads: (rows result, words, call, call fp)."""
    out = _display.read_from(ctrl, want) if ctrl else \
        {"rows": [], "cursor": _display.NO_CURSOR, "reset": False}
    words = _words.get(ctrl) if ctrl else \
        {"seq": 0, "live": None, "live_agent": None}
    call = _call_state.call_object(reg.latest_for(user), page, reg._now())
    return out, words, call, _call_state.fingerprint(call)


def fill(out: dict, ctrl: str, words: dict, call, fp: str) -> dict:
    """Put the live words and the call onto a rows answer, as the GET does."""
    out["control_session_id"] = ctrl
    out["live"], out["live_seq"] = words["live"], words["seq"]
    out["live_agent"] = words["live_agent"]
    out["call"], out["call_fp"] = call, fp
    return out


class _Pane:
    """What one connected pane has, as it last said and as the server last
    pushed it. A push moves these on, as the pane does when it draws."""

    def __init__(self) -> None:
        self.hello = False
        self.page = ""
        self.cursor = ""
        self.live = None          # last live_seq the pane holds (None: not following)
        self.call = None          # last call_fp the pane holds
        self.cmd: Optional[int] = None   # last command applied; None: not the caller
        self.pushed_cmd = 0
        self.gen = 0

    def take(self, msg: dict) -> None:
        """Apply a hello or state message; only the keys it carries move."""
        if "page" in msg:
            self.page = str(msg.get("page") or "")[:120]
        if "cursor" in msg:
            self.cursor = str(msg.get("cursor") or "")
        if "live" in msg:
            self.live = msg["live"] if isinstance(msg["live"], int) else None
        if "call" in msg:
            self.call = str(msg.get("call") or "")
        if "gen" in msg and isinstance(msg["gen"], int):
            self.gen = msg["gen"]
        if "cmd" in msg:
            c = msg["cmd"]
            self.cmd = c if isinstance(c, int) and not isinstance(c, bool) else None
            if self.cmd is not None:
                self.pushed_cmd = self.cmd
        self.hello = True


def _change(pane: _Pane, reg, user: str, ctrl: str) -> Optional[dict]:
    """The answer to push now, or None when the pane has everything."""
    out, words, call, fp = snapshot(reg, user, ctrl, pane.cursor, pane.page)
    cmds: list = []
    if call and call.get("mine") and pane.cmd is not None:
        got = _call_state.take_commands(call["session_id"], pane.cmd, reg._now())
        cmds = [c for c in got if c.get("seq", 0) > pane.pushed_cmd]
    unchanged = (not out["rows"] and not out["reset"] and not cmds
                 and (pane.live is None or pane.live == words["seq"])
                 and (pane.call is None or pane.call == fp))
    if unchanged:
        return None
    fill(out, ctrl, words, call, fp)
    if call and call.get("mine") and pane.cmd is not None:
        out["cmds"] = cmds
        if cmds:
            pane.pushed_cmd = max(pane.pushed_cmd, max(c["seq"] for c in cmds))
    pane.cursor = out["cursor"]
    pane.live, pane.call = words["seq"], fp
    out["type"], out["gen"] = "live", pane.gen
    return out


def register(app, authed_fn: Callable, user_fn: Callable, mode_fn: Callable,
             window_id_fn: Callable, reg_fn: Callable) -> None:
    """WS /voice/live/ws. ``mode_fn(user)`` is the weblab treatment,
    ``window_id_fn()`` the current control session id, ``reg_fn()`` the
    session registry."""

    @app.websocket("/voice/live/ws")
    async def voice_live_ws(ws: WebSocket):
        if not authed_fn(ws):
            await ws.close(code=CLOSE_UNAUTHED)
            return
        user = user_fn(ws)
        if mode_fn(user) != "T1":
            await ws.close(code=CLOSE_OFF)
            return
        await ws.accept()
        loop = asyncio.get_running_loop()
        wake = asyncio.Event()
        off = _words.subscribe(lambda: loop.call_soon_threadsafe(wake.set))
        pane = _Pane()

        async def reader() -> None:
            while True:
                text = await ws.receive_text()
                try:
                    msg = json.loads(text)
                except ValueError:
                    continue
                if isinstance(msg, dict) and msg.get("type") in ("hello", "state"):
                    pane.take(msg)
                    wake.set()

        async def pusher() -> None:
            last_sent = time.monotonic()
            while True:
                try:
                    await asyncio.wait_for(wake.wait(), timeout=TICK_S)
                except asyncio.TimeoutError:
                    pass
                wake.clear()
                out = None
                if pane.hello:
                    out = _change(pane, reg_fn(), user, window_id_fn())
                if out is not None:
                    await ws.send_text(json.dumps(out))
                    last_sent = time.monotonic()
                elif time.monotonic() - last_sent >= HEARTBEAT_S:
                    await ws.send_text('{"type": "hb"}')
                    last_sent = time.monotonic()

        tasks = [asyncio.ensure_future(reader()), asyncio.ensure_future(pusher())]
        try:
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        finally:
            off()
            for t in tasks:
                t.cancel()
            for t in tasks:
                try:
                    await t
                except (asyncio.CancelledError, WebSocketDisconnect, RuntimeError):
                    pass
                except Exception:  # noqa: BLE001 - a socket that dies is not an error
                    _log.debug("voice_live_ws: socket ended", exc_info=True)
            try:
                await ws.close()
            except Exception:  # noqa: BLE001
                pass
