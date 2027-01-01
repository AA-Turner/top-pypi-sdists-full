# @scry.entry
# id: code.question-delivery-sweep~871c1e7d
# kind: code
# status: active
# weight: 0.8
# tags: ["scope:lib", "lib", "topic:question-registry", "question-registry",
#        "topic:answer-delivery", "answer-delivery", "question-848",
#        "dispatcher-sweep", "fork-claim", "retry", "originator-notice"]
# summary: >
#   The parts of answer delivery that run on a clock (question 848, fh).
#   sweep() runs on each dispatcher tick: it repeats failed delivery steps
#   with a doubling wait (six tries in an hour) and sends the originator
#   one inbox message naming every tracked answer that is still
#   undelivered after 15 minutes or after three failed forks.
#   due_for_fork, claim_fork, bind_fork and end_fork are what the
#   dashboard's answer fork runner uses: an answer is due 10 seconds after
#   a tap or 5 minutes after a model recorded it, a claim is written under
#   the registry lock so one answer never has two forks, at most three
#   forks are tried per answer, and fork_budget caps forks per day. Also:
#   answer delivery sweep, undelivered answers notice, fork claim, one
#   fork per answer (never for a request of kind do), forks per day cap, retry failed delivery, redeliver,
#   REFLECT_ANSWER_FORKS_PER_DAY, question-delivery.json.
# rationale: >
#   A delivery that failed once was never tried again, and an answer no
#   one acted on was invisible. The sweep is the net: it needs no
#   dashboard and no model, so it still reports when the fork runner is
#   not running.
# applies: >
#   changing when an answer fork starts, changing the retry schedule,
#   changing the undelivered-answers notice, debugging an answer that was
#   routed twice or never
# seeded_questions:
#   - "When does an answer get a reflect fork?"
#   - "What stops two forks for one answer?"
#   - "When is the originator told an answer was not delivered?"
#   - "answer delivery sweep retry notice"
# depends_on:
#   - "code.question-delivery-state~a3ef4ccb"
# @scry.entry.end
"""Answer delivery on a clock: the dispatcher's sweep and fork claims."""
from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path

from agent.lib import question_delivery as QD
from agent.lib import questions as Q

DEBOUNCE_S = 10           # a tap: wait this long, so a batch of taps is one fork
MODEL_GRACE_S = 300       # an ask, session or track recorded it: it usually
MODEL_KINDS = ("ask", "session", "track")   # sends the directive itself
NOTICE_AFTER_S = 900
RETRY_FOR_S = 3600
RETRY_MAX = 6
FORKS_PER_DAY = 40
FORK_BATCH = 5            # answers one fork may carry


def _state_path(root=None) -> Path:
    return (Q.main_root(root) / "agent" / "runtime" / "state"
            / "question-delivery.json")


def _load(root=None) -> dict:
    try:
        d = json.loads(_state_path(root).read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(data: dict, root=None) -> None:
    p = _state_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".qd-")
    with os.fdopen(fd, "w") as fh:
        json.dump(data, fh)
    os.replace(tmp, p)


def tracked(root=None, now: float | None = None) -> list[tuple[dict, dict]]:
    """(view, delivery state) of every tracked answered question, by
    number. The state is computed at ``now``."""
    since = QD.epoch(root)
    if not since:
        return []
    out = []
    for v in Q.list_questions("answered", root=root)["questions"]:
        d = QD.state(v, since=since, now=now)
        if d.get("tracked"):
            out.append((v, d))
    return sorted(out, key=lambda p: p[0]["n"])


def undelivered(root=None, now: float | None = None) -> list[tuple[dict, dict]]:
    return [(v, d) for v, d in tracked(root, now)
            if d["state"] == "undelivered"]


# ---- forks ---------------------------------------------------------
def due_for_fork(root=None, now: float | None = None) -> list[dict]:
    """Views of the answers a fork should take now."""
    t = time.time() if now is None else now
    out = []
    for v, d in undelivered(root, t):
        # An act has no directive to write: no fork for it, ever.
        if d["phase"] != "waiting" or v.get("kind") == "do":
            continue
        ans = v["answers"][-1]
        k = d["attempts"]
        if k:
            if t - QD.ts_of(d["fork"].get("at")) < 60 * 2 ** (k - 1):
                continue
        else:
            model = (ans.get("by") or {}).get("kind") in MODEL_KINDS
            if t - QD.ts_of(ans["ts"]) < (MODEL_GRACE_S if model
                                          else DEBOUNCE_S):
                continue
        out.append(v)
    return out


def claim_fork(ns: list[int], *, root=None,
               now: float | None = None) -> list[int]:
    """Mark a fork as started for each answer that can still take one.
    The check and the write are one registry transaction, so two
    processes that claim the same answer get it once between them."""
    t = time.time() if now is None else now
    since = QD.epoch(root)
    got: list[int] = []
    with Q._writer(root) as tx:
        for n in ns:
            doc = tx.f.doc(int(n))
            if doc is None or doc.get("kind") == "do":
                continue
            d = QD.state(doc, since=since, now=t)
            if d.get("state") != "undelivered" or d["phase"] != "waiting":
                continue
            tx.emit({"ev": "delivered", "n": int(n), "ts": Q._now(),
                     "by": tx.actor, "steps": [{
                         "id": QD.STEP_FORK, "ok": False, "state": "started",
                         "attempt": d["attempts"] + 1, "at": QD.iso_of(t)}]})
            got.append(int(n))
    return got


def _fork_step(doc: dict) -> dict | None:
    for st in doc["answers"][-1].get("delivered") or []:
        if st.get("id") == QD.STEP_FORK:
            return dict(st)
    return None


def bind_fork(ns: list[int], ask_id: str, *, root=None) -> None:
    """Write the ask that carries the fork onto each claim."""
    with Q._writer(root) as tx:
        for n in ns:
            doc = tx.f.doc(int(n))
            st = _fork_step(doc) if doc and doc["answers"] else None
            if st is None or st.get("state") != "started":
                continue
            st["ask"] = ask_id
            tx.emit({"ev": "delivered", "n": int(n), "ts": Q._now(),
                     "by": tx.actor, "steps": [st]})


def end_fork(ns: list[int], *, error: str | None = None, root=None,
             now: float | None = None) -> dict[int, str]:
    """Close each claim. A fork that left its answer undelivered is a
    failed try, whatever it said: only a recorded directive or note
    counts. Returns the delivery state per question."""
    t = time.time() if now is None else now
    since = QD.epoch(root)
    out: dict[int, str] = {}
    with Q._writer(root) as tx:
        for n in ns:
            doc = tx.f.doc(int(n))
            st = _fork_step(doc) if doc and doc["answers"] else None
            if st is None or st.get("state") != "started":
                continue
            ok = QD.state(doc, since=since, now=t)["state"] == "delivered"
            st.update(state="ended", ok=ok, at=QD.iso_of(t))
            st.pop("error", None)
            if not ok:
                st["error"] = (error or "the fork ended without a directive "
                               "or a note for this answer")[:300]
            tx.emit({"ev": "delivered", "n": int(n), "ts": Q._now(),
                     "by": tx.actor, "steps": [st]})
            out[int(n)] = "delivered" if ok else "undelivered"
    return out


def fork_budget(root=None, now: float | None = None, *, take: int = 0) -> int:
    """Forks left today. ``take`` counts that many as started first."""
    day = QD.iso_of(now)[:10]
    try:
        cap = int(os.environ.get("REFLECT_ANSWER_FORKS_PER_DAY")
                  or FORKS_PER_DAY)
    except ValueError:
        cap = FORKS_PER_DAY
    data = _load(root)
    used = int((data.get("forks") or {}).get(day) or 0)
    if take:
        used += take
        data["forks"] = {day: used}
        _save(data, root)
    return max(0, cap - used)


# ---- the dispatcher's sweep ---------------------------------------
def _picked(v: dict, ans: dict) -> str:
    return Q._answer_text(v, ans)


def notice_text(late: list[tuple[dict, dict]]) -> tuple[str, str, str]:
    """(subject, summary, body) of the originator's message."""
    nums = ", ".join(str(v["n"]) for v, _ in late)
    one = len(late) == 1
    subject = (f"Answer not delivered: question {nums}" if one
               else f"Answers not delivered: questions {nums}")[:120]
    lines = [
        ("Your answer to this question has" if one else
         "Your answers to these questions have")
        + " reached no track: no directive and no \"no action needed\" "
        "note is recorded.", ""]
    for v, d in late:
        ans = v["answers"][-1]
        lines += [
            f"**Question {v['n']}.** {v['q']}", "",
            f"- Your answer: {_picked(v, ans)} (recorded {ans['ts']} via "
            f"{ans.get('via') or 'unstated'}).",
            f"- State: {QD.describe(d)}.", ""]
    lines += [
        "What settles each one:", "",
        "- a directive that carries the answer: `reflect track send <track> "
        "\"<directive>\" --kind request --question <N>`;",
        "- or, when nobody has to act: `reflect question delivered <N> "
        "--no-action \"<why>\"`.", "",
        "A reflect fork writes these by itself once the dashboard runs the "
        "answer fork runner. If it has not, the dashboard has not been "
        "restarted since that code landed, or its forks failed."]
    summary = ((f"Your answer to question {nums} has" if one else
                f"Your answers to questions {nums} have")
               + " reached no track. Send the directive with --question, "
               "or record that no action is needed.")[:500]
    return subject, summary, "\n".join(lines) + "\n"


def sweep(root=None, now: float | None = None) -> dict:
    """One round: repeat failed steps, then tell the originator about
    answers that stayed undelivered. Never raises."""
    out: dict = {"retried": [], "noticed": [], "undelivered": 0, "errors": []}
    try:
        t = time.time() if now is None else now
        QD.ensure_epoch(root, t)
        data = _load(root)
        retry = dict(data.get("retry") or {})
        before = json.dumps(retry, sort_keys=True)
        open_ns = set()
        for v, d in tracked(root, t):
            n, ans = v["n"], v["answers"][-1]
            age = t - QD.ts_of(ans["ts"])
            failed = [s for s in ans.get("delivered") or []
                      if s.get("id") != QD.STEP_FORK and not s.get("ok")]
            if failed and age < RETRY_FOR_S:
                open_ns.add(str(n))
                r = retry.get(str(n)) or {"count": 0, "next": 0}
                if t >= r["next"] and r["count"] < RETRY_MAX:
                    try:
                        Q.redeliver(n, root=root)
                    except Exception as exc:  # noqa: BLE001
                        out["errors"].append(f"{n}: {type(exc).__name__}: {exc}")
                    retry[str(n)] = {"count": r["count"] + 1,
                                     "next": t + 60 * 2 ** r["count"]}
                    out["retried"].append(n)
        late = []
        for v, d in undelivered(root, t):
            out["undelivered"] += 1
            age = t - QD.ts_of(v["answers"][-1]["ts"])
            if not d["noticed"] and (d["phase"] == "failed"
                                     or age >= NOTICE_AFTER_S):
                late.append((v, d))
        if late:
            from agent.cli.ops.track import send_to_track  # noqa: PLC0415
            subject, summary, body = notice_text(late)
            res = send_to_track(
                "originator", body, tracks_dir=Q._tracks_dir(root),
                sender="originator", kind="report", subject=subject,
                summary=summary, question=False)
            if res.get("ok"):
                msg = Path(res.get("inbox_path") or "").name
                for v, _ in late:
                    QD._add_step(v["n"], {"id": QD.STEP_NOTICE, "ok": True,
                                          "msg": msg}, root)
                    out["noticed"].append(v["n"])
            else:
                out["errors"].append("notice: " + str(
                    res.get("message") or res.get("violations")))
        retry = {k: r for k, r in retry.items() if k in open_ns}
        if json.dumps(retry, sort_keys=True) != before:
            data["retry"] = retry
            _save(data, root)
    except Exception as exc:  # noqa: BLE001
        out["errors"].append(f"{type(exc).__name__}: {exc}")
    return out
