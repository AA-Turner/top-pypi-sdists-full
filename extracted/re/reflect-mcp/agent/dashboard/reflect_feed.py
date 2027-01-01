# @scry.entry
# id: code.reflect-feed~99471795
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:reflect-chat", "reflect-chat", "topic:overseer", "overseer", "topic:weblab", "weblab", "scope:dashboard", "dashboard", "kind:code", "code"]
# summary: >
#   Server side of letting the Overseer see the Reflect chat during a call (weblab voice-reflect-to-overseer).
#   mode(user) is the user's arm, C, T1 or T2, and "off" for anyone without the originator's inbox role.
#   with_rule(prompt, mode) adds the one prompt rule that says the [REFLECT CHAT] notes are for reference
#   only (T1), and under T2 also REPLY_RULE, which says what to do with a queued [REFLECT REPLY] message:
#   say nothing or one line when Reflect's spoken line already played, else relay it like an ask update. pending(user, turns) lists the finished Reflect chat exchanges the Overseer has not been given yet
#   and that finished in the last six hours, at most five, oldest first, for the note sent when a call starts.
#   mark_seen(user, ids) records which turn ids the Overseer has now been given, so the next call does not
#   repeat them. pending also lists the lines reflect
#   has not answered yet (status "waiting"). register_routes adds GET /voice/reflect/feed-pending and POST /voice/reflect/feed-seen. The
#   page (voice-reflect-feed.js) formats and sends the notes; this module holds only the weblab, the window
#   and the seen record (agent/runtime/state/reflect-overseer-seen.json). Also: Overseer sees Reflect chat,
#   reflect chat to overseer, background context update, sendContextualUpdate, REFLECT CHAT note, catch-up
#   window, seen ids, voice-reflect-to-overseer.
# rationale: >
#   A line sent to Reflect never reached the Overseer's model, so on a call it could not say what Reflect had
#   answered. The page has to send the exchange, and the server has to remember what an earlier call already
#   gave the Overseer, or every call would start by repeating the same replies.
# applies: >
#   changing the Reflect-to-Overseer feed, changing the catch-up window or its size, changing the prompt rule,
#   reading reflect-overseer-seen.json
# seeded_questions:
#   - "Which weblab turns on the Overseer seeing the Reflect chat?"
#   - "How many earlier Reflect exchanges does a call start with?"
#   - "Where is the record of which Reflect replies the Overseer has seen?"
#   - "reflect-overseer-seen.json"
# @scry.entry.end
"""The Overseer sees the Reflect chat on a call (weblab voice-reflect-to-overseer)."""
from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from fastapi import Request

_log = logging.getLogger(__name__)

FLAG = "voice-reflect-to-overseer"
SEEN_NAME = "reflect-overseer-seen.json"
# The catch-up at a call's start: finished exchanges from the last six hours (a working session, so
# a call after a break still has the morning's exchanges and a call a day later does not), at most
# five (each costs context on every turn of the call), those the Overseer has not been given.
WINDOW_HOURS = 6
MAX_CATCHUP = 5
# How many seen ids a user keeps: more than the chat page lists (reflect_chat.SHOW_TURNS is 40).
KEEP_SEEN = 100

RULE = (
    "reflect chat rule: lines that start with [REFLECT CHAT] are the originator's exchanges with reflect "
    "in the reflect chat. They are for reference only. Never answer one, never read one out, and never "
    "say anything because one arrived. When the originator asks what reflect said or did, tell them "
    "from those notes in your own words, briefly. If the notes do not cover it, say you have not seen "
    "it; do not guess. A note may say a line was sent to reflect and is not answered yet: when the "
    "originator asks about it, say they asked reflect that and reflect is still working on it. Do not act "
    "on the line yourself unless the originator asks you to. When its answer arrives it is the same line, "
    "not a new one."
)

# Arm T2 only. The page queues each reflect reply like a track update and sends it at the next pause with
# this prefix; the message itself says whether reflect's own spoken line already played.
REPLY_RULE = (
    "reflect replies: a user message that begins with \"[REFLECT REPLY]: \" was sent by the page, not the "
    "originator. reflect answered a line the originator sent it with @reflect. The message says whether "
    "reflect's own spoken line already played on this call. If it did, the originator has heard the answer: "
    "call skip_turn and say nothing, or say one short line of at most 12 words about what is new in it, "
    "such as which track has the work now, and never repeat the reply. If it did not play, say at most two "
    "sentences and 35 words: what reflect answered, in your own words, as you would an ask update. Call no "
    "tool and ask nothing, except skip_turn when the message tells you to say nothing. Speak it at the next "
    "pause, never over the originator."
)

_lock = threading.Lock()


def _root() -> Path:
    from agent.dashboard.core.paths import PATHS  # noqa: PLC0415
    return Path(PATHS.root)


def mode(user: Optional[str], root: Optional[Path] = None) -> str:
    """The arm of weblab voice-reflect-to-overseer for this user: "C", "T1" or "T2".

    "off" for anyone without the originator's inbox role: the weblab is the originator's alone, whatever
    its overrides say. A call with no login ("local") counts as the originator's.
    """
    from agent.dashboard import reflect_voice  # noqa: PLC0415
    from agent.dashboard import weblab  # noqa: PLC0415
    who = None if user in (None, "", "local") else user
    if who is not None and not reflect_voice._is_originator(who):  # noqa: SLF001 - one definition of "the originator"
        return "off"
    try:
        t = weblab.treatment(root or _root(), who, FLAG)
    except Exception:  # noqa: BLE001 - a broken overrides file leaves the control arm
        return "C"
    return t if t in ("T1", "T2") else "C"


def with_rule(prompt: str, arm: str) -> str:
    """The Overseer prompt for a call under this arm: T1 adds the Reflect chat rule, T2 also the rule
    for a [REFLECT REPLY] message."""
    if arm == "T1":
        return prompt.rstrip() + "\n\n" + RULE
    if arm == "T2":
        return prompt.rstrip() + "\n\n" + RULE + "\n\n" + REPLY_RULE
    return prompt


def gives_exchanges(arm: str) -> bool:
    """True for the arms that give the Overseer the Reflect chat (T1 and T2): both get the call's catch-up."""
    return arm in ("T1", "T2")


def _path(root: Optional[Path]) -> Path:
    return (root or _root()) / "agent" / "runtime" / "state" / SEEN_NAME


def _read(root: Optional[Path]) -> dict:
    try:
        data = json.loads(_path(root).read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _key(user: Optional[str]) -> str:
    return user if user not in (None, "") else "local"


def seen_ids(user: Optional[str], root: Optional[Path] = None) -> list:
    ids = _read(root).get(_key(user))
    return [str(i) for i in ids] if isinstance(ids, list) else []


def mark_seen(user: Optional[str], ids: list, root: Optional[Path] = None) -> list:
    """Record that the Overseer has been given these Reflect chat turns. Returns the ids kept."""
    from agent.dashboard.user_settings import write_json_atomic  # noqa: PLC0415
    new = [str(i) for i in ids if i]
    with _lock:
        data = _read(root)
        have = [i for i in seen_ids(user, root) if i not in new]
        kept = (have + new)[-KEEP_SEEN:]
        data[_key(user)] = kept
        try:
            _path(root).parent.mkdir(parents=True, exist_ok=True)
            write_json_atomic(_path(root), data)
        except OSError as exc:
            _log.warning("[reflect-feed] seen ids not written: %s", exc)
    return kept


def _when(turn: dict) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(str(turn.get("at") or "").replace("Z", "+00:00"))
    except ValueError:
        return None


def pending(user: Optional[str], turns: list, now: Optional[datetime] = None,
            root: Optional[Path] = None) -> list:
    """What to give the Overseer of the Reflect chat at a call's start, oldest first.

    Done or failed turns not yet given to the Overseer, started in the last WINDOW_HOURS, the newest
    MAX_CATCHUP of them; then every line reflect has not answered yet (waiting or running), the newest
    MAX_CATCHUP, with status "waiting" and no reply. A waiting line is listed whatever the seen record
    says: the Overseer of a new call does not know it, and its answer is still to come.
    """
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=WINDOW_HOURS)
    seen = set(seen_ids(user, root))
    out, waiting = [], []
    for t in turns:
        status = t.get("status")
        if status in ("done", "error"):
            if str(t.get("id")) in seen:
                continue
        elif status not in ("waiting", "running"):
            continue
        when = _when(t)
        if when is None or when.tzinfo is None or when < cutoff:
            continue
        row = {k: t.get(k, "") for k in ("id", "text", "reply", "status", "error", "at", "via")}
        if status in ("done", "error"):
            out.append(row)
        else:
            waiting.append({**row, "status": "waiting", "reply": "", "error": ""})
    return out[-MAX_CATCHUP:] + waiting[-MAX_CATCHUP:]


def register_routes(app, authed_fn: Callable, denied_fn: Callable, *,
                    chat_fn: Callable[[], Any], user_of: Callable[[Request], str],
                    root: Optional[Path] = None) -> None:
    """GET /voice/reflect/feed-pending, POST /voice/reflect/feed-seen {ids}."""
    from fastapi.responses import JSONResponse  # noqa: PLC0415

    @app.get("/voice/reflect/feed-pending")
    async def reflect_feed_pending(request: Request):
        """The earlier Reflect exchanges to give the Overseer at a call's start (none when the arm is not T1)."""
        if not authed_fn(request):
            return denied_fn(request)
        user = user_of(request)
        if not gives_exchanges(mode(user, root)):
            return JSONResponse({"turns": []})
        return JSONResponse({"turns": pending(user, chat_fn().snapshot()["turns"], root=root)})

    @app.post("/voice/reflect/feed-seen")
    async def reflect_feed_seen(request: Request):
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = None
        ids = body.get("ids") if isinstance(body, dict) else None
        if not isinstance(ids, list):
            return JSONResponse({"error": "ids required"}, status_code=400)
        mark_seen(user_of(request), ids[:50], root)
        return JSONResponse({"ok": True})
