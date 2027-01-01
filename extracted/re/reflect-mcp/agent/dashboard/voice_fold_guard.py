# <!-- @scry.entry
# id: code.voice-fold-guard~a615c7a3
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:overseer", "overseer", "topic:addendum",
#        "addendum", "scope:dashboard", "dashboard", "fold-or-new",
#        "originator-declined"]
# summary: >
#   Keeps the /voice Overseer to the originator's answer to its
#   add-or-new question. When add_to_reflect_ask holds an add and
#   returns the question, the guard records the hold for the call. The
#   page's turn log hook records the originator's latest spoken line. When
#   ask_reflect or add_to_reflect_ask is then called, the guard reads that
#   line: a decline ("no", "don't", "never mind") refuses the call and
#   says nothing was sent. A bare "yes", "okay" or "yeah do that" means
#   add it as an addendum (originator, 2026-12-26): the add to the held
#   ask goes through, and ask_reflect is refused with the reason to call
#   add_to_reflect_ask instead. "add" or "new", or any longer line that is
#   something else, lets the call through and ends the hold. A line that
#   is not there yet lets the call through (fail open). Born from
#   originator bug 2026-12-22 (ask 156d7414 sent after "No."). Also: fold
#   guard, add or new question, No sends nothing, declined add, bare yes
#   means addendum, yes adds it, add_instead, said_yes, voice_fold_guard,
#   hold, originator_asked_to_add, ask_first.
# rationale: >
#   A prompt rule alone did not stop the Overseer sending after "No"
#   (lesson.overseer-acts-instead-of-asking-put-the-question-in-the-tool).
#   The tool layer can see the originator's last line from the turn log,
#   so it can refuse the send the model should not make.
# applies: >
#   changing the add-or-new question, changing what happens after the
#   originator answers it, debugging an ask sent after a No, adding a
#   confirm step to an Overseer tool
# seeded_questions:
#   - "Why did the Overseer send an ask after I said no?"
#   - "How does the fold or new guard read the originator's answer?"
#   - "Does a yes to the add-or-new question add the addendum?"
#   - "voice fold guard decline bare yes answer"
# @scry.entry.end -->
"""The guard on the Overseer's add-or-new question (FR33).

The guard keeps two small maps in memory, both per call (the provider's
conversation id): the originator's latest spoken line, and the add held
for a question. Both are lost on a restart, which fails open: a send is
let through when the guard has nothing to go on.
"""
from __future__ import annotations

import re
import threading
import time
from typing import Optional

HOLD_SECONDS = 300
NOTHING_SENT = (
    "The originator declined, so nothing was sent: no ask and no "
    "addendum. Say one short line, such as \"Okay, I left it.\", and "
    "call no tool. Do not send it later unless they ask again.")
ADD_INSTEAD = (
    "The originator said yes to the question, and yes means add it as an "
    "addendum, so nothing was sent as a new ask. Call add_to_reflect_ask "
    "on ask {ask_id} now, with the same text and originator_asked_to_add "
    "true. Do not ask the question again.")
ROUTER_AFTER = (
    "Nothing was sent yet. Say the question. Then wait. If the originator "
    "says addendum (or add) or just yes, sure or okay, call "
    "add_to_reflect_ask on ask {ask_id} with the same text and "
    "originator_asked_to_add true. If they say new ask (or new), call "
    "ask_reflect with the same text and new_ask true. If they say no, "
    "don't, never mind or anything else that declines, send nothing and "
    "say one short line that you left it.")
AFTER_QUESTION = (
    "Say the question. Then wait. If the originator says addendum (or add) "
    "or just yes, sure or okay, call add_to_reflect_ask again with "
    "originator_asked_to_add true. If they say new ask (or new), call "
    "ask_reflect. If they say no, don't, never mind or anything else that "
    "declines, send nothing and say one short line that you left it.")

_DECLINE_PHRASE = re.compile(
    r"\b(neither|never ?mind|forget (it|that)|leave (it|that)|cancel|"
    r"skip (it|that)|drop (it|that)|(do ?n[o']?t|do not|dont|not|never) "
    r"(add|send|do|ask|hand|want|need|do that)|no need|not now|"
    r"not (that|this|it)|i said no)\b")
_DECLINE_FIRST = {"no", "nope", "nah", "nay", "negative", "stop", "dont",
                  "don't", "don’t"}
_PICK_NEW = re.compile(r"\b(new|separate|brand new|fresh|own ask)\b")
_PICK_ADD = re.compile(
    r"\b(add|amend|append|fold|same ask|that ask|existing|original|"
    r"the first one|add it|addend\w*|adend\w*|a dend\w*|"
    r"add (an|and|in|a) ?(um|dum|dumb)|add endum)\b")
# A line that is a yes and nothing else: one or more of these, with at
# most a filler word before them or "thanks" after.
# "affirmative" and "affirm" are yes (radio procedure, q1010). "roger" and
# "received" only say the line was heard: they may come before a yes and
# are never one themselves.
_YES = (r"(yes|yeah|yea|yep|yup|affirmative|affirm|sure thing|sure|okay|ok|alright|all right|"
        r"right|correct|please do|please|go ahead|go for it|do it|do that|"
        r"do so|uh huh|mm hmm|mhm|fine|sounds good|of course|that's right|"
        r"that's fine|that works|definitely|absolutely|i think so|"
        r"i guess so)")
_BARE_YES = re.compile(
    rf"((um|uh|oh|well|hmm|so|roger that|roger|received) )*{_YES}( {_YES})*( (thanks|thank you))?")

_lock = threading.Lock()
_held: dict[str, dict] = {}


def _words(text: str) -> str:
    return " ".join(re.sub(r"[^\w' ]+", " ", str(text or "").lower()
                           .replace("’", "'")).split())


def is_bare_yes(answer: str) -> bool:
    """True when the line says yes and nothing else."""
    return bool(_BARE_YES.fullmatch(_words(answer)))


def classify(answer: str) -> str:
    """What the originator's line said to the add-or-new question:
    "decline", "add" (a bare yes is one), "new" or "other"."""
    text = _words(answer)
    if not text:
        return "other"
    if _DECLINE_PHRASE.search(text):
        return "decline"
    if _PICK_NEW.search(text):
        return "new"
    if _PICK_ADD.search(text):
        return "add"
    if text.split(" ")[0] in _DECLINE_FIRST:
        return "decline"
    if is_bare_yes(text):
        return "add"
    return "other"


def note_events(events: list) -> None:
    """Turn log hook. For a call with a held add: the first Overseer line
    after the hold is the question being spoken; each line the originator
    speaks after that (not one the page injected) is their answer, and
    the latest one counts. Events are read in the order they were logged,
    so no clock is compared."""
    with _lock:
        for e in events or []:
            if not isinstance(e, dict) or not isinstance(e.get("text"), str):
                continue
            h = _held.get(str(e.get("conv") or ""))
            if h is None:
                continue
            if e.get("kind") == "agent_response":
                h["asked"] = True
            elif (e.get("kind") == "user_transcript" and h["asked"]
                  and not e.get("injected")):
                h["answer"] = e["text"]
                kind = classify(e["text"])
                if kind != "other":
                    h["picked"] = kind   # the choice outlives later lines


def hold(conv: str, ask_id: str, question: str,
         now: Optional[float] = None, *, text: str = "",
         router: bool = False) -> None:
    """Record that an add was held and the question given for call conv.
    ``router`` marks a merge the ask router wanted on a request sent as
    new (question 1374); ``text`` is then that request, so it can still
    be sent if the originator never answers."""
    if not conv:
        return
    with _lock:
        _held[conv] = {"at": now if now is not None else time.time(),
                       "ask_id": ask_id, "question": question,
                       "asked": False, "answer": None, "picked": None,
                       "text": text, "router": router}


def router_held(conv: str, now: Optional[float] = None) -> Optional[dict]:
    """A copy of the call's held router merge, or None."""
    with _lock:
        h = _live(conv, now)
        return dict(h) if h and h["router"] else None


def take_unanswered(conv: str, now: Optional[float] = None) -> str:
    """The request of a router merge the originator never chose anything
    for, taken off the hold, or "". For a call that has ended."""
    with _lock:
        h = _live(conv, now)
        if not (h and h["router"] and h["picked"] is None):
            return ""
        _held.pop(conv, None)
        return h["text"]


def chose_add(conv: str, *ask_ids: str, now: Optional[float] = None) -> bool:
    """True when the originator was asked about a router merge into one of
    ask_ids and chose the addendum, so no new-topic check overrules it.
    With no answer on record yet but the question spoken, the transcript
    is late and the Overseer's add stands for the choice."""
    h = router_held(conv, now)
    if h is None or h["ask_id"] not in ask_ids:
        return False
    if h["answer"] is None:
        return h["asked"]
    return h["picked"] == "add"


def release(conv: str) -> None:
    with _lock:
        _held.pop(conv, None)


def _live(conv: str, now: Optional[float]) -> Optional[dict]:
    """The hold for call conv, unless it is too old. Call under _lock."""
    h = _held.get(conv)
    if h is None:
        return None
    if (now if now is not None else time.time()) - h["at"] > HOLD_SECONDS:
        _held.pop(conv, None)
        return None
    return h


def holding(conv: str, now: Optional[float] = None) -> bool:
    """True while an add-or-new question of the call waits to be used."""
    with _lock:
        return _live(conv, now) is not None


def said_yes(conv: str, *ask_ids: str, now: Optional[float] = None) -> bool:
    """True when the originator answered the held question with a bare
    yes and the held ask is one of ask_ids. Their words then stand for
    the Overseer's originator_asked_to_add."""
    with _lock:
        h = _live(conv, now)
        return bool(h and h["ask_id"] in ask_ids
                    and is_bare_yes(h["answer"] or ""))


def check(conv: str, action: str, now: Optional[float] = None
          ) -> Optional[dict]:
    """The refusal for an ask_reflect ("new") or add ("add") call made
    after a held add-or-new question, or None to go ahead. A decline
    refuses both, and a bare yes refuses a new ask; each keeps the hold,
    so a second try is refused too, until the originator speaks again."""
    with _lock:
        h = _live(conv, now)
        if h is None or h["answer"] is None:
            # no hold, or no answer on record yet: nothing to refuse on
            return None
        if classify(h["answer"]) == "decline":
            return {"sent": False, "declined": True, "reason": NOTHING_SENT}
        if action == "new" and is_bare_yes(h["answer"]):
            return {"sent": False, "add_instead": True,
                    "ask_id": h["ask_id"],
                    "reason": ADD_INSTEAD.format(ask_id=h["ask_id"])}
        _held.pop(conv, None)
        return None


def reset() -> None:
    """For tests."""
    with _lock:
        _held.clear()
