# @scry.entry
# id: code.voice-question-push~c8fe8b38
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:overseer", "overseer",
#        "topic:question-registry", "question-registry", "long-poll", "push",
#        "scope:dashboard", "dashboard"]
# summary: >
#   Tells a live /voice call the moment a numbered question is answered or
#   withdrawn, whichever channel wrote it. The calling page holds GET
#   /voice/questions/settled?after=<byte offset>; wait() watches the size of
#   the registry's log (agent/questions.jsonl) every WATCH_S and returns one
#   "[QUESTION SETTLED] ..." note per `answered` or `withdrawn` event
#   (superseded, moot and pruned are reasons of `withdrawn`). `delivered`
#   events give no note. The page sends each note as a contextual update.
#   State is the cursor the page holds: nothing is kept on the server, and
#   with no call no page asks. Also: context message, contextual update,
#   question answered during a call, re-read an answered question, question
#   1120, q1089 delivered three times, voice-question-push.js.
#   The note names the action item the question backs, for example
#   "Question 1261 (action item 250)".
# rationale: >
#   The Overseer had no way to learn that a question was answered in reflect
#   chat, on the Questions page or by email, and read it out again as open.
# applies: >
#   changing what the Overseer is told when a question closes, adding a
#   registry event type that closes a question, debugging a call that did
#   not hear of an answer
# seeded_questions:
#   - "How does the Overseer learn that a question was answered elsewhere?"
#   - "What is a QUESTION SETTLED note?"
#   - "question answered push live call context message"
# depends_on: ["code.questions-registry-lib~ac049a52"]
# @scry.entry.end
"""Notes for a live call about questions that closed since a log offset."""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Awaitable, Callable, Optional

from agent.dashboard import voice_item_ref
from agent.lib import questions as Q

_log = logging.getLogger(__name__)

WAIT_S = 20.0    # how long one request is held
WATCH_S = 0.5    # how often the log's size is looked at

PREFIX = "[QUESTION SETTLED]"
_LABEL_CHARS = 160
_TEXT_CHARS = 300

_VIA = {"voice": "by voice", "dashboard": "on the dashboard",
        "dash": "on the dashboard", "chat": "in reflect chat",
        "email": "by email", "cli": "with the reflect command"}


def _squash(s, limit: int) -> str:
    s = " ".join(str(s or "").split())
    return s if len(s) <= limit else s[:limit - 3].rstrip() + "..."


def _where(ev: dict) -> str:
    """The channel the event came from, in words."""
    via = _VIA.get(str(ev.get("via") or "").lower())
    if via:
        return via
    by = ev.get("by") or {}
    kind = by.get("kind")
    if kind == "ask":
        return "through a reflect ask"
    if kind == "session":
        return "in a reflect session"
    if kind == "track" and by.get("track"):
        return f"by the {by['track']} track"
    return "with the reflect command" if kind == "cli" else ""


def _labels(n: int, keys: list, root) -> list[str]:
    try:
        view = Q.show(n=n, root=root).get("question") or {}
    except Exception:  # noqa: BLE001 - the note goes without the labels
        _log.warning("voice_question_push: question %s not read", n,
                     exc_info=True)
        return []
    by_key = {o.get("key"): o.get("label") for o in view.get("options") or []}
    return [_squash(by_key[k], _LABEL_CHARS) for k in keys if by_key.get(k)]


def message(ev: dict, root=None) -> Optional[dict]:
    """{n, key, text} for an event that closes a question, else None.
    ``key`` is the same for the same answer recorded twice."""
    kind, n = ev.get("ev"), ev.get("n")
    if kind not in ("answered", "withdrawn") or not isinstance(n, int):
        return None
    where = _where(ev)
    where = f" {where}" if where else ""
    item = voice_item_ref.item_for_question(root, n)
    of_item = f" (action item {item})" if item else ""
    if kind == "answered":
        keys = [str(k) for k in ev.get("keys") or []]
        said = _squash(ev.get("text"), _TEXT_CHARS)
        labels = _labels(n, keys, root)
        what = " and ".join(keys)
        if labels:
            what += f" ({'; '.join(labels)})"
        if said:
            what = f'{what}, adding "{said}"' if what else f'"{said}"'
        did = "was answered again" if ev.get("change") else "was answered"
        body = f"Question {n}{of_item} {did}{' ' + what if what else ''}{where}."
        key = f"answered:{','.join(keys)}:{said}"
    else:
        new = ev.get("superseded_by")
        reason = ev.get("reason") or "withdrawn"
        if new:
            how = f"was replaced by question {new}"
        elif reason in ("moot", "pruned"):
            how = f"was closed as {reason}"
        else:
            how = f"was {reason}"
        body = f"Question {n}{of_item} {how}{where}."
        key = f"withdrawn:{reason}:{new or ''}"
    return {"n": n, "key": key,
            "text": f"{PREFIX} {body} It is no longer open; do not read it "
                    "out or ask for it."}


def _size(path: Path) -> int:
    try:
        return path.stat().st_size
    except FileNotFoundError:
        return 0


def read_since(after: int, root=None) -> tuple[int, list[dict]]:
    """(new offset, notes) for the whole lines of the log past ``after``."""
    path = Q.log_path(root)
    try:
        with open(path, "rb") as fh:
            fh.seek(after)
            data = fh.read()
    except FileNotFoundError:
        return 0, []
    end = data.rfind(b"\n") + 1     # a line still being written waits
    notes = []
    for line in data[:end].splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        note = message(ev, root) if isinstance(ev, dict) else None
        if note:
            notes.append(note)
    return after + end, notes


async def wait(after: Optional[int], root=None,
               gone: Optional[Callable[[], Awaitable[bool]]] = None) -> dict:
    """{cursor, messages}. With no ``after`` (a call that just started):
    the log's end, at once. Otherwise return as soon as a question closes
    past ``after``, or empty after WAIT_S."""
    path = Q.log_path(root)
    size = _size(path)
    if after is None or after < 0 or after > size:
        return {"cursor": size, "messages": []}
    loop = asyncio.get_running_loop()
    deadline = loop.time() + WAIT_S
    seen = after      # the size last read, so a half line is not re-read
    while True:
        size = _size(path)
        if size != seen:
            seen = size
            after, notes = await asyncio.to_thread(read_since, after, root)
            if notes:
                return {"cursor": after, "messages": notes}
        if loop.time() >= deadline or (gone and await gone()):
            return {"cursor": after, "messages": []}
        await asyncio.sleep(WATCH_S)
