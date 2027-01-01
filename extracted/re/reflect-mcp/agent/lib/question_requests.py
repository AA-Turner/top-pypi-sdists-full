# @scry.entry
# id: code.question-requests~f982dc20
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:lib", "lib", "topic:question-registry", "question-registry",
#        "topic:action-items", "action-items", "requests", "waiters"]
# summary: >
#   The registry's requests to do something (action-items plan unit U1).
#   The fields a request adds to a question (kind decide|do, need_type,
#   body, done_by_evidence, act, due), the fixed verbs Done, Drop, Defer,
#   Verified and Didn't work and what a key naming one records, closing on
#   evidence (done), defer and undefer, the waiters (add_waiter,
#   waiter_left, file), the release of a dropped request and item:<n>
#   lookup. The events are folded in agent/lib/questions.py. Also:
#   request kind do, do-request, need_type, shared act, act:<key>, waiter,
#   deferred_until, reflect question done, reflect question defer,
#   item:n, legacy item, file a request, outcome verified failed done.
# rationale: >
#   Action items move into the question registry, so one store and one
#   counter hold both a decision and a request to do something. These
#   rules keep a decision answerable only by the person while an act can
#   be closed by whoever saw it done.
# applies: >
#   changing how a request to do something is filed, closed, deferred or
#   dropped, adding a waiter to a request, resolving an item:<n> id,
#   building action-items units U2 to U4
# seeded_questions:
#   - "How do I file a request to do something in the registry?"
#   - "What closes a do request on evidence?"
#   - "What happens when the originator says the Drop letter?"
#   - "question waiters file add_waiter waiter_left"
# depends_on:
#   - "code.questions-registry-lib~ac049a52"
# implements:
#   - "design.action-items-into-question-registry~9a50d987#3,4,5,6"
# @scry.entry.end
"""Requests to do something, in the question registry.

A *request* is a registry record. ``kind`` ``decide`` (every record from
before this unit) asks the person to say something; ``do`` asks them to
do something. The fold of the events lives in agent/lib/questions.py;
this module holds the rules and the writers that only requests need.

    file(request, waiter)   mint or join, and record who waits, in one hold
    add_waiter(n, waiter)   waiter_left(n, followup, why)
    done(n, evidence, via)  close a done_by_evidence request
    defer(n, until)         undefer(n)
"""
from __future__ import annotations

import datetime as _dt
import re
from pathlib import Path
from typing import Any

KINDS = ("decide", "do")
NEED_TYPES = ("pick", "go-ahead", "info", "test", "key", "drop", "reminder")
DO_VERBS = ("Done", "Drop", "Defer")
TEST_VERBS = ("Verified", "Didn't work")
GO_AHEAD_OPTIONS = ("Go", "Hold")
#: What a key whose label is a fixed verb records, on a ``do`` request.
VERB_OF = {"done": "done", "drop": "drop", "defer": "defer",
           "verified": "verified", "didn't work": "failed"}
OUTCOMES = ("verified", "failed", "done")
#: ``via`` values that mean the person said it: no evidence is needed.
PERSON_VIA = ("voice", "chat", "email", "dashboard")
WORK = ("finished", "stopped")
DEFAULT_DEFER = _dt.timedelta(hours=24)
MAX_DEFER = _dt.timedelta(days=366)
_STAMP = "%Y-%m-%dT%H:%M:%SZ"
_ITEM_RE = re.compile(r"\s*item\s*[:#]\s*(\d+)\s*", re.I)
_ACT_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")


def _error(code: str, message: str, **extra: Any):
    from agent.lib import questions as Q  # noqa: PLC0415
    return Q.QuestionError(code, message, **extra)


def _now() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


# ---- reading a record ---------------------------------------------
def kind_of(doc: dict) -> str:
    return doc.get("kind") or "decide"


def item_number(ref: Any) -> int | None:
    """The number of an ``item:<n>`` reference, else None."""
    m = _ITEM_RE.fullmatch(ref) if isinstance(ref, str) else None
    return int(m.group(1)) if m else None


def item_of(doc: dict) -> int | None:
    """The action item this record is: ``legacy.item``, or the topic
    ``action-item:<n>`` that `action-item create` gives a pick."""
    legacy = doc.get("legacy")
    if isinstance(legacy, dict):
        v = legacy.get("item")
        if isinstance(v, int) or (isinstance(v, str) and v.isdigit()):
            return int(v)
    topic = str(doc.get("topic") or "")
    head, _, tail = topic.partition(":")
    return int(tail) if head == "action-item" and tail.isdigit() else None


def active_waiters(doc: dict) -> list[dict]:
    return [w for w in doc.get("waiters") or [] if not w.get("left")]


def waiter_tracks(doc: dict) -> set[str]:
    """Tracks with a waiter that has not left: each is told through its
    released followup."""
    out = set()
    for w in active_waiters(doc):
        ref = str(w.get("followup") or "")
        ref = ref[3:] if ref.startswith("fu:") else ref
        if "/" in ref:
            out.add(ref.split("/", 1)[0])
    return out


def is_deferred(doc: dict) -> bool:
    until = doc.get("deferred_until")
    return bool(until) and str(until) > _now().strftime(_STAMP)


def told_by_followup(doc: dict, tracks_dir: Path) -> set[str]:
    """Tracks an answer reaches through a followup, so they get no decision
    message: a waiter whose followup is still in blocked-on-trigger/ and
    waits on no other number, so this answer releases it, or one an earlier
    delivery of this answer released. A followup that stays blocked on
    another number, or one its track unblocked by hand, is told by the
    message."""
    from agent.cli.ops import followup as fu  # noqa: PLC0415
    out = set()
    for w in active_waiters(doc):
        ref = str(w.get("followup") or "").removeprefix("fu:")
        track, _, name = ref.partition("/")
        if not name:
            continue
        base = Path(tracks_dir) / track
        folders = [base, *(base / ".instances").glob("*")]
        for f in folders:
            path = f / "followup" / "blocked-on-trigger" / name
            if not path.is_file():
                continue
            numbers = fu.question_numbers(fu.link_header(
                path.read_text(errors="replace")).get(fu.QUESTIONS_KEY))
            if numbers == [doc.get("n")]:
                out.add(track)
    answers = doc.get("answers") or []
    for st in (answers[-1].get("delivered") or []) if answers else []:
        if st.get("id") == "followups":
            out |= {t.get("track") for t in st.get("touched") or []
                    if t.get("action") == "released"} - {None}
    return out


# ---- the fields of a new request ----------------------------------
def fixed_verbs(need_type: str | None) -> tuple[str, ...]:
    return TEST_VERBS if need_type == "test" else DO_VERBS


def clean_fields(raw: dict, options: list[dict], root) -> dict:
    """The request fields of one mint item. Fills ``options`` with the
    default labels when the filer gave none."""
    from agent.lib import questions as Q  # noqa: PLC0415
    kind = str(raw.get("kind") or "decide").strip()
    if kind not in KINDS:
        raise _error("bad_kind", "kind is decide or do")
    need = str(raw.get("need_type") or "").strip() or None
    if need is not None and need not in NEED_TYPES:
        raise _error("bad_need_type",
                     "need_type is one of " + ", ".join(NEED_TYPES))
    body = Q._redact(str(raw.get("body") or "").strip(), root)
    act = str(raw.get("act") or "").strip() or None
    if act is not None and not _ACT_RE.fullmatch(act):
        raise _error("bad_act", f"act is a short lower-case key, not {act!r}")
    due = str(raw.get("due") or "").strip() or None
    if due is not None:
        if need != "reminder":
            raise _error("due_needs_reminder",
                         "due is only for need_type reminder")
        try:
            _dt.date.fromisoformat(due)
        except ValueError:
            raise _error("bad_due", f"due is a date (YYYY-MM-DD), not {due!r}") \
                from None
    if not options:
        labels = (fixed_verbs(need) if kind == "do" else
                  GO_AHEAD_OPTIONS if need == "go-ahead" else ())
        options.extend({"label": lab, "key": None} for lab in labels)
    evidence = bool(raw.get("done_by_evidence"))
    if evidence:
        if kind != "do":
            raise _error("evidence_on_decision",
                         "done_by_evidence is for a request to do something; "
                         "only the person's answer closes a decision")
        allowed = fixed_verbs(need)
        if sorted(o["label"] for o in options) != sorted(allowed):
            raise _error("evidence_on_options",
                         "done_by_evidence needs the fixed verbs as options ("
                         + ", ".join(allowed) + "), not the filer's own")
    return {"kind": kind, "need_type": need, "body": body,
            "done_by_evidence": evidence, "act": act, "due": due}


# ---- closing ------------------------------------------------------
def verb_of(doc: dict, keys: list[str]) -> str | None:
    """The fixed verb the chosen keys name on a ``do`` request."""
    if kind_of(doc) != "do":
        return None
    verbs = [VERB_OF[lab] for lab in
             (o["label"].strip().lower() for o in doc.get("options") or []
              if o["key"] in keys) if lab in VERB_OF]
    if len(verbs) > 1:
        raise _error("two_verbs", "choose one of " + ", ".join(verbs))
    verb = verbs[0] if verbs else None
    if verb in ("verified", "failed") and doc.get("need_type") != "test":
        return None
    return verb


def outcome_refusal(doc: dict, outcome: str, via: str | None,
                    evidence: str | None) -> str | None:
    """Why ``outcome``, passed by the caller, cannot close ``doc``."""
    n = doc.get("n")
    if outcome not in OUTCOMES:
        return "outcome is verified, failed or done"
    if kind_of(doc) != "do":
        return (f"question {n} is a decision; only the person's answer closes "
                "it, with a letter or words")
    test = doc.get("need_type") == "test"
    if outcome != "done":
        return None if test else (
            f"question {n} is not a test; verified and failed are for a test")
    if test:
        return f"question {n} is a test; only Verified or Didn't work close it"
    if not doc.get("done_by_evidence"):
        return (f"question {n} is not marked done_by_evidence; only the "
                "person's answer closes it")
    if not (evidence or "").strip() and via not in PERSON_VIA:
        return ("say what was seen (--evidence), or pass --via when the "
                "person said it (" + ", ".join(PERSON_VIA) + ")")
    return None


def parse_until(value: Any) -> str:
    """A defer time: it needs a timezone and lies within 366 days."""
    try:
        when = _dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        raise _error("bad_until",
                     f"defer needs a date and time, got {value!r}") from None
    if when.tzinfo is None:
        raise _error("bad_until", f"defer time needs a timezone, got {value!r}")
    when = when.astimezone(_dt.timezone.utc)
    if not _now() < when <= _now() + MAX_DEFER:
        raise _error("bad_until",
                     "defer to a time in the next year, not the past")
    return when.strftime(_STAMP)


_COUNTS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4,
           "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
_SPAN_RE = re.compile(r"\b(\d+|" + "|".join(_COUNTS) + r")\s*"
                      r"(minute|hour|day|week|month)s?\b", re.I)
_ISO_RE = re.compile(r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?"
                     r"(?:Z|[+-]\d{2}:?\d{2})?)?")
_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
         "sunday")


def until_from_words(text: str | None) -> str:
    """When a Defer said with ``text`` comes back: the time in the words
    ("in 3 days", "tomorrow", "Friday", a date), else 24 hours."""
    said = (text or "").lower()
    now = _now()
    iso = _ISO_RE.search(text or "")
    if iso:
        raw = iso.group(0)
        if len(raw) == 10:
            raw += "T16:00:00Z"
        elif not re.search(r"(Z|[+-]\d{2}:?\d{2})$", raw):
            raw += "Z"
        return parse_until(raw)
    span = _SPAN_RE.search(said)
    if span:
        count = _COUNTS.get(span.group(1)) or int(span.group(1))
        unit = span.group(2)
        step = (_dt.timedelta(days=30) if unit == "month"
                else _dt.timedelta(**{unit + "s": 1}))
        return parse_until((now + step * count).isoformat())
    if "next week" in said:
        return (now + _dt.timedelta(days=7)).strftime(_STAMP)
    day = next((i for i, d in enumerate(_DAYS) if d in said), None)
    if day is not None:
        ahead = (day - now.weekday()) % 7 or 7
        return (now + _dt.timedelta(days=ahead)).strftime(_STAMP)
    return (now + DEFAULT_DEFER).strftime(_STAMP)


def done(n: Any, evidence: str | None = None, via: str | None = None, *,
         root=None) -> dict:
    """Close a request someone saw done. The short form of
    ``answer(n=n, outcome="done")``."""
    from agent.lib import questions as Q  # noqa: PLC0415
    return Q.answer(n=n, outcome="done", evidence=evidence, via=via, root=root)


def _open_doc(tx, n: Any) -> dict:
    """The open record ``n`` (a number or ``item:<n>``) in ``tx``."""
    from agent.lib import questions as Q  # noqa: PLC0415
    num = Q._number(tx.conn, n)
    doc = tx.f.doc(num) if num else None
    if doc is None:
        raise _error("unknown_question", f"no question {n}")
    if doc["state"] != "open":
        raise _error("not_open", f"question {doc['n']} is {doc['state']}",
                     n=doc["n"])
    return doc


def defer(n: Any, until: Any, *, root=None) -> dict:
    """Hide an open request until ``until``. It stays open and keeps its
    letters."""
    from agent.lib import questions as Q  # noqa: PLC0415
    stamp = parse_until(until)
    with Q._writer(root) as tx:
        doc = _open_doc(tx, n)
        tx.emit({"ev": "deferred", "n": doc["n"], "ts": Q._now(),
                 "by": tx.actor, "until": stamp})
    return {"ok": True, "n": doc["n"], "deferred_until": stamp}


def undefer(n: Any, *, root=None) -> dict:
    """Bring a deferred request back now."""
    from agent.lib import questions as Q  # noqa: PLC0415
    with Q._writer(root) as tx:
        doc = _open_doc(tx, n)
        if doc.get("deferred_until"):
            tx.emit({"ev": "deferred", "n": doc["n"], "ts": Q._now(),
                     "by": tx.actor, "until": None})
    return {"ok": True, "n": doc["n"], "deferred_until": None}


# ---- waiters ------------------------------------------------------
def clean_waiter(raw: Any, root) -> dict:
    from agent.lib import questions as Q  # noqa: PLC0415
    if not isinstance(raw, dict) or not str(raw.get("followup") or "").strip():
        raise _error("followup_required",
                     "a waiter names its followup: fu:<track>/<file name>")
    work = str(raw.get("work") or "").strip() or None
    if work is not None and work not in WORK:
        raise _error("bad_work", "work is finished or stopped")
    instance = raw.get("instance")
    if instance is not None and not isinstance(instance, int):
        if not str(instance).isdigit():
            raise _error("bad_instance", f"instance is a number, not {instance!r}")
        instance = int(instance)
    criteria = " ".join(str(raw.get("criteria") or "").split())
    out = {"followup": str(raw["followup"]).strip(), "instance": instance,
           "work": work, "criteria": Q._redact(criteria, root),
           "ask_id": str(raw.get("ask_id") or "").strip() or None}
    if raw.get("by_hand"):
        out["by_hand"] = True
    return out


def add_waiter(n: Any, waiter: dict, *, root=None) -> dict:
    """Record that a followup waits on an open request."""
    from agent.lib import questions as Q  # noqa: PLC0415
    w = clean_waiter(waiter, root)
    with Q._writer(root) as tx:
        doc = _open_doc(tx, n)
        tx.emit({"ev": "waiter", "n": doc["n"], "ts": Q._now(),
                 "by": tx.actor, **w})
        return {"ok": True, "n": doc["n"],
                "waiters": len(active_waiters(tx.f.doc(doc["n"])))}


def waiter_left(n: Any, followup: str, why: str | None = None, *,
                instance: int | None = None, root=None) -> dict:
    """Record that a followup no longer waits (its track closed or
    unblocked it)."""
    from agent.lib import questions as Q  # noqa: PLC0415
    with Q._writer(root) as tx:
        doc = _open_doc(tx, n)
        hits = [w for w in active_waiters(doc) if w["followup"] == followup
                and (instance is None or w.get("instance") == instance)]
        if not hits:
            raise _error("no_waiter",
                         f"{followup} does not wait on question {doc['n']}")
        tx.emit({"ev": "waiter_left", "n": doc["n"], "ts": Q._now(),
                 "by": tx.actor, "followup": followup, "instance": instance,
                 "why": Q._redact(why, root) if why else None})
        return {"ok": True, "n": doc["n"],
                "waiters": len(active_waiters(tx.f.doc(doc["n"])))}


def file(request: dict, waiter: dict, *, request_id: str | None = None,
         root=None) -> dict:
    """Mint the request, or find the open one with its topic, and record
    the waiter, in one hold of the lock: two filings of one act at the
    same moment make one request with two waiters."""
    from agent.lib import questions as Q  # noqa: PLC0415
    w = clean_waiter(waiter, root)
    items = Q._clean_batch([request], root, False, False)
    with Q._writer(root) as tx:
        r = Q._mint_in(tx, items, request_id, False, False, root)[0]
        doc = _open_doc(tx, r["n"])
        tx.emit({"ev": "waiter", "n": doc["n"], "ts": Q._now(),
                 "by": tx.actor, **w})
    return {**r, "joined": r["existing"]}


# ---- a dropped request --------------------------------------------
def release_dropped(doc: dict, why: str | None, root) -> list[dict]:
    """Release every followup that waited on a dropped request and tell
    each that the originator dropped it. Returns the step records."""
    from agent.cli.ops import followup as fu  # noqa: PLC0415
    from agent.lib import questions as Q  # noqa: PLC0415
    n = doc["n"]
    note = f"the originator dropped request {n}; it will not be done"
    if why:
        note += f" ({why})"
    step: dict = {"id": "followups", "to": "followup", "mode": "release"}
    try:
        res = fu.answered_question(
            n, mode="release", note=note, tracks_dir=Q._tracks_dir(root),
            outcome="dropped", item=item_of(doc))
        step["touched"] = [{k: t.get(k) for k in ("track", "instance", "name",
                                                  "action")}
                           for t in res.get("touched") or []]
        errors = [str(t.get("message")) for t in res.get("touched") or []
                  if t.get("action") == "error"]
        step["ok"] = bool(res.get("ok")) and not errors
        if not step["ok"]:
            step["error"] = (res.get("message") or "; ".join(errors))[:500]
    except Exception as exc:  # noqa: BLE001 - the drop is already recorded
        step.update(ok=False, error=f"{type(exc).__name__}: {exc}"[:500])
    return [step]
