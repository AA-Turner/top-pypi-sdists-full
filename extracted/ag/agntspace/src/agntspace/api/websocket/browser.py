"""WebSocket handler for the dock's browser panel — watch an agent's screen,
take it over, hand it back (bots B2, 2026-09-03).

**This file is the security boundary for the screen stream, the same way
``terminal.py`` is for the shell, and the gates are the same four, in the
same order, for the same reasons** (read that module's docstring — every
argument there applies here, with "a shell" replaced by "the user's
signed-in browser"):

  - **origin** — BEFORE ``accept()``: WebSockets are exempt from CORS, so
    any page the user visits could otherwise watch their signed-in screens
    and, during a take-over, drive them.
  - **loopback** — the peer must be on this machine.
  - **contract** — ``browser_read`` must be permitted by CONTRACT.md; the
    block tier turns the stream off exactly as it turns the tool off.
  - **activity** — the user's own world model records that a screen was
    watched, taken over, resumed, stopped (Rule 13).

Protocol (JSON text frames both ways; frames are base64 JPEG):
  client -> ``{"type":"watch","screen":"scr-…"}``       start streaming one screen
            ``{"type":"take_over"}`` / ``{"type":"resume"}`` / ``{"type":"stop"}``
            ``{"type":"input", ...}``                     ONLY while taken over — click /
                                                         move / wheel / key / type /
                                                         navigate / back / forward
  server -> ``{"type":"ready","screen":{…}}``
            ``{"type":"frame","data":"<b64>","url":..,"title":..,"status":..}``
            ``{"type":"screen","screen":{…}}``            status change
            ``{"type":"closed"}``                         the screen is gone
            ``{"type":"error","detail":"...","code":"..."}`` fatal; socket closes

Input payloads are forwarded and NEVER logged: what the user types into
their own session during a take-over is not the app's to record.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import logging

from fastapi import WebSocket, WebSocketDisconnect

from agntspace.api.websocket.origin import is_trusted_origin
from agntspace.infra.bind import is_loopback_host
from agntspace.integrations.browser_screens import ScreenPoolError

log = logging.getLogger(__name__)

__all__ = ["ws_browser_handler"]

_POLICY_VIOLATION = 1008
_CONTRACT_ACTION = "browser_read"


def _origin_is_trusted(websocket: WebSocket) -> bool:
    """Belt-and-braces with the global ``OriginGuard`` — same predicate,
    one implementation (``origin.is_trusted_origin``)."""
    return is_trusted_origin(websocket.headers.get("origin"), websocket.headers.get("host"))


def _peer_is_local(websocket: WebSocket) -> bool:
    """Fails CLOSED: a peer we cannot identify does not get the screen."""
    client = websocket.client
    if client is None or not client.host:
        return False
    return is_loopback_host(client.host)


async def _fail(websocket: WebSocket, detail: str, code: str) -> None:
    with contextlib.suppress(Exception):
        await websocket.send_json({"type": "error", "detail": detail, "code": code})
    with contextlib.suppress(Exception):
        await websocket.close(code=_POLICY_VIOLATION)


def _emit(activity: object | None, action: str, summary: str, details: dict) -> None:
    """Rule-13 event; loud on failure (the ``log`` vs ``record`` trap — see
    terminal.py and the B1 fix of 2026-09-03)."""
    if activity is None:
        return
    try:
        activity.log(  # type: ignore[attr-defined]
            category="security", action=action, summary=summary, details=details, importance="high",
        )
    except Exception:
        log.exception("browser ws: failed to record %s (Rule 13 event LOST)", action)


async def ws_browser_handler(websocket: WebSocket) -> None:
    """Stream one screen to one WebSocket; forward input while taken over."""
    app = websocket.app

    # --- Gate 1: origin, BEFORE accept ------------------------------------
    if not _origin_is_trusted(websocket):
        log.warning("browser ws refused: cross-origin handshake from %r", websocket.headers.get("origin"))
        await websocket.close(code=_POLICY_VIOLATION)
        return

    await websocket.accept()

    # --- Gate 2: loopback ---------------------------------------------------
    if not _peer_is_local(websocket):
        await _fail(websocket, "The agent's browser is only viewable from this machine.", "not_loopback")
        return

    # --- Gate 3: contract ---------------------------------------------------
    contract = getattr(app.state, "contract", None)
    if contract is None:
        await _fail(websocket, "Contract enforcement is unavailable.", "no_contract")
        return
    result = contract.check(_CONTRACT_ACTION)
    if not result.allowed:
        await _fail(
            websocket,
            "Watching the agent's browser is not permitted by your CONTRACT.md. To allow it, "
            "add `browser_read` to the `allow:` list in system/identity/CONTRACT.md.",
            "contract_denied",
        )
        return

    pool = getattr(app.state, "browser", None)
    # B3: the handoff broker rides beside the pool (None outside the owner).
    broker = getattr(app.state, "browser_handoffs", None)
    if pool is None:
        await _fail(websocket, "This process does not own the browser runtime (the web process does).", "browser_runtime_elsewhere")
        return

    activity = getattr(app.state, "activity_logger", None)
    screen = None
    pump: asyncio.Task[None] | None = None

    try:
        try:
            first = json.loads(await websocket.receive_text())
        except (WebSocketDisconnect, RuntimeError):
            return
        except Exception:
            await _fail(websocket, "Expected a JSON watch frame.", "bad_frame")
            return
        if first.get("type") != "watch" or not first.get("screen"):
            await _fail(websocket, "First frame must be {'type':'watch','screen':<id>}.", "bad_frame")
            return
        screen = pool.get(str(first["screen"]))
        if screen is None or screen.status == "closed":
            await _fail(websocket, f"No screen {first['screen']!r}.", "unknown_screen")
            return

        # --- Gate 4: activity -------------------------------------------
        screen.viewers += 1
        _emit(activity, "browser_screen_watched", f"User opened agent screen {screen.id} ({screen.agent_key}) in the dock",
              {"screen": screen.id, "agent_key": screen.agent_key, "url": screen.url})
        _ready = screen.to_dict()
        _ho = broker.pending_for_screen(screen.id) if broker is not None else None
        _ready["handoff"] = _ho.to_dict() if _ho is not None else None
        await websocket.send_json({"type": "ready", "screen": _ready})

        interval = 1.0 / max(0.2, float(getattr(pool, "fps", 2.0)))

        def _screen_frame() -> dict:
            """The screen row plus its pending handoff (kind, host, message) so
            the dock can draw the banner from one frame."""
            row = screen.to_dict()
            ho = broker.pending_for_screen(screen.id) if broker is not None else None
            row["handoff"] = ho.to_dict() if ho is not None else None
            return {"type": "screen", "screen": row}

        async def pump_frames() -> None:
            last_status = None
            while True:
                if screen.status == "closed" or pool.get(screen.id) is None:
                    with contextlib.suppress(Exception):
                        await websocket.send_json({"type": "closed"})
                    break
                try:
                    data = await pool.frame(screen)
                    await websocket.send_json({
                        "type": "frame", "data": base64.b64encode(data).decode("ascii"),
                        "url": screen.url, "title": screen.title, "status": screen.status,
                    })
                except Exception as exc:  # noqa: BLE001 — a missed frame is not fatal; a dead page is
                    log.debug("browser ws frame failed: %s", exc)
                    if pool.get(screen.id) is None:
                        break
                if screen.status != last_status:
                    last_status = screen.status
                    with contextlib.suppress(Exception):
                        await websocket.send_json(_screen_frame())
                await asyncio.sleep(interval)

        pump = asyncio.create_task(pump_frames())

        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except Exception:
                continue
            kind = msg.get("type")
            try:
                if kind == "take_over":
                    await pool.take_over(screen.id)
                    _emit(activity, "browser_screen_taken_over", f"User took over agent screen {screen.id} — the agent is blinded until Resume",
                          {"screen": screen.id, "agent_key": screen.agent_key, "url": screen.url})
                    await websocket.send_json({"type": "screen", "screen": screen.to_dict()})
                elif kind == "resume":
                    await pool.resume(screen.id)
                    _emit(activity, "browser_screen_resumed", f"User handed agent screen {screen.id} back",
                          {"screen": screen.id, "agent_key": screen.agent_key, "url": screen.url})
                    await websocket.send_json({"type": "screen", "screen": screen.to_dict()})
                elif kind == "stop":
                    await pool.stop(screen.id, reason="stopped_by_user")
                    _emit(activity, "browser_screen_stopped", f"User stopped agent screen {screen.id}",
                          {"screen": screen.id, "agent_key": screen.agent_key})
                    with contextlib.suppress(Exception):
                        await websocket.send_json({"type": "closed"})
                    break
                elif kind == "handoff_done":
                    # B3: the user finished the step they were handed; the agent
                    # learns only that it completed.
                    await pool.complete_handoff(screen.id)
                    _emit(activity, "browser_handoff_done_from_dock", f"User finished the handed-off step on agent screen {screen.id} and gave it back",
                          {"screen": screen.id, "agent_key": screen.agent_key, "url": screen.url})
                    await websocket.send_json(_screen_frame())
                elif kind == "handoff_cancel":
                    await pool.cancel_handoff(screen.id, reason="user_cancelled")
                    _emit(activity, "browser_handoff_cancelled_from_dock", f"User cancelled the handed-off step on agent screen {screen.id}",
                          {"screen": screen.id, "agent_key": screen.agent_key, "url": screen.url})
                    await websocket.send_json(_screen_frame())
                elif kind == "input":
                    # Forwarded, never logged.
                    await pool.dispatch_input(screen, {k: v for k, v in msg.items() if k != "type"})
            except ScreenPoolError as exc:
                with contextlib.suppress(Exception):
                    await websocket.send_json({"type": "notice", "code": exc.code, "detail": exc.detail})
            if pump.done():
                break

    except (WebSocketDisconnect, RuntimeError):
        pass
    except Exception:  # pragma: no cover
        log.exception("browser ws session failed")
    finally:
        if pump is not None:
            pump.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await pump
        if screen is not None:
            screen.viewers = max(0, screen.viewers - 1)
            _emit(activity, "browser_screen_unwatched", f"User closed the dock view of agent screen {screen.id}",
                  {"screen": screen.id, "agent_key": screen.agent_key})
        with contextlib.suppress(Exception):
            await websocket.close()
