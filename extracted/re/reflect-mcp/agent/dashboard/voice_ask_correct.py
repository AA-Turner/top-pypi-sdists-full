# @scry.entry
# id: code.voice-ask-correct~f8ca9407
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:routing", "routing", "voice-ask-router", "scope:dashboard", "dashboard", "ask_reflect", "override"]
# summary: >
#   The originator's spoken correction of where an ask went, read by code
#   with no model call. "That's a separate ask" takes the last merge back
#   off the earlier ask and starts those words as their own ask (split).
#   "Combine those asks" folds the newest ask into the one before it.
#   "Override" (or "overwrite") flips the last routing decision: a merge
#   is split, a new ask is combined. It is checked when the turn log
#   gets the spoken line and again when the Overseer calls ask_reflect or
#   add_to_reflect_ask, because the transcript can land either side of
#   the tool call. Only for users on weblab voice-ask-router T1. A line
#   that answers the add-or-new question, or an "override" that sends a
#   refused line, is left to those guards. Also: separate ask, split ask,
#   combine asks, merge asks, override keyword, wrong merge, undo merge,
#   moved_to, correction_note, forced new, routing correction.
# rationale: >
#   On 2026-12-29 the router folded a request into an unrelated ask. The
#   originator said "that's a separate ask" twice and "overwrite" once,
#   and nothing happened (question 1267). He then asked to be able to
#   combine and split asks to fix bad routing (question 1361).
# applies: >
#   changing what a spoken "separate ask", "combine" or "override" does,
#   debugging an ask that was split or combined, adding another way to
#   correct ask routing
# seeded_questions:
#   - "What happens when the originator says override about an ask?"
#   - "How is a wrongly merged ask split into its own ask?"
#   - "How do I combine two voice asks?"
#   - "voice ask correct separate combine override"
# @scry.entry.end
"""Split, combine or flip the last ask routing when the originator says so."""
from __future__ import annotations

import logging
import re
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

from agent.dashboard import voice_ask_router as _router
from agent.dashboard.voice_send_guard import overlaps
from agent.lib.go_ahead import originator_words

logger = logging.getLogger("reflect.voice")

SPLIT, COMBINE, FLIP = "split", "combine", "flip"
BY = "originator_correction"     # routed_by of what a correction made
WINDOW_S = 180          # a correction applies to a routing this recent
AFTER_S = 60            # a tool call this soon after may repeat the request
PENDING_S = 30          # "separate ask" said before the request was sent
OVERLAP_MIN_WORDS = 4   # fewer words than this do not identify a request

SPLIT_SAID = "Done. That is its own ask now, and it is off the earlier one."
NEW_SAID = "Done. That is its own ask now."
COMBINED_SAID = "Done. I put it together with {ref}."
NOTHING_SAID = "There was nothing to change."

SPLIT_NOTE = (
    "(The originator said this is a separate ask. It was first filed as an "
    "addendum to ask {other} by mistake, and that addendum was stopped. Ask "
    "{other} may have read it already: before you send a directive or act "
    "on this, check that it was not done there.)\n\n")
COMBINE_NOTE = (
    "(The originator said this belongs with this ask. It was first filed as "
    "its own ask {other}, and that ask was stopped. It may have acted "
    "already: check before you repeat a directive or an action.)\n\n")

_FILLER = (r"(?:no|nope|oh|um|uh|hmm|hey|wait|sorry|actually|ok|okay|yeah|yes|"
           r"and|but|so|well|roger|negative|affirmative|please|reflect)")
_IS = r"(?:(?:that|this|it)(?: one)?(?:'s| is| was| should be)? )"
_ASKS = r"(?:asks?|requests?)"
_PAIR = (r"(?:those|them|these|the two|those two|these two|the last two|both|"
         r"the)")
_SPLIT = re.compile(
    rf"(?:(?:{_IS}|make (?:that|it|this) |i said |i meant )?"
    r"(?:(?:a|an|its own|a totally|a completely) )?"
    r"(?:(?:brand[- ]new|new|separate) )+ask"
    r"(?: from (?:that|the (?:other|last|previous|earlier)(?: one| ask)?))?"
    rf"|(?:{_IS})?not an addendum"
    rf"|(?:{_IS})?(?:its|it's) own ask"
    rf"|(?:can you )?(?:split|separate|unmerge|uncombine) (?:{_PAIR} )?"
    rf"{_ASKS}(?: up| apart| out)?"
    r"|(?:can you )?split (?:that|it) (?:off|out) into (?:a|its own) "
    r"(?:new |separate )?ask)")
_COMBINE = re.compile(
    rf"(?:can you )?(?:combine|merge|join) (?:{_PAIR} )?{_ASKS}(?: together)?"
    r"|(?:can you )?(?:combine|merge|join) (?:that|this|it)(?: ask)? "
    r"(?:with|into) the (?:last|previous|earlier|other) (?:ask|one)"
    rf"|(?:{_IS}|those are |they're |they are )(?:the )?same ask")
_FLIP = re.compile(
    r"(?:override|overwrite)(?: (?:that|it|the routing|that routing))?")


def order_of(line) -> str:
    """"split", "combine", "flip" or "": what the line orders. Every
    clause of the line must be an order or a filler word, so a request
    that only mentions one ("override the theme colour") is not one."""
    text = str(line or "").lower().replace("’", "'")
    text = text.split("context:", 1)[0]
    found = []
    for clause in re.split(r"[.,!?;:—]+| - ", text):
        clause = " ".join(clause.replace('"', " ").split())
        clause = re.sub(rf"^(?:{_FILLER}\b ?)+", "", clause)
        clause = re.sub(rf"(?: {_FILLER}| thanks| thank you)+$", "", clause)
        if not clause:
            continue
        for kind, pattern in ((SPLIT, _SPLIT), (COMBINE, _COMBINE),
                              (FLIP, _FLIP)):
            if pattern.fullmatch(clause):
                found.append(kind)
                break
        else:
            return ""
    for kind in (SPLIT, COMBINE, FLIP):   # "Override, it's its own ask"
        if kind in found:
            return kind
    return ""


def order_in(text) -> str:
    """order_of the originator's own words in a tool call's text."""
    words, _quoted = originator_words(str(text or "").split("Context:", 1)[0])
    return order_of(words)


@dataclass
class Done:
    """A correction that was made."""
    kind: str            # split | combine
    ask_id: str          # the ask that now carries the words
    other_id: str        # the ask they were taken off
    text: str            # the words that moved
    said: str            # what the Overseer says
    at: float = 0.0


@dataclass
class Ops:
    """What a correction needs from the job store (voice_page)."""
    jobs: Callable[[], list]
    create: Callable[[str, str, dict], str]        # session, text, extra
    add: Callable[[str, str, dict], dict]          # ask id, text, extra
    cancel: Callable[[str, str], None]             # job id, moved to
    control_session: Callable[[], str]
    ref: Callable[[Optional[dict]], str]           # an ask, spoken


_lock = threading.RLock()
_done: dict[str, Done] = {}          # voice session -> its last correction
_repeats: dict[str, tuple] = {}      # voice session -> (at, text, ask id)
_pending: dict[str, float] = {}      # voice session -> "separate" said at


def reset() -> None:
    """For tests."""
    with _lock:
        _done.clear()
        _repeats.clear()
        _pending.clear()


def note_repeat(voice_session_id: str, text: str, ask_id: str,
                now: Optional[float] = None) -> None:
    """A request was answered "already with reflect" and nothing was
    started: a correction may give it its own ask."""
    with _lock:
        _repeats[voice_session_id] = (
            time.time() if now is None else now, text, ask_id)


def note_sent(voice_session_id: str) -> None:
    """A request was routed to a job: an earlier repeat is history."""
    with _lock:
        _repeats.pop(voice_session_id, None)


def _age(job: dict, now: float) -> float:
    return _router._age_s(job.get("started_at"), now)


def _session_jobs(jobs: list, vsid: str) -> list:
    """The session's live asks and addenda, oldest first."""
    roots = {j.get("job_id") for j in jobs if not j.get("parent")
             and j.get("voice_session_id") == vsid}
    mine = [j for j in jobs
            if (j.get("voice_session_id") == vsid or j.get("parent") in roots)
            and not j.get("cancelled") and j.get("status") != "cancelled"
            and not j.get("answer_questions")]
    return sorted(mine, key=lambda j: j.get("started_at") or "")


def _split(ops: Ops, vsid: str, addendum: dict, jobs: list) -> Optional[Done]:
    other = addendum.get("parent") or ""
    root = next((j for j in jobs if j.get("job_id") == other), None)
    text = addendum.get("text") or ""
    new_id = ops.create(
        (root or {}).get("session_id") or ops.control_session(), text,
        {"via": addendum.get("via") or "server_tool",
         "voice_session_id": vsid, "forced_new": "split by the originator",
         "routed_by": BY, "split_from": other,
         "correction_note": SPLIT_NOTE.format(other=other)})
    ops.cancel(addendum["job_id"], new_id)
    return Done(SPLIT, new_id, other, text, SPLIT_SAID)


def _own_ask(ops: Ops, vsid: str, text: str, other: str) -> Done:
    """A request that was answered as a repeat gets its own ask."""
    new_id = ops.create(
        ops.control_session(), text,
        {"via": "server_tool", "voice_session_id": vsid, "routed_by": BY,
         "forced_new": "the originator said it is not a repeat"})
    return Done(SPLIT, new_id, other, text, NEW_SAID)


def _combine(ops: Ops, vsid: str, newer: dict, jobs: list,
             now: float) -> Optional[Done]:
    """Fold the ask ``newer`` into the ask before it."""
    older = [j for j in jobs
             if not j.get("parent") and j.get("job_id") != newer["job_id"]
             and (j.get("started_at") or "") <= (newer.get("started_at") or "")
             and 0 <= _age(j, now) <= _router.WINDOW_S]
    if not older:
        return None
    target = older[-1]
    words = [newer.get("text") or ""]
    words += [j.get("text") or "" for j in jobs
              if j.get("parent") == newer["job_id"]]
    text = "\n\n".join(w for w in words if w)
    added = ops.add(target["job_id"], text, {
        "via": newer.get("via") or "server_tool", "voice_session_id": vsid,
        "routed_by": BY,
        "correction_note": COMBINE_NOTE.format(other=newer["job_id"])})
    if not added.get("added"):
        logger.info("voice ask correct: %s could not take %s",
                    target["job_id"], newer["job_id"])
        return None
    ops.cancel(newer["job_id"], target["job_id"])
    return Done(COMBINE, target["job_id"], newer["job_id"], text,
                COMBINED_SAID.format(ref=ops.ref(target)))


def apply(kind: str, vsid: str, ops: Ops,
          now: Optional[float] = None) -> Optional[Done]:
    """Make the correction ``kind`` on the voice session's last routing,
    or None when there is nothing it changes. Never raises."""
    now = time.time() if now is None else now
    try:
        with _lock:
            jobs = _session_jobs(ops.jobs(), vsid)
            recent = [j for j in jobs if 0 <= _age(j, now) <= WINDOW_S]
            last = recent[-1] if recent else None
            repeat = _repeats.get(vsid)
            if repeat and now - repeat[0] > WINDOW_S:
                repeat = None
            done = None
            merged = bool(last and last.get("parent"))
            # "Override" never undoes a correction: said twice, it must
            # not move the request back.
            corrected = bool(last and last.get("routed_by") == BY)
            if kind == COMBINE:
                if last and not merged:
                    done = _combine(ops, vsid, last, jobs, now)
            elif merged and not (kind == FLIP and corrected):
                done = _split(ops, vsid, last, jobs)
            elif repeat and not merged:
                done = _own_ask(ops, vsid, repeat[1], repeat[2])
            elif kind == FLIP and last and not corrected:
                done = _combine(ops, vsid, last, jobs, now)
            if done is not None:
                done.at = now
                _done[vsid] = done
                _pending.pop(vsid, None)
                _repeats.pop(vsid, None)
                logger.info("voice ask correct: %s ask=%s from=%s",
                            done.kind, done.ask_id, done.other_id)
            elif kind == SPLIT and not (
                    last and _age(last, now) <= PENDING_S):
                # The request it refers to has not been sent yet.
                _pending[vsid] = now
            return done
    except Exception:  # noqa: BLE001 - the call goes on
        logger.exception("voice ask correct: %s failed", kind)
        return None


def just_done(vsid: str, now: Optional[float] = None) -> Optional[Done]:
    """The session's last correction, when it was made this soon."""
    now = time.time() if now is None else now
    with _lock:
        done = _done.get(vsid)
        return done if done and now - done.at <= AFTER_S else None


def already_moved(vsid: str, text: str,
                  now: Optional[float] = None) -> Optional[Done]:
    """The correction that already gave these words their place, when the
    Overseer now sends them again (worded as a separate ask, say)."""
    done = just_done(vsid, now)
    if done is None or len(done.text.split()) < OVERLAP_MIN_WORDS:
        return None
    return done if overlaps(done.text, text) else None


def take_pending(vsid: str, now: Optional[float] = None) -> bool:
    """True once when the originator just said the next request is a
    separate one."""
    now = time.time() if now is None else now
    with _lock:
        at = _pending.pop(vsid, None)
        return at is not None and now - at <= PENDING_S


def merged_copy(ops: Ops, vsid: str, text: str,
                now: Optional[float] = None) -> Optional[dict]:
    """The session's newest addendum when ``text``, now sent as a new ask,
    is the same request: the merged copy to take off the earlier ask."""
    now = time.time() if now is None else now
    jobs = _session_jobs(ops.jobs(), vsid)
    last = jobs[-1] if jobs else None
    if (not last or not last.get("parent")
            or not 0 <= _age(last, now) <= WINDOW_S
            or len(str(last.get("text") or "").split()) < OVERLAP_MIN_WORDS):
        return None
    return last if overlaps(last["text"], text) else None


def on_events(events: list, session_of: Callable[[str], Optional[dict]],
              enabled: Callable[[str], bool], held: Callable[[str], bool],
              ops: Ops) -> None:
    """Turn log hook: act on a correction the originator spoke. ``held``
    says another guard is waiting for the originator's answer on the
    call, so the line is that answer."""
    for e in events or []:
        if not (isinstance(e, dict) and e.get("kind") == "user_transcript"
                and not e.get("injected") and isinstance(e.get("text"), str)):
            continue
        kind = order_of(e["text"])
        conv = str(e.get("conv") or "")
        if not kind or not conv or held(conv):
            continue
        rec = session_of(conv)
        if rec is None or not enabled(str(rec.get("user") or "")):
            continue
        apply(kind, str(rec.get("id") or ""), ops)
