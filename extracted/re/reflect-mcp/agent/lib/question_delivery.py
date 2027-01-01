# @scry.entry
# id: code.question-delivery-state~a3ef4ccb
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:lib", "lib", "topic:question-registry", "question-registry",
#        "topic:answer-delivery", "answer-delivery", "question-848",
#        "undelivered-answers", "directive-step", "no-action-note"]
# summary: >
#   Whether a recorded answer has reached the work it decides (question
#   848, option fh). state(doc) reads the newest answer's delivery steps
#   and says delivered or undelivered: delivered needs a directive or
#   decision message to every track in the question's `cares` list (or,
#   with no cares, any directive, decision message or released followup;
#   a request of kind do is delivered by the release of its followups, or
#   at once when nothing waits),
#   or an explicit note (no action needed, or a clarification put back to
#   the originator). record_directive and record_note write those steps;
#   link_send records a directive from `reflect track send --question N`
#   or from a subject that names the question; after_answer emits the
#   question.answered event; epoch is the time tracking started. Also:
#   answer delivery, delivered, undelivered, cares, question.answered,
#   reflect question delivered, track send --question, delivery state,
#   directive:<track> step, note step, answers that reached no one.
# rationale: >
#   On 2026-12-24 about 25 answered questions had no directive sent: an
#   answer to a question an ask posed released nothing and told nobody,
#   and the registry still recorded its delivery as done. Delivery is
#   now a fact code can read, so an answer nobody acted on is visible
#   and can be routed.
# applies: >
#   deciding whether an answer was delivered, recording a directive or a
#   note against an answer, changing what counts as delivered, linking a
#   track send to a question
# seeded_questions:
#   - "When does the registry count an answer as delivered?"
#   - "How do I record that an answer needs no action?"
#   - "How is a directive linked to the question it answers?"
#   - "question delivery state undelivered cares"
# depends_on:
#   - "code.questions-registry-lib~ac049a52"
# @scry.entry.end
"""Whether an answer reached the work it decides (question 848, fh).

An answer is *delivered* when one of these is recorded against it:

- a note: ``no-action`` (nobody has to act) or ``clarification`` (the
  answer was not an answer, and a question went back to the originator);
- with a ``cares`` list on the question: a directive or decision message
  to every track in it;
- with no ``cares`` list: any directive, any decision message, or at
  least one followup released, closed or noted by the answer.

Anything else is *undelivered*. The steps live in the ``delivered``
events of agent/questions.jsonl, so the state is read from the log alone.
Only answers recorded at or after ``epoch()`` are tracked: the answers
from before this code are not routed again.
"""
from __future__ import annotations

import calendar
import os
import re
import time
from pathlib import Path
from typing import Any

from agent.lib import question_requests as REQ
from agent.lib import questions as Q

MAX_ATTEMPTS = 3          # forks tried for one answer
FORK_TIMEOUT_S = 900      # a started fork older than this is not running
AUTO_LINK_S = 3600        # a subject links to an answer this recent
RESEND_S = 600            # a second send of a delivered answer is refused
NOTE_KINDS = ("no-action", "clarification")
STEP_FORK = "fork"
STEP_NOTE = "note"
STEP_NOTICE = "notice:originator"
_LINK_KINDS = ("request", "decision", "deploy-request")
_Q_RE = re.compile(r"\bquestions?\s+#?(\d+(?:\s*(?:,|and|&)\s*#?\d+)*)", re.I)


def ts_of(iso: Any) -> float:
    try:
        return float(calendar.timegm(
            time.strptime(str(iso)[:19], "%Y-%m-%dT%H:%M:%S")))
    except (ValueError, TypeError):
        return 0.0


def iso_of(now: float | None = None) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ",
                         time.gmtime(time.time() if now is None else now))


# ---- the time tracking started ------------------------------------
def epoch_path(root=None) -> Path:
    return (Q.main_root(root) / "agent" / "runtime" / "state"
            / "question-delivery-since")


def epoch(root=None) -> str | None:
    """The time from which answers are tracked, or None before the first
    answer or sweep under this code."""
    try:
        s = epoch_path(root).read_text().strip()
    except OSError:
        return None
    return s or None


def ensure_epoch(root=None, now: float | None = None) -> str:
    """Fix the starting time once. Two processes that race both end with
    the value of the one that created the file."""
    have = epoch(root)
    if have:
        return have
    p = epoch_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        return epoch(root) or iso_of(now)
    with os.fdopen(fd, "w") as fh:
        fh.write(iso_of(now) + "\n")
    return epoch(root) or iso_of(now)


# ---- reading the state --------------------------------------------
def state(doc: dict, *, since: str | None = None,
          now: float | None = None) -> dict:
    """The delivery state of ``doc``'s newest answer (a fold document or
    a view). ``tracked`` is true when the answer is at or after ``since``."""
    answers = doc.get("answers") or []
    if doc.get("state") != "answered" or not answers:
        return {"state": "none"}
    ans = answers[-1]
    reached: list[str] = []
    released, note, fork, noticed = 0, None, None, False
    ran = False                     # the followup release is recorded
    plan_sent = False
    woken: set = set()
    for st in ans.get("delivered") or []:
        sid = str(st.get("id") or "")
        if sid == STEP_FORK:
            fork = st
        elif not st.get("ok"):
            continue
        elif sid == STEP_NOTE:
            note = st
        elif sid == STEP_NOTICE:
            noticed = True
        elif sid.startswith("plan-accept:"):
            plan_sent = True
        elif sid.startswith(("directive:", "decision:")):
            t = sid.split(":", 1)[1]
            if t not in reached:
                reached.append(t)
        elif sid == "followups":
            ran = True
            # "noted" still waits on another number and "held" on a plan:
            # neither woke its track.
            woken |= {t.get("track") for t in st.get("touched") or []
                      if t.get("action") in ("released", "closed")}
            released += sum(1 for t in st.get("touched") or []
                            if t.get("action") != "error")
    act = REQ.kind_of(doc) == "do"
    sent = bool(reached)
    if ran and not act:      # a waiting track was told by its followup
        reached += sorted((REQ.waiter_tracks(doc) & woken) - set(reached))
    owed = [] if act else [t for t in doc.get("cares") or []
                           if t not in reached]
    out: dict = {"reached": reached, "released": released, "owed": owed,
                 "noticed": noticed,
                 "tracked": bool(since) and str(ans.get("ts") or "") >= since}
    if fork is not None:
        out["fork"] = {k: fork.get(k) for k in
                       ("ask", "attempt", "state", "at", "error")
                       if fork.get(k) is not None}
    if note is not None:
        out.update(state="delivered", how=note.get("kind") or "note",
                   note=note.get("text"))
    elif act and (ran or not REQ.active_waiters(doc)):
        out.update(state="delivered",
                   how="followup" if released else "nobody-waiting")
    elif not act and not owed and (reached or released or plan_sent):
        out.update(state="delivered",
                   how="directive" if sent else
                   "followup" if released else "plan")
    else:
        attempts = int((fork or {}).get("attempt") or 0)
        t = time.time() if now is None else now
        live = (fork is not None and fork.get("state") == "started"
                and t - ts_of(fork.get("at")) < FORK_TIMEOUT_S)
        out.update(
            state="undelivered", attempts=attempts,
            phase=("routing" if live else
                   "failed" if attempts >= MAX_ATTEMPTS else "waiting"),
            why=("the followups that waited on it were not released" if act
                 else "no directive is recorded for " + ", ".join(owed)
                 if owed else
                 "no directive and no note is recorded for this answer"))
    return out


def describe(d: dict) -> str:
    """One plain line for a person: the CLI and the notices use it."""
    if d.get("state") == "delivered":
        if d.get("how") in NOTE_KINDS:
            return f"delivered ({d['how']}: {d.get('note') or ''})".rstrip()
        if d.get("how") == "plan":
            return "delivered: the answer sent the plan"
        if d.get("how") == "nobody-waiting":
            return "delivered: nobody waited on it"
        to = ", ".join(d.get("reached") or []) or "a waiting followup"
        return f"delivered to {to}"
    if d.get("state") != "undelivered":
        return "no answer"
    tail = {"routing": "a reflect fork is writing the directive",
            "failed": f"{d.get('attempts')} forks ended without one",
            "waiting": "waiting for a directive or a note"}[d["phase"]]
    return f"NOT delivered: {d['why']}; {tail}"


def person_text(d: dict) -> str:
    """The line a question card shows the originator, or "" for none
    (an open question, or an old answer from before tracking)."""
    if d.get("state") == "delivered":
        if d.get("how") == "no-action":
            return f"No action needed: {d.get('note') or ''}".rstrip(": ")
        if d.get("how") == "clarification":
            return f"reflect asked you to clarify: {d.get('note') or ''}".rstrip(": ")
        if d.get("reached"):
            return "Delivered to " + ", ".join(d["reached"])
        if d.get("how") == "plan":
            return "Delivered: the plan was sent"
        if d.get("how") == "nobody-waiting":
            return ""
        return "Delivered: the work that waited on it has your answer"
    if d.get("state") != "undelivered" or not d.get("tracked"):
        return ""
    to = (" to " + ", ".join(d["owed"])) if d.get("owed") else ""
    if d["phase"] == "routing":
        return f"Not delivered yet: reflect is writing the directive{to}"
    if d["phase"] == "failed":
        return (f"Not delivered: reflect tried {d.get('attempts')} times and "
                f"sent no directive{to}. It is in your inbox")
    return f"Not delivered yet: no directive has been sent{to}"


# ---- recording delivery -------------------------------------------
def _add_step(n: int, step: dict, root) -> dict:
    with Q._writer(root) as tx:
        doc = tx.f.doc(int(n))
        if doc is None:
            raise Q.QuestionError("unknown_question", f"no question {n}", n=n)
        if not doc["answers"]:
            raise Q.QuestionError(
                "not_answered", f"question {n} has no answer", n=n)
        tx.emit({"ev": "delivered", "n": int(n), "ts": Q._now(),
                 "by": tx.actor, "steps": [step]})
        return state(tx.f.doc(int(n)), since=epoch(root))


def record_directive(n: int, track: str, msg: str, *, auto: bool = False,
                     root=None) -> dict:
    """Record that the message ``msg`` in ``track``'s inbox carries the
    answer to question ``n``. ``auto`` marks a link made from the subject
    line, not from ``--question``."""
    step = {"id": f"directive:{track}", "to": track, "kind": "inbox",
            "ok": True, "msg": msg}
    if auto:
        step["auto"] = True
    return _add_step(n, step, root)


def record_note(n: int, kind: str, text: str, *, root=None) -> dict:
    """Record that the answer needs no directive: ``no-action`` with the
    reason, or ``clarification`` with what was put back to the
    originator. The text is required: a bare mark explains nothing."""
    if kind not in NOTE_KINDS:
        raise Q.QuestionError("bad_call", "kind is no-action or clarification")
    text = " ".join(str(text or "").split())
    if not text:
        raise Q.QuestionError("note_required", "say why in a sentence")
    return _add_step(n, {"id": STEP_NOTE, "kind": kind, "ok": True,
                         "text": Q._redact(text, root)[:500]}, root)


def question_numbers(text: str) -> list[int]:
    out: list[int] = []
    for m in _Q_RE.finditer(text or ""):
        for d in re.findall(r"\d+", m.group(1)):
            if int(d) not in out:
                out.append(int(d))
    return out


def check_linkable(question: Any, root=None) -> tuple[list[int], str | None]:
    """The numbers of ``--question`` and, when one cannot take a
    directive, the reason: checked before the message is written."""
    raw = question if isinstance(question, (list, tuple)) else [question]
    try:
        ns = [int(x) for x in raw]
    except (TypeError, ValueError):
        return [], f"question must be a number, got {question!r}"
    for n in ns:
        got = Q.show(n=n, root=root)
        if not got.get("found"):
            return ns, f"no question {n}"
        if not got["question"]["answers"]:
            return ns, (f"question {n} has no answer yet; --question links "
                        "a directive to a recorded answer")
    return ns, None


def link_send(track: str, kind: str, subject: str, msg: str, *,
              question: Any = None, root=None,
              now: float | None = None) -> list[dict]:
    """Called by send_to_track after a message is written. With
    ``question`` it records the directive against each number. Without, a
    request or decision to a track whose subject names a question with a
    tracked, undelivered answer under an hour old is linked too, marked
    ``auto``. Never raises: the message is already sent."""
    out: list[dict] = []
    try:
        if question is False or track == "originator":
            return out
        if question is not None:
            ns, _ = check_linkable(question, root)
            for n in ns:
                d = record_directive(n, track, msg, root=root)
                out.append({"n": n, "auto": False, "state": d["state"]})
            return out
        if kind not in _LINK_KINDS:
            return out
        since = epoch(root)
        t = time.time() if now is None else now
        for n in question_numbers(subject) if since else []:
            got = Q.show(n=n, root=root)
            if not got.get("found"):
                continue
            v = got["question"]
            d = state(v, since=since, now=t)
            if (d.get("state") == "undelivered" and d["tracked"]
                    and t - ts_of(v["answers"][-1]["ts"]) < AUTO_LINK_S):
                d = record_directive(n, track, msg, auto=True, root=root)
                out.append({"n": n, "auto": True, "state": d["state"]})
    except Exception as exc:  # noqa: BLE001
        out.append({"error": f"{type(exc).__name__}: {exc}"})
    return out


# ---- one answer, one message --------------------------------------
# The registry sends the track that asked a decision message when the
# answer is recorded. A session that then sends the same answer by hand
# gives that track two messages (question 774, 2026-12-26).
def _message_id(root, track: str, msg: str) -> str:
    """The frontmatter id of the message file ``msg`` of ``track``,
    wherever routing has moved it; "" when it cannot be read."""
    for path in (Q._tracks_dir(root) / track).glob(f"**/{msg}"):
        try:
            head = path.read_text(encoding="utf-8")[:2000]
        except OSError:
            continue
        m = re.search(r"^id:\s*([0-9a-f-]{36})\s*$", head, re.M)
        if m:
            return m.group(1)
    return ""


def _decision_sent(answer: dict, track: str) -> str:
    for st in answer.get("delivered") or []:
        if st.get("ok") and st.get("id") == f"decision:{track}":
            return str(st.get("msg") or "")
    return ""


def resend_refusal(track: str, kind: str, sender: str, subject: str,
                   body: str, *, question: Any = None,
                   in_reply_to: str | None = None, root=None,
                   now: float | None = None) -> str | None:
    """Why ``reflect track send`` refuses this message, or None.

    Refused: a message that names (in its subject or body, or with
    ``question``) a question whose answer the registry sent to ``track``
    under RESEND_S ago. It counts for a directive (request, decision,
    deploy-request) from anyone, and for any kind but a readback from
    ``originator``, the sender of control sessions and voice ask forks. A
    reply (``in_reply_to``) passes: it adds to the decision message.
    Never raises.
    """
    try:
        if in_reply_to or track == "originator" or kind == "readback":
            return None
        if kind not in _LINK_KINDS and sender != "originator":
            return None
        ns = question_numbers(f"{subject or ''}\n{body or ''}")
        for x in (question if isinstance(question, (list, tuple))
                  else [question]):
            if x not in (None, False) and int(x) not in ns:
                ns.append(int(x))
        t = time.time() if now is None else now
        for n in ns:
            got = Q.show(n=n, root=root)
            answers = (got.get("question") or {}).get("answers") or []
            if not answers:
                continue
            msg = _decision_sent(answers[-1], track)
            age = t - ts_of(answers[-1].get("ts"))
            if not msg or age >= RESEND_S:
                continue
            mid = _message_id(root, track, msg) or "<its id>"
            return (
                f"the answer to question {n} already reached {track} "
                f"{int(max(age, 0) // 60)} min ago, as the decision message "
                f"{msg} that the registry sent. Do not send it again. To add "
                f"instructions, send them as a reply: --in-reply-to {mid}. "
                "To send anyway: --resend-answer (MCP: resend_answer=true).")
    except Exception:  # noqa: BLE001 - a guard never breaks a send
        return None
    return None


def delivery_note(steps: list[dict], root=None) -> str:
    """What ``question answer`` tells its caller about the decision
    messages it just sent: where they went, and not to send them again."""
    parts = []
    for st in steps or []:
        sid = str(st.get("id") or "")
        if not (st.get("ok") and sid.startswith("decision:") and st.get("msg")):
            continue
        track = sid.split(":", 1)[1]
        mid = _message_id(root, track, st["msg"])
        reply = f" To add instructions, reply with --in-reply-to {mid}." if mid else ""
        parts.append(f"Delivered to {track} as a decision message "
                     f"({st['msg']}). Do not send it again.{reply}")
    return " ".join(parts)


# ---- the question.answered event ----------------------------------
def after_answer(n: int, *, via: str | None = None, root=None) -> dict:
    """Emit one ``question.answered`` event for the newest answer of
    question ``n`` and return its delivery state. Never raises."""
    try:
        got = Q.show(n=int(n), root=root)
        v = got["question"]
        ans = v["answers"][-1]
        d = v["delivery"]
        from agent.runtime.events import emit_event  # noqa: PLC0415
        by = ans.get("by") or {}
        emit_event(
            "question.answered", track=by.get("track") or "",
            wake_id=by.get("wake") or "",
            payload={"n": int(n), "keys": ans.get("keys") or [],
                     "text": (ans.get("text") or "")[:500] or None,
                     "via": ans.get("via") or via, "by": by,
                     "posed_by": v.get("by") or {},
                     "cares": v.get("cares") or [],
                     "watchers": [w.get("track") for w in v["watchers"]],
                     "delivery": d.get("state"), "reached": d.get("reached"),
                     "released": d.get("released"), "owed": d.get("owed")},
            runtime_root=Q.main_root(root) / "agent" / "runtime")
        return d
    except Exception as exc:  # noqa: BLE001
        return {"state": "unknown", "error": f"{type(exc).__name__}: {exc}"}
