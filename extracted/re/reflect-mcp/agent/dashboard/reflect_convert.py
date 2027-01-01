# @scry.entry
# id: code.reflect-convert~65e1fc5c
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:reflect-chat", "reflect-chat", "topic:voice-asks", "voice-asks",
#        "topic:dashboard", "dashboard", "scope:dashboard"]
# summary: >
#   Convert to ask: stops the reflect chat turn that is running, then starts an
#   ask that forks the chat session and continues the turn. convert(chat, turn
#   id) does it for POST /voice/reflect/convert; handoff() writes the ask's
#   first message, which lists the steps already taken, the directives sent,
#   the calls cut off by the stop and the lines that stay with the chat.
#   Also: convert to ask, Moved to ask, interrupt chat turn, fork chat
#   session, question 1220, moved_ask.
# rationale: >
#   reflect chat runs one turn at a time, so a long turn blocks every line
#   typed after it.
# applies: >
#   changing the Convert to ask button or route, changing what the moved ask is
#   told, debugging an ask that repeated a step of the stopped turn
# seeded_questions:
#   - "How does Convert to ask work?"
#   - "What is the ask told when a chat turn is moved to it?"
#   - "reflect chat interrupt turn fork ask"
# @scry.entry.end
"""Move a running reflect chat turn into an ask."""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Optional

_log = logging.getLogger(__name__)

MAX_REPLY_CHARS = 4000
MAX_STEP_CHARS = 300

NOT_RUNNING = "That answer has already finished."
NO_ASK = "The answer was stopped, but the ask could not be started"


def _cut(text: str, limit: int = MAX_STEP_CHARS) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[:limit] + "..."


def handoff(line: str, steps: list, directives: list, cut_off: list,
            reply: str, later: list) -> str:
    """The first message of the ask that continues a stopped chat turn."""
    out = [
        "[MOVED FROM REFLECT CHAT]",
        "The originator pressed \"Convert to ask\" while reflect chat was answering the "
        "line below, and that turn was stopped. You are a fork of the chat session, so "
        "you have what it read and did. Continue from where it stopped and answer the "
        "line. Do not repeat anything it already did: not a directive sent, an answer "
        "recorded, a commit or any other change.",
        "",
        "The line:",
        line,
        "",
        "Steps the stopped turn already started (do not repeat them):",
    ]
    out += [f"{i}. {_cut(s.get('name'))}: {_cut(s.get('summary'))}"
            for i, s in enumerate(steps, 1)] or ["(none)"]
    if directives:
        out += ["", "Directives it sent (do not send them again; if one was cut off, check "
                    "the track's inbox first):"]
        out += [f"- to {d.get('track')}: {_cut(d.get('subject'))}" for d in directives]
    if cut_off:
        out += ["", "Cut off by the stop. Each may have run partly; check what it did "
                    "before running it again, or say it was not finished:"]
        out += [f"- {_cut(c)}" for c in cut_off]
    reply = (reply or "").strip()
    if reply:
        out += ["", "What it had already written to the originator:", reply[-MAX_REPLY_CHARS:]]
    if later:
        out += ["", "Lines typed while it ran stay with reflect chat. Do not act on them:"]
        out += [f"- {_cut(t)}" for t in later]
    return "\n".join(out)


async def convert(chat: Any, turn_id: str) -> dict:
    """Stop the running turn ``turn_id`` of ``chat`` and continue it in an ask.
    Returns {"turn", "ask_id"}, or {"error"} when there was nothing to move."""
    turn = chat._current
    if (turn is None or turn["id"] != turn_id or turn["status"] != "running"
            or turn.get("_converting") is not None or turn.get("moved_ask")):
        return {"error": NOT_RUNNING}
    if chat.ask_source is None:
        return {"error": "This chat cannot start an ask."}
    sid = chat.session_id()
    # _run_turn waits on this before it ends, so the next line cannot start
    # until the stopped turn is recorded as moved.
    done = turn["_converting"] = asyncio.Event()
    try:
        stopped = await chat.mgr.interrupt_turn(sid)
        if stopped is None:
            return {"error": NOT_RUNNING}
        later = [t["text"] for t in (*chat._joined.values(), *chat._queue)]
        message = handoff(turn["text"], turn["steps"], turn.get("_directives") or [],
                          stopped.get("cut_off") or [], turn["reply"], later)
        try:
            ask_id = chat.ask_source(sid, turn["text"], message)
        except Exception as exc:  # noqa: BLE001 - the turn is stopped: say so on its row
            _log.error("[reflect-chat] turn %s stopped, no ask: %s", turn_id, exc)
            turn["error"] = f"{NO_ASK}: {exc}"
            return {"error": turn["error"]}
        turn["moved_ask"] = ask_id
        chat.mgr.note_moved(sid, ask_id)
        return {"turn": chat._view(turn), "ask_id": ask_id}
    finally:
        done.set()
        turn["_converting"] = None
