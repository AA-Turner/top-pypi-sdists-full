# @scry.entry
# id: code.plan-release-land-fail-drop~6ef38840
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:plan", "plan", "topic:plan-release", "plan-release", "topic:plan-ledger", "plan-ledger", "scope:substrate", "kind:code", "code"]
# summary: >
#   Landing and release of plan units by code: release_ready (the one place
#   a held unit's followup is moved back to followup/), land_unit (appends
#   `landed`, releases waiters in this plan and in plans that name the unit
#   by a qualified id), fail_unit (appends `failed` with the reason,
#   sends no message, leaves the waiters held), fail_lost_unit (`plan
#   fail`: fail_unit for a unit with no followup left to close), drop_unit (appends
#   `dropped`, closes a held followup, tells a track whose unit had
#   started), and followup_unit / followup_meta, which read the plan and
#   unit a followup declares. Also: release_ready, land_unit, fail_unit,
#   drop_unit, plan land, plan drop, followup close --landed, --failed,
#   waiters released, blocker landed, dispute_resolved on drop or fail.
# rationale: >
#   Entry 0028 left the release of a waiting unit to the receiving track;
#   on 2026-12-24 that left units parked. The ledger now says what landed
#   and code releases what waited on it
#   (design.plan-format-and-dispatch~ca6b5fd3 sections 4.3, 6, 12; unit P5).
# applies: landing a plan unit, releasing a held unit, failing or dropping a plan unit, failing a lost unit with plan fail, closing a plan unit's followup
# seeded_questions:
#   - "How is a held plan unit released when its blocker lands?"
#   - "What does reflect plan land do?"
#   - "Why was my followup close refused with plan_unit_needs_outcome?"
#   - "release_ready conditions"
#   - "How is a lost unit with no followup sent again?"
# @scry.entry.end
"""Landing and release by code (plan design sections 4.3, 6 and 12)."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from agent.lib import plan as P
from agent.lib import plan_ledger as L

TERMINAL = ("sent", "landed", "failed")


class ReleaseError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


def _root(root) -> Path:
    return L._root(root)


def _td(root: Path) -> Path:
    return root / "agent" / "runtime" / "tracks"


def _no(code: str, message: str, **kw) -> dict:
    return {"ok": False, "error": code, "message": message, **kw}


def load(plan_id: str, root=None) -> P.Plan:
    """The parsed plan of a design id, or ReleaseError(plan_unreadable)."""
    path = P.resolve_design(plan_id, _root(root))
    if path is None:
        raise ReleaseError("plan_unreadable",
                           f"no document with the marker id {plan_id}")
    try:
        return P.parse_plan(path)
    except P.PlanParseError as exc:
        raise ReleaseError("plan_unreadable", f"{plan_id}: the plan block "
                           f"does not parse: {exc}") from None


# ── what a followup declares ────────────────────────────────────────────
# The reader lives in plan_ledger so that ``locate`` and this module read
# a file the same way (design 4.2, unit P23).
_blocks = L._blocks
followup_meta = L.followup_meta


def followup_unit(path) -> tuple[str, str] | None:
    """``(plan id, unit id)`` when the followup is a unit's own: its
    frontmatter has both and it is not an addendum to the unit."""
    m = followup_meta(path)
    if m["plan"] and m["unit"] and not m["addendum"]:
        return m["plan"], m["unit"]
    return None


def unit_followups(plan_id: str, uid: str, track: str, root) -> list[dict]:
    """The unit's messages and open followups under every holder of the
    track, addenda included: ``state`` is ``held``, ``active`` or
    ``queued``. ``queued`` covers the track's ``inbox/.routing-hold/``
    and ``inbox/.routing-n0/``. Closed followups are not read."""
    return L.unit_files(plan_id, uid, track, root)


# ── ledger reads ────────────────────────────────────────────────────────
def _last(events: list[dict], uid: str) -> str | None:
    mine = [e["event"] for e in events
            if e.get("unit") == uid and e.get("event") in TERMINAL]
    return mine[-1] if mine else None


def terminal_state(plan_id: str, uid: str, root=None) -> str | None:
    """``landed``, ``failed`` or ``dropped`` when the unit's record is
    closed, else None. A followup of such a unit closes with no flag."""
    events = L.read_events(plan_id, _root(root))
    if any(e.get("event") == "dropped" and e.get("unit") == uid
           for e in events):
        return "dropped"
    last = _last(events, uid)
    return last if last in ("landed", "failed") else None


def not_ready_reasons(plan: P.Plan, uid: str, root, events: list[dict],
                      question_states: dict | None) -> list[str]:
    """Why the ledger and the registry say the unit cannot start (design
    section 6): an empty list means every condition is met."""
    u = plan.unit(uid)
    why: list[str] = []
    for b in u.blocked_by:
        if P.is_qualified(b):
            q = P.split_qualified(b)
            if q is None:
                why.append(f"{b} is not a well-formed qualified id")
            elif _last(L.read_events(q[0], root), q[1]) != "landed":
                why.append(f"{q[1]} of plan {q[0]} has not landed")
            continue
        bu = plan.unit(b)
        if bu is None or bu.dropped:
            continue
        st = _last(events, b)
        if st != "landed":
            why.append(f"{b} has failed" if st == "failed"
                       else f"{b} has not landed")
    for n in u.blocked_by_question:
        st = (question_states or {}).get(int(n)) \
            if question_states is not None else "unreadable registry"
        if st != "answered":
            why.append(f"question {n} is not answered ({st or 'unknown'})")
    for outside in L.unacked(events, uid):
        why.append(f"blocker changed and not acknowledged: {outside} "
                   f"(`reflect plan ack {plan.id} {uid}`)")
    d = L._open_dispute(events, uid)
    if d:
        why.append(f"open dispute {d.get('dispute') or uid} "
                   "(released only by `reflect plan resolve`)")
    return why


def open_blockers(plan: P.Plan, uid: str, root, events: list[dict],
                  question_states: dict | None) -> tuple[list[str], list[int]]:
    """``(blockers not landed, questions not answered)`` of a unit."""
    u = plan.unit(uid)
    units = []
    for b in u.blocked_by:
        if P.is_qualified(b):
            q = P.split_qualified(b)
            if q is None or _last(L.read_events(q[0], root), q[1]) != "landed":
                units.append(b)
        elif plan.unit(b) is not None and not plan.unit(b).dropped \
                and _last(events, b) != "landed":
            units.append(b)
    questions = [int(n) for n in u.blocked_by_question
                 if (question_states or {}).get(int(n)) != "answered"]
    return units, questions


def _followup_waits(f: dict) -> list[str]:
    """What the held followup itself still waits on, beyond the plan: a
    question in its frontmatter, an unticked item for the originator, or
    a hold written by code (``held_reason``)."""
    from agent.cli.ops import followup as fu
    own, why = f["own"], []
    qs = fu.question_numbers(own.get(fu.QUESTIONS_KEY))
    if qs:
        why.append("its followup still waits on question "
                   + ", ".join(str(q) for q in qs))
    if own.get("held_reason"):
        why.append(f"its followup has held_reason: {own['held_reason']}")
    try:
        needs = fu.needs_items(f["path"].read_text(errors="replace"))
    except OSError:
        needs = []
    if needs:
        why.append(f"its followup waits on the originator: {needs[0][:80]}")
    return why


# ── release ─────────────────────────────────────────────────────────────
# ── a track's own hold ──────────────────────────────────────────────────
def _stamp(value) -> str | None:
    """A frontmatter time as the ledger writes one. YAML reads an unquoted
    time as a datetime."""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(value) if value else None


def answered_times(n: int, root) -> list[str]:
    """When the registry recorded the answers of question ``n``."""
    try:
        from agent.lib import questions as Q
        wt = (Path(root) / ".git").is_file()
        res = Q.show(int(n), root=None if wt else root)
        return [str(h["ts"]) for h in res.get("history", [])
                if h.get("ev") == "answered"]
    except Exception:  # noqa: BLE001 - an unreadable registry gives no time
        return []


def ready_since(plan: P.Plan, uid: str, root=None,
                events: list[dict] | None = None) -> str | None:
    """When the unit became ready (design 5.4 step 2): the latest of its
    blockers' ``landed`` events, its questions' answers, its latest
    ``dispute_resolved`` and ``acked``; else its latest ``sent``."""
    root = _root(root)
    if events is None:
        events = L.read_events(plan.id, root)
    u = plan.unit(uid)
    times: list[str] = []
    for b in u.blocked_by:
        q = P.split_qualified(b) if P.is_qualified(b) else None
        of, bid = (L.read_events(q[0], root), q[1]) if q else (events, b)
        times += [e["at"] for e in of
                  if e.get("unit") == bid and e.get("event") == "landed"]
    for n in u.blocked_by_question:
        times += answered_times(n, root)
    mine = [e for e in events if e.get("unit") == uid]
    times += [e["at"] for e in mine
              if e.get("event") in ("dispute_resolved", "acked")]
    if not times:
        times = [e["at"] for e in mine if e.get("event") == "sent"]
    return max(times) if times else None


def is_own_hold(f: dict, since: str | None) -> bool:
    """Whether a held followup is one its track parked after the unit was
    ready: no ``held_reason``, and a ``blocked_at`` at or after ``since``.
    ``reflect followup block`` stamps ``blocked_at`` only on an active
    followup, so a stamp in the second of ``since`` is on a unit already
    released."""
    at = _stamp(f["own"].get("blocked_at"))
    return bool(not f["own"].get("held_reason") and at and since
                and at >= since)


def release_ready(plan, uid: str, root=None, *, reason: str | None = None,
                  question_states: dict | None = None,
                  leave: list | None = None) -> dict:
    """Release the unit's held followup when nothing is left to wait on.
    The only place a held unit is released (design section 6). Returns
    ``{plan, unit, ready, released, reasons, paths, skip}``; ``skip`` is
    true for a unit that has no followup to release (gate, dropped,
    landed, failed). ``leave`` names followups to leave as they are (the
    sweep passes a track's own holds)."""
    root = _root(root)
    if isinstance(plan, str):
        plan = load(plan, root)
    out = {"plan": plan.id, "unit": uid, "ready": False, "released": False,
           "reasons": [], "paths": [], "skip": False, "held_followups": 0}
    u = plan.unit(uid)
    events = L.read_events(plan.id, root)
    skip = ("not in the plan" if u is None else "dropped" if u.dropped
            else "a gate" if u.is_gate else
            _last(events, uid) if _last(events, uid) in ("landed", "failed")
            else None)
    if skip:
        out.update(skip=True, reasons=[f"{uid} is {skip}"])
        return out
    if question_states is None and u.blocked_by_question:
        question_states = P.load_question_states(root)
    why = not_ready_reasons(plan, uid, root, events, question_states)
    left = {Path(x) for x in leave or []}
    held = [f for f in unit_followups(plan.id, uid, u.track, root)
            if f["state"] == "held" and f["path"] not in left]
    out["held_followups"] = len(held)
    for f in held:
        why += [w for w in _followup_waits(f) if w not in why]
    if why:
        out["reasons"] = why
        return out
    out["ready"] = True
    from agent.cli.ops import followup as fu
    cond = reason or "every blocker has landed and every question is answered"
    for f in held:
        rel = fu.release(
            f["path"], track=u.track, instance=f["instance"],
            condition=f"plan {plan.id} unit {uid}: {cond}",
            evidence="release_ready read the plan ledger and the question "
                     "registry", tracks_dir=_td(root))
        if rel.get("ok"):
            out["paths"].append(rel["path"])
        else:
            out["reasons"].append(str(rel.get("message")))
    if out["paths"]:
        out["released"] = True
        L.append_event(plan.id, {"event": "released", "unit": uid,
                                 "reason": cond}, root=root)
    return out


def release_waiters(plan: P.Plan, uid: str, root, reason: str
                    ) -> tuple[list[dict], list[dict]]:
    """Call release_ready for each unit that waits on ``uid``, in this
    plan and in each accepted plan that names it by a qualified id.
    Returns ``(released, not ready)``; a row that is not ready says with
    ``held_followup`` whether the waiter has a held followup, since a
    waiter whose followup is active, queued or closed is not held."""
    targets = [(plan, w) for w in P.waiters(plan, uid)]
    for other, ids in P.dependents(plan.id, uid, root):
        if L.is_accepted(other.id, root):
            targets += [(other, w) for w in ids]
    states = P.load_question_states(root) if any(
        pl.unit(w).blocked_by_question for pl, w in targets) else None
    released, held = [], []
    for pl, w in targets:
        r = release_ready(pl, w, root, reason=reason, question_states=states)
        row = {"plan": pl.id, "plan_title": pl.title, "unit": w}
        if r["released"]:
            released.append({**row, "paths": r["paths"]})
        elif not r["skip"] and r["reasons"]:
            held.append({**row, "reasons": r["reasons"],
                         "held_followup": r["held_followups"] > 0})
    return released, held


def waiter_labels(plan: P.Plan, uid: str, root) -> list[str]:
    """The units still waiting on ``uid``, with their plans when they are
    in another one (design 12.1, failure across plans)."""
    out = [f"{w} of this plan" for w in P.waiters(plan, uid)]
    for other, ids in P.dependents(plan.id, uid, root):
        if L.is_accepted(other.id, root):
            out += [f"{w} of plan {other.title} ({other.id})" for w in ids]
    return out


def now_stamp() -> str:
    return datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def wake_id() -> str | None:
    return (os.environ.get("REFLECT_WAKE_ID") or "").strip() or None


# ── outcomes: landed, failed, dropped ───────────────────────────────────
def _open(plan_id: str, uid: str, root: Path):
    """``(plan, unit, events)`` or a refusal dict."""
    try:
        plan = load(plan_id, root)
    except ReleaseError as exc:
        return _no(exc.code, str(exc))
    u = plan.unit(uid)
    if u is None:
        return _no("unknown_unit", f"{uid} is not a unit of {plan_id}")
    return plan, u, L.read_events(plan.id, root)


def _close_dispute(plan_id: str, events: list[dict], uid: str, as_: str,
                   note: str, root: Path) -> None:
    """A unit dropped or failed while disputed closes the dispute first
    (design 5.6.6)."""
    d = L._open_dispute(events, uid)
    if d:
        L.append_event(plan_id, {
            "event": "dispute_resolved", "unit": uid,
            "dispute": d.get("dispute"), "as": as_, "note": note}, root=root)


def land_unit(plan_id: str, uid: str, root=None, *,
              commit: str | None = None) -> dict:
    """Append ``landed`` for a unit or gate and release what waited on it.
    A unit that already has ``landed`` gets nothing written. The unit's
    followup may be open, held or already closed."""
    root = _root(root)
    got = _open(plan_id, uid, root)
    if isinstance(got, dict):
        return got
    plan, u, events = got
    base = {"ok": True, "plan": plan.id, "unit": uid, "released": [],
            "held": []}
    if u.dropped:
        return _no("unit_dropped", f"{uid} is dropped in the plan block")
    if not any(e.get("event") == "accepted" for e in events):
        return _no("not_accepted", f"{plan.id} is not accepted; nothing "
                   "of a draft plan lands")
    last = _last(events, uid)
    if last == "landed":
        return {**base, "wrote": False,
                "message": f"{uid} already landed; nothing written"}
    if not u.is_gate and last is None:
        return _no("unit_not_sent", f"{uid} has no `sent` event; a unit "
                   "that was never sent cannot land (`reflect plan dispatch "
                   f"{plan.id}` sends it)")
    ev = {"event": "landed", "unit": uid, "wake": wake_id()}
    if commit:
        ev["commit"] = commit
    L.append_event(plan.id, ev, root=root)
    released, held = release_waiters(plan, uid, root, f"{uid} landed")
    return {**base, "wrote": True, "released": released, "held": held}


def fail_unit(plan_id: str, uid: str, reason: str, root=None) -> dict:
    """Append ``failed`` with the reason and leave the waiters held
    (design 12). Sends nothing; ``waiters`` in the result names the units
    that still wait, for the caller to print."""
    root = _root(root)
    reason = " ".join((reason or "").split())
    if not reason:
        return _no("argument", "--failed needs a reason")
    got = _open(plan_id, uid, root)
    if isinstance(got, dict):
        return got
    plan, u, events = got
    last = _last(events, uid)
    if u.dropped or u.is_gate:
        return _no("unit_cannot_fail", f"{uid} is "
                   f"{'dropped' if u.dropped else 'a gate'}")
    if last == "landed":
        return _no("already_landed", f"{uid} has landed")
    if last is None:
        return _no("unit_not_sent", f"{uid} has no `sent` event")
    base = {"ok": True, "plan": plan.id, "unit": uid}
    if last == "failed":
        return {**base, "wrote": False, "waiters": [],
                "message": f"{uid} already failed; nothing written"}
    _close_dispute(plan.id, events, uid, "failed", reason, root)
    L.append_event(plan.id, {"event": "failed", "unit": uid,
                             "reason": reason}, root=root)
    # No message is sent here: the sweep's alarm is the one message a
    # failure sends (design 5.4 step 3), so a wake that dies after this
    # append still has its failure told.
    return {**base, "wrote": True, "waiters": waiter_labels(plan, uid, root)}


# The states in which a track still holds a message or a followup of the
# unit, or a dispute holds it.
_HAS_FILES = ("queued", "ready", "running", "held")


def fail_lost_unit(plan_id: str, uid: str, reason: str, root=None) -> dict:
    """`reflect plan fail`: ``fail_unit`` for a unit that no followup can be
    closed for (design 5.4 step 3, unit P29). Refused with
    ``unit_has_files`` while the unit has files. The state is read twice,
    as the ``not_found`` alarm does: one reading can miss a file that the
    dispatcher is moving."""
    root = _root(root)
    if not (reason or "").strip():
        return _no("argument", "plan fail needs a reason (--reason)")
    got = _open(plan_id, uid, root)
    if isinstance(got, dict):
        return got
    plan = got[0]
    for _reading in range(2):
        state = L.unit_state(plan, uid, root)
        if state in _HAS_FILES:
            return _no(
                "unit_has_files", f"{uid} is {state}, so `plan fail` wrote "
                "nothing. The track holding the unit closes its followup "
                'with `reflect followup close <name> --failed "<why>"`.',
                state=state)
    return fail_unit(plan.id, uid, reason, root)


def _close_held(path: Path, reason: str) -> Path:
    from agent.cli.ops import followup as fu
    text = path.read_text(encoding="utf-8", errors="replace")
    sep = "" if text.endswith("\n\n") else "\n" if text.endswith("\n") \
        else "\n\n"
    path.write_text(text + sep + f"## Dropped {now_stamp()}\n"
                    f"by: {fu._caller_label()}\nreason: {reason}\n"
                    "The unit was dropped from its plan before it started; "
                    "there is nothing to do.\n", encoding="utf-8")
    fu._stamp_closed_at(path)
    dst = path.parent.parent / ".completed" / path.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    path.rename(dst)
    return dst


def drop_unit(plan_id: str, uid: str, root=None) -> dict:
    """Record a unit the block marks ``dropped:``: append ``dropped``,
    close a held followup with the reason, tell the track when the unit's
    message is unread or its followup is open, and release waiters that
    now have nothing else to wait on (design 12)."""
    root = _root(root)
    got = _open(plan_id, uid, root)
    if isinstance(got, dict):
        return got
    plan, u, events = got
    if not u.dropped:
        return _no("not_marked_dropped", f"{uid} is not dropped in the "
                   f"plan block. Write `dropped: <reason>` on the unit in "
                   f"{plan.path}, commit the design, then run this again")
    base = {"ok": True, "plan": plan.id, "unit": uid, "closed": [],
            "told": None, "released": [], "held": []}
    if any(e.get("event") == "dropped" and e.get("unit") == uid
           for e in events):
        return {**base, "wrote": False,
                "message": f"{uid} is already recorded as dropped"}
    reason = " ".join(str(u.dropped).split())
    _close_dispute(plan.id, events, uid, "dropped", reason, root)
    L.append_event(plan.id, {"event": "dropped", "unit": uid,
                             "reason": reason}, root=root)
    started = False
    for f in unit_followups(plan.id, uid, u.track, root) if u.track else []:
        if f["state"] == "held":
            base["closed"].append(str(_close_held(f["path"], reason)))
        elif not f["addendum"]:
            started = True
    # The reply goes to the unit's current message: its first, or its
    # latest retry's (design 12, `plan_ledger.current_message`).
    first = (L.current_message(plan, uid, root, events=events)
             or {}).get("msg_id")
    if started and first:
        from agent.cli.ops.track import send_to_track
        body = (f"Unit {uid} ({u.title}) of the plan \"{plan.title}\" "
                f"({plan.id}) was dropped from the plan. Reason: {reason}"
                "\n\nStop work on it and land nothing more for it. If part "
                "of it is on main or in a worktree, say what and where in "
                "your report to the originator. Then close its followup "
                "with `reflect followup close <name>`; a dropped unit "
                "needs no `--landed` or `--failed`.")
        res = send_to_track(
            u.track, body, tracks_dir=_td(root), sender=L._actor(),
            kind="decision", in_reply_to=first,
            subject=f"{plan.title} {uid}: dropped from the plan"[:120],
            summary=f"{uid} of {plan.title} was dropped: {reason}"[:400])
        if res.get("ok"):
            base["told"] = u.track
        else:
            base["message"] = ("dropped is recorded; the message to "
                               f"{u.track} was refused: "
                               f"{res.get('violations') or res.get('message')}")
    released, held = release_waiters(plan, uid, root, f"{uid} dropped")
    return {**base, "wrote": True, "released": released, "held": held}
