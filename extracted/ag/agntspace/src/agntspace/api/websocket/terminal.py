"""WebSocket handler for the dock's interactive terminal (2026-07-15).

**This file is the security boundary for the terminal, and that is the whole
reason it exists as its own module.** Phase 0 of `tasks/plan-dock.md` — the
owner's first instruction on this work was "guard rails first, then terminal" —
lands here, because the gates it demands are all checks a *client* must pass, and
a client only exists at this seam:

  - **origin** (0.2a): the handshake must not come from another site's web page.
  - **loopback** (0.2): the peer must be on this machine.
  - **contract** (0.3): ``run_terminal`` must be permitted by CONTRACT.md.
  - **activity** (0.5): the user's own world model must record that a shell
    opened and closed (Rule 13).

The origin gate is not in the plan; it was found by probing the shipped route and
is the reason the loopback gate means anything. WebSockets are exempt from CORS
and same-origin, so any page you visit can open one to ``127.0.0.1`` — and its
peer address IS loopback, so the loopback check waves it through. §9.8 accepts
unauthenticated local sockets because "local code execution already defeated the
threat model"; a web page has no local code execution, which is exactly why it is
the caller that gains something by asking, and why a terminal without this gate is
drive-by RCE. See ``_origin_is_trusted``.

Why the checks are HERE and not in middleware: ``ContractMiddleware`` is a
``BaseHTTPMiddleware`` and **cannot see WebSocket scope at all**. It will not do
this for you, and a reader who assumes the middleware stack covers every route
will assume wrong. Rule 3 says never route around the contract; for WebSockets,
not routing around it means calling it by hand.

Protocol (JSON text frames both ways):
  client -> ``{"type":"start","rows":N,"cols":N}``    open the shell
            ``{"type":"input","data":"..."}``          keystrokes
            ``{"type":"resize","rows":N,"cols":N}``    window size
  server -> ``{"type":"ready","shell":"..."}``         shell is live
            ``{"type":"output","data":"..."}``         shell output
            ``{"type":"exit"}``                        shell ended
            ``{"type":"error","detail":"...","code":"..."}`` fatal; socket closes
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging

from fastapi import WebSocket, WebSocketDisconnect

from agntspace.api.websocket.origin import is_trusted_origin
from agntspace.infra.bind import is_loopback_host
from agntspace.terminal import (
    TerminalSession,
    TerminalSessionLimit,
    TerminalUnavailable,
)

log = logging.getLogger(__name__)

__all__ = ["ws_terminal_handler"]

# WebSocket close code for a policy violation (RFC 6455 §7.4.1). The right code
# for "you are not allowed", as opposed to 1011 (server error) — a client
# reading codes should not retry this.
_POLICY_VIOLATION = 1008

_CONTRACT_ACTION = "run_terminal"


def _origin_is_trusted(websocket: WebSocket) -> bool:
    """Belt-and-braces: the same Origin check the global middleware already ran.

    `WebSocketOriginGuard` (installed in `create_app`) refuses a cross-origin
    handshake for EVERY WebSocket route before it reaches any handler, so in a
    correctly wired app this is redundant — and it stays anyway, for the same
    reason `_peer_is_local` stays under `infra/bind.py`'s policy: the terminal is
    the one route where being wrong means arbitrary code execution as the user,
    and it should not depend on a line in `main.py` that someone could reorder or
    drop without ever opening this file. It is one delegating call, so the cost of
    the redundancy is a function call and the benefit is that the highest-
    consequence route carries its own gate.

    The LOGIC lives in `origin.is_trusted_origin` — a pure function shared with
    the middleware. Two copies of a security predicate is how they drift apart,
    and a drifted redundant check is worse than none: it looks like defence.

    See `api/websocket/origin.py` for why a loopback check cannot cover this.
    """
    return is_trusted_origin(
        websocket.headers.get("origin"), websocket.headers.get("host")
    )


def _peer_is_local(websocket: WebSocket) -> bool:
    """True when the socket's peer is on this machine.

    Belt-and-braces with ``infra/bind.py``: that refuses a non-loopback BIND, so
    in a correctly configured install no remote peer can reach this at all. This
    check survives someone setting ``allow_remote_bind = true`` — at which point
    every other route is exposed by the operator's explicit decision, but a shell
    is a different order of consequence and does not ride along on that decision.
    0.1 is policy; this is the belt.

    Fails CLOSED: a peer we cannot identify is not one we hand a shell to.
    """
    client = websocket.client
    if client is None or not client.host:
        return False
    return is_loopback_host(client.host)


async def _fail(websocket: WebSocket, detail: str, code: str) -> None:
    """Tell the client why, then close. Never leave a socket hanging silently."""
    with contextlib.suppress(Exception):
        await websocket.send_json({"type": "error", "detail": detail, "code": code})
    with contextlib.suppress(Exception):
        await websocket.close(code=_POLICY_VIOLATION)


def _emit(activity: object | None, action: str, summary: str, details: dict) -> None:
    """Record a Rule-13 event, loudly on failure.

    Deliberately NOT wrapped in a blanket ``suppress``. The obvious shape here is
    "best-effort telemetry, never break the feature for it" — and it is a trap:
    the logger lives at ``app.state.activity_logger`` and its method is ``log``,
    not ``record``, so a plausible-looking wrong call raises AttributeError. A
    suppress would swallow that and ship a terminal that emits NOTHING, with the
    agent blind to every shell the user opens, and no test to notice — the event
    is not on the socket's happy path, so nothing else fails.

    So: a missing logger is tolerated (it is optional wiring), but a logger that
    is present and rejects the call is logged at exception level. The shell still
    opens — refusing to give the user a terminal because a log line failed would
    be the wrong trade — but the failure is visible instead of silent.
    """
    if activity is None:
        return
    try:
        activity.log(  # type: ignore[attr-defined]
            category="security",
            action=action,
            summary=summary,
            details=details,
            importance="high",
        )
    except Exception:
        log.exception("terminal: failed to record %s (Rule 13 event LOST)", action)


async def ws_terminal_handler(websocket: WebSocket) -> None:
    """Run one interactive shell for one WebSocket."""
    app = websocket.app

    # --- Gate 1: origin (Phase 0.2a, 2026-07-15) --------------------------
    # BEFORE accept(), and first, for two reasons. First: it is the case the
    # loopback check cannot see — a web page's socket has a loopback peer and
    # sails straight through. Second: refusing the HANDSHAKE (rather than
    # accepting and then sending a polite error) means another site's page never
    # learns this route exists, and never holds a connection even briefly. Our
    # own UI is same-origin by construction, so nothing legitimate is ever
    # refused here — which is exactly why this one gets no friendly message.
    if not _origin_is_trusted(websocket):
        origin = websocket.headers.get("origin")
        log.warning("terminal refused: cross-origin handshake from %r", origin)
        await websocket.close(code=_POLICY_VIOLATION)
        return

    await websocket.accept()

    # --- Gate 2: loopback (Phase 0.2) -------------------------------------
    # AFTER accept, unlike origin: a remote peer can be a legitimate user who set
    # allow_remote_bind and browsed from another machine. They deserve to be told
    # why, which needs an accepted socket to send it on.
    if not _peer_is_local(websocket):
        peer = websocket.client.host if websocket.client else "<unknown>"
        log.warning("terminal refused: non-loopback peer %s", peer)
        await _fail(
            websocket,
            "The terminal is only available from this machine.",
            "not_loopback",
        )
        return

    # --- Gate 3: contract (Phase 0.3) -------------------------------------
    contract = getattr(app.state, "contract", None)
    if contract is None:
        await _fail(websocket, "Contract enforcement is unavailable.", "no_contract")
        return
    result = contract.check(_CONTRACT_ACTION)
    if not result.allowed:
        # Default-deny means a contract that has never heard of `run_terminal`
        # lands here. Say exactly what to add — "not permitted by contract" with
        # no remedy is the kind of message that reads as a bug in the app rather
        # than a decision the user has not made yet. We do NOT add it for them:
        # granting a shell is the user's call, and `modify_contract` is itself a
        # confirm-tier action.
        log.info("terminal refused by contract: %s", result.reason)
        await _fail(
            websocket,
            "Opening a terminal is not permitted by your CONTRACT.md. To allow "
            "it, add `run_terminal` to the `confirm:` list in "
            "system/identity/CONTRACT.md.",
            "contract_denied",
        )
        return

    activity = getattr(app.state, "activity_logger", None)
    session: TerminalSession | None = None
    pump: asyncio.Task[None] | None = None

    try:
        # --- Wait for the client to ask, and to say how big -----------------
        # The shell is not spawned on connect: the first frame carries the
        # terminal's real size. Spawning at a guessed 24x80 and resizing a beat
        # later makes the shell's first prompt wrap at the wrong column.
        try:
            first = json.loads(await websocket.receive_text())
        except (WebSocketDisconnect, RuntimeError):
            return
        except Exception:
            await _fail(websocket, "Expected a JSON start frame.", "bad_frame")
            return
        if first.get("type") != "start":
            await _fail(websocket, "First frame must be {'type':'start'}.", "bad_frame")
            return

        rows = int(first.get("rows") or 24)
        cols = int(first.get("cols") or 80)

        try:
            session = TerminalSession(rows=rows, cols=cols)
        except TerminalSessionLimit as exc:
            await _fail(websocket, str(exc), "too_many")
            return
        except TerminalUnavailable as exc:
            await _fail(websocket, str(exc), "unavailable")
            return
        except Exception as exc:  # pragma: no cover - platform surprises
            log.exception("terminal spawn failed")
            await _fail(websocket, f"Could not start a shell: {exc!s}", "spawn_failed")
            return

        # --- Gate 4: activity (Phase 0.5) ----------------------------------
        # Rule 13: anything the user can do without the agent must land in the
        # agent's world model. A shell opening is high importance by definition —
        # it is the largest-consequence thing this app can do, and an agent that
        # cannot see it happened is reasoning about a machine it does not know.
        _emit(activity, "terminal_session_started", "Interactive terminal opened",
              {"shell": session.shell, "rows": rows, "cols": cols})

        await websocket.send_json({"type": "ready", "shell": session.shell})

        # --- Pump: shell -> client -----------------------------------------
        async def pump_output() -> None:
            assert session is not None
            while True:
                chunk = await session.read()
                if not chunk:
                    break
                await websocket.send_json(
                    {"type": "output", "data": chunk.decode("utf-8", "replace")}
                )
            with contextlib.suppress(Exception):
                await websocket.send_json({"type": "exit"})

        pump = asyncio.create_task(pump_output())

        # --- Pump: client -> shell -----------------------------------------
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except Exception:
                continue  # a malformed frame is not worth killing a shell over
            kind = msg.get("type")
            if kind == "input":
                await session.write(str(msg.get("data") or ""))
            elif kind == "resize":
                await session.resize(int(msg.get("rows") or 24), int(msg.get("cols") or 80))
            if pump.done():
                break  # the shell exited; nothing left to write to

    except (WebSocketDisconnect, RuntimeError):
        pass  # the user closed the tab / navigated away — the normal ending
    except Exception:  # pragma: no cover
        log.exception("terminal session failed")
    finally:
        # NEVER ORPHAN A SHELL. A PTY child outlives its socket: it is
        # re-parented and keeps running, invisible, holding its cwd open until
        # reboot. Every exit path above — refusal, disconnect, crash — lands
        # here, which is the only reason that cannot happen.
        if pump is not None:
            pump.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await pump
        if session is not None:
            session.close()
            _emit(activity, "terminal_session_ended", "Interactive terminal closed",
                  {"shell": session.shell})
        with contextlib.suppress(Exception):
            await websocket.close()
