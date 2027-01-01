# @scry.entry
# id: code.voice-interim-words-store~a890c684
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:multi-pane", "multi-pane",
#        "topic:live-words", "live-words", "interim-words", "scope:dashboard",
#        "dashboard", "weblab", "voice-multi-pane"]
# summary: >
#   The originator's words while he is still speaking, held in memory for
#   the mirror panes of weblab voice-multi-pane (design
#   design.overseer-multi-pane-call-sync~383d0d27, question 472 answered
#   l). The calling pane posts its live (interim) words to POST
#   /voice/live/words several times a second; GET /voice/live returns
#   them to every other pane as ``live`` with a counter ``live_seq`` that
#   changes whenever the words change or clear. The Overseer's reply
#   while it is spoken travels the same way in a second slot: the calling
#   pane posts it with role "overseer" and GET /voice/live returns it as
#   ``live_agent``; a final "overseer" row clears it. The words are cleared when
#   a final "you" row reaches the display record (the final line replaces
#   them), when the pane posts empty text, or when no post arrives for
#   TTL_S seconds (the calling pane died). Posts closer together than
#   MIN_GAP_S are refused as throttled and the pane resends the latest on
#   its trailing edge. One entry per control session, text capped at
#   MAX_CHARS, nothing written to disk. Also: live words mirror, interim
#   transcript other tab, words as you speak other pane, live_seq,
#   POST /voice/live/words, throttle, interim words store.
# rationale: >
#   A mirror pane could only show a line after it was final. The
#   originator chose to see his words as he speaks (question 472), which
#   needs a small, throttled, in-memory channel from the calling pane that
#   is separate from the display record, because interim words change
#   several times a second and must never be stored as rows.
# applies: >
#   changing what a mirror pane shows while the originator speaks, tuning
#   the live words rate or expiry, debugging live words stuck in a second
#   tab
# seeded_questions:
#   - "How do other tabs see my words while I speak?"
#   - "How are live words throttled and expired?"
#   - "voice live_seq cursor"
# @scry.entry.end
"""In-memory live (interim) words for the mirror panes: the originator's
(role "you") and the Overseer's reply while it is spoken (role "overseer")."""
from __future__ import annotations

import threading
import time
from typing import Optional

MAX_CHARS = 600
# A reply is longer than a spoken line, so it holds more.
MAX_CHARS_BY_ROLE = {"you": MAX_CHARS, "overseer": 4000}
ROLES = ("you", "overseer")
# Posts closer together than this are refused (about 6 a second at most).
MIN_GAP_S = 0.15
# Words with no refresh for this long are dropped: the calling pane is gone.
TTL_S = 8.0

_lock = threading.Lock()
# ctrl -> {seq, slots: {role: {text, page, at}}}. ``seq`` is one counter
# for both roles: it changes whenever either slot's words change.
_state: dict[str, dict] = {}
# Callables told when something a mirror pane shows may have changed (the
# live words, a row written, a call-state change). The push sockets of
# voice_live_ws wake on them; each callable must be quick and thread-safe.
_listeners: list = []


def subscribe(fn) -> "callable":
    """Call ``fn()`` on every change; returns the function that stops it."""
    with _lock:
        _listeners.append(fn)

    def _off() -> None:
        with _lock:
            if fn in _listeners:
                _listeners.remove(fn)
    return _off


def notify() -> None:
    """Tell every listener something changed. Never raises."""
    with _lock:
        fns = list(_listeners)
    for fn in fns:
        try:
            fn()
        except Exception:  # noqa: BLE001 - a dead socket must not stop a post
            pass


def _entry(ctrl: str) -> dict:
    # seq starts from the clock so a restart never repeats a seq a pane
    # still holds.
    e = _state.get(ctrl)
    if e is None:
        e = _state[ctrl] = {
            "seq": int(time.time()),
            "slots": {r: {"text": "", "page": "", "at": 0.0} for r in ROLES}}
    return e


def _expire(e: dict, now: float) -> None:
    for slot in e["slots"].values():
        if slot["text"] and now - slot["at"] > TTL_S:
            slot["text"], slot["page"], slot["cut"] = "", "", False
            e["seq"] += 1


def post(ctrl: str, page: str, text: str,
         now: Optional[float] = None, role: str = "you",
         cut: bool = False) -> dict:
    """The calling pane's words so far (the originator's, or with
    ``role="overseer"`` the reply being spoken). Returns {ok, seq,
    throttled}. Empty text clears them. The same words again only
    refresh the expiry, so ``seq`` moves only when the words change.
    ``cut`` (the Overseer's reply only) says the reply was cut off after
    these words: they are all that was said of it."""
    now = time.time() if now is None else now
    role = role if role in ROLES else "you"
    cut = bool(cut) and role == "overseer"
    text = " ".join(str(text or "").split())[:MAX_CHARS_BY_ROLE[role]]
    with _lock:
        e = _entry(ctrl)
        _expire(e, now)
        slot = e["slots"][role]
        if text and now - slot["at"] < MIN_GAP_S and slot["text"]:
            return {"ok": True, "seq": e["seq"], "throttled": True}
        changed = (text != slot["text"] or (text and page != slot["page"])
                   or (text and cut != slot.get("cut", False)))
        if changed:
            slot["text"], slot["page"] = text, (page if text else "")
            slot["cut"] = bool(text) and cut
            e["seq"] += 1
        if text:
            slot["at"] = now
        out = {"ok": True, "seq": e["seq"], "throttled": False}
    if changed:
        notify()
    return out


def clear(ctrl: str, role: Optional[str] = None) -> None:
    """The line is final (or the call ended): the live words go. With no
    ``role`` both slots clear."""
    changed = False
    with _lock:
        e = _state.get(ctrl)
        if not e:
            return
        for r, slot in e["slots"].items():
            if (role is None or r == role) and slot["text"]:
                slot["text"], slot["page"], slot["cut"] = "", "", False
                e["seq"] += 1
                changed = True
    if changed:
        notify()


def get(ctrl: str, now: Optional[float] = None) -> dict:
    """{seq, live, live_agent}: each is {text, page} while words are
    showing, else None. ``seq`` changes whenever either answer does."""
    now = time.time() if now is None else now
    with _lock:
        e = _entry(ctrl)
        _expire(e, now)
        out = {"seq": e["seq"]}
        for key, role in (("live", "you"), ("live_agent", "overseer")):
            slot = e["slots"][role]
            out[key] = {"text": slot["text"], "page": slot["page"]} \
                if slot["text"] else None
            if out[key] and slot.get("cut"):
                out[key]["cut"] = True
        return out


def reset_all() -> None:
    """Tests."""
    with _lock:
        _state.clear()
