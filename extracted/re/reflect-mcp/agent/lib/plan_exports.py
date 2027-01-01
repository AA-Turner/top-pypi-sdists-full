# @scry.entry
# id: code.plan-exports~ee4a9bf5
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:plan", "plan", "topic:exported-units", "exported-units", "topic:plan-ledger", "plan-ledger", "scope:substrate", "kind:code", "code"]
# summary: >
#   Exported units of a plan: `reflect plan export` writes the export record
#   (the delivers text a unit of another plan is written against), `plan
#   revise-export` changes it with a reason, holds the dependent units that
#   have not started (their Plan position block is rewritten in place),
#   sends started ones an addendum and tells the dependent plan's owner, and
#   `plan ack` releases a held unit. The sweep's step 5 calls finish() for a
#   revise-export cut off after its first step. Also: export means
#   finalized, question 842 kd, export_revised, blocker_changed, acked,
#   revision_told, held_reason blocker_changed, cross-plan contract change.
# rationale: >
#   The originator answered question 842 with `kd`: an exported unit is
#   finalized by its owner's act, and changes only through one command
#   (design.plan-format-and-dispatch~ca6b5fd3 section 12.1, unit P16).
# applies: changing what an exported unit delivers, acknowledging a changed blocker, finding why a unit is held with blocker changed
# seeded_questions:
#   - "How do I export a plan unit?"
#   - "What does reflect plan revise-export do?"
#   - "Why is my unit held (blocker changed)?"
#   - "reflect plan ack"
# @scry.entry.end
"""Exported units, change rules and `plan ack` (design section 12.1)."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from agent.lib import plan as P
from agent.lib import plan_dispatch as D
from agent.lib import plan_git as G
from agent.lib import plan_ledger as L
from agent.lib import plan_release as R
from agent.lib import plan_send as S

REASON_MAX = 300
HELD_REASON = "blocker_changed"


def _no(code: str, message: str) -> dict:
    return {"ok": False, "error": code, "message": message}


def _open(design_id: str, uid: str, root: Path):
    """``(plan, unit)`` or a refusal. The block is parsed, not checked: an
    edited export fails the check, and these commands are the way out."""
    path = P.resolve_design(design_id, root)
    if path is None:
        return _no("plan_unreadable",
                   f"no document with the marker id {design_id}")
    try:
        plan = P.parse_plan(path)
    except P.PlanParseError as exc:
        return _no("plan_unreadable", f"the plan block does not parse: {exc}")
    u = plan.unit(uid)
    if u is None:
        return _no("unknown_unit", f"{uid} is not a unit of {plan.id}")
    return plan, u


def _not_allowed(plan: P.Plan) -> dict | None:
    """The plan's owner, the control session or the originator."""
    who = D._sender(None)
    if who in (plan.owner, "originator"):
        return None
    return _no("not_owner", f"{who} is not the owner of {plan.id}; only "
               f"{plan.owner}, the control session or the originator runs "
               "this. Nothing was written")


def _pin(plan: P.Plan, root: Path):
    try:
        return G.find_pin(root, plan.path)
    except G.PinError as exc:
        return _no("design_not_committed",
                   f"{exc}. Nothing was written")


def export_unit(design_id: str, uid: str, root=None,
                wait_s: float | None = D.DISPATCH_WAIT_S) -> dict:
    """``reflect plan export``: record what the unit delivers. Works on a
    draft plan. A second run writes nothing."""
    root = L._root(root)
    got = _open(design_id, uid, root)
    if isinstance(got, dict):
        return got
    plan, u = got
    refused = _not_allowed(plan)
    if refused:
        return refused
    text = (u.delivers or "").strip()
    if u.dropped or not u.exported or not text:
        return _no("not_exportable", f"{uid} needs `exported: true` and a "
                   "`delivers:` text, and must not be dropped")
    pin = _pin(plan, root)
    if "error" in pin:
        return pin
    base = {"ok": True, "plan": plan.id, "unit": uid, "delivers": text}
    try:
        with D.dispatch_lock(plan.id, root, wait_s):
            rec = L.export_records(L.read_events(plan.id, root)).get(uid)
            if rec and rec.get("delivers") == text:
                return {**base, "wrote": False,
                        "message": f"{uid} is already exported with this "
                        "text; nothing written"}
            if rec:
                return _no("export_edited", f"{uid} was exported as "
                           f"{rec.get('delivers')!r}; change it with `reflect "
                           f"plan revise-export {plan.id} {uid} --reason "
                           "\"<why>\"`")
            L.append_event(plan.id, {
                "event": "exported", "unit": uid, "delivers": text,
                "delivers_hash": L.delivers_hash(text),
                "design_commit": pin["design_commit"]}, root=root)
    except D.DispatchBusy as exc:
        return _no("dispatch_busy", f"{exc}. Nothing was written")
    return {**base, "wrote": True, "message": f"{uid} is exported"}


def revise_export(design_id: str, uid: str, reason: str, root=None,
                  wait_s: float | None = D.DISPATCH_WAIT_S) -> dict:
    """``reflect plan revise-export``: the one way to change what an
    exported unit delivers (the five steps of design 12.1)."""
    root = L._root(root)
    got = _open(design_id, uid, root)
    if isinstance(got, dict):
        return got
    plan, u = got
    refused = _not_allowed(plan)
    if refused:
        return refused
    reason = " ".join((reason or "").split())
    if not reason or len(reason) > REASON_MAX:
        return _no("argument", "revise-export needs --reason, at most "
                   f"{REASON_MAX} characters")
    text = (u.delivers or "").strip()
    try:
        with D.dispatch_lock(plan.id, root, wait_s):    # step 1
            rec = L.export_records(L.read_events(plan.id, root)).get(uid)
            if rec is None:
                return _no("not_exported", f"{uid} has no export record; "
                           f"`reflect plan export {plan.id} {uid}` writes one")
            if not text or text == rec.get("delivers"):
                return _no("nothing_to_revise", f"the delivers text of {uid} "
                           "is the one already exported" if text else
                           f"{uid} has no delivers text")
            pin = _pin(plan, root)
            if "error" in pin:
                return pin
            new = L.append_event(plan.id, {
                "event": "export_revised", "unit": uid, "delivers": text,
                "delivers_hash": L.delivers_hash(text),
                "previous_hash": rec.get("delivers_hash"), "reason": reason,
                "design_commit": pin["design_commit"]}, root=root)
    except D.DispatchBusy as exc:
        return _no("dispatch_busy", f"{exc}. Nothing was written")
    out = {"ok": True, "plan": plan.id, "unit": uid, "touched": [],
           "left": [], "errors": []}
    for other, _ids in P.dependents(plan.id, uid, root):    # steps 2 to 5
        if not L.is_accepted(other.id, root):
            continue
        try:
            with D.dispatch_lock(other.id, root, wait_s):
                _apply(other, plan, uid, new, root, out)
        except D.DispatchBusy:
            out["left"].append(other.id)
    out["message"] = (
        f"{uid} now delivers: {text}. "
        + (f"Touched: {', '.join(out['touched'])}. " if out["touched"]
           else "No unit of another plan was touched. ")
        + (f"Left to the sweep, its dispatch lock was held: "
           f"{', '.join(out['left'])}." if out["left"] else "")).strip()
    return out


def finish(plan: P.Plan, root) -> list[str]:
    """The sweep's step 5 for one dependent plan: do what a `revise-export`
    left undone. With the plan's dispatch lock held, the next tick does."""
    todo = []
    for u in P.live_units(plan):
        for doc, ouid in P.outside_blockers(plan, u.id):
            rec = L.export_records(L.read_events(doc, root)).get(ouid)
            if rec and rec.get("event") == "export_revised" \
                    and (doc, ouid, rec) not in todo:
                todo.append((doc, ouid, rec))
    if not todo or not L.is_accepted(plan.id, root):
        return []
    out = {"touched": [], "errors": []}
    resolver = P.make_resolver(root)
    try:
        with D.dispatch_lock(plan.id, root, 0):
            for doc, ouid, rec in todo:
                try:
                    source = resolver(doc)
                except P.PlanLookupError:
                    continue
                _apply(plan, source, ouid, rec, root, out)
    except D.DispatchBusy:
        return []
    if out["errors"]:
        raise RuntimeError("; ".join(out["errors"]))
    return out["touched"]


# ── steps 2 to 5 for one dependent plan ─────────────────────────────────
def _known_hash(events: list[dict], uid: str, ref: str) -> str | None:
    """The hash of the outside text the unit last heard of."""
    known = None
    for e in events:
        if e.get("unit") != uid:
            continue
        if e.get("event") == "sent" and ref in (e.get("outside") or {}):
            known = e["outside"][ref]
        elif e.get("event") == "blocker_changed" and e.get("outside") == ref:
            known = e.get("delivers_hash")
    return known


def _started(plan: P.Plan, u: P.Unit, root: Path, events: list[dict]) -> bool:
    """Whether a held unit has started: every held followup of its own is
    one its track parked, so a wake read it. A followup held by code and
    never released has not."""
    held = [f for f in L.unit_files(plan.id, u.id, u.track, root)
            if f["state"] == "held" and not f["addendum"]]
    since = R.ready_since(plan, u.id, root, events)
    return bool(held) and all(R.is_own_hold(f, since) for f in held)


def _apply(plan: P.Plan, source: P.Plan, ouid: str, rec: dict, root: Path,
           out: dict) -> None:
    """The caller holds ``plan``'s dispatch lock. Each step looks for its
    own trace first, so running this twice does each thing once."""
    ref, rev = f"{source.id}#{ouid}", rec["at"]
    events = L.read_events(plan.id, root)
    for u in P.live_units(plan):                        # step 2
        if (source.id, ouid) not in P.outside_blockers(plan, u.id):
            continue
        last = R._last(events, u.id)
        if last is None or R.terminal_state(plan.id, u.id, root) == "dropped":
            continue
        if _known_hash(events, u.id, ref) == rec["delivers_hash"]:
            continue
        state, why = L._state_and_reason(plan, u.id, root)
        held = last == "failed" or state == "queued" or (
            state == "held" and why != "disagreement"
            and not _started(plan, u, root, events))
        L.append_event(plan.id, {
            "event": "blocker_changed", "unit": u.id, "outside": ref,
            "delivers_hash": rec["delivers_hash"], "revision": rev,
            "held": held}, root=root)
        out["touched"].append(f"{plan.id}#{u.id}")
    events = L.read_events(plan.id, root)
    mine = [e for e in events if e.get("event") == "blocker_changed"
            and e.get("revision") == rev and e.get("outside") == ref
            and e.get("delivers_hash") == rec["delivers_hash"]]
    if not mine:
        return
    refused: dict[str, str] = {}    # unit -> why its addendum was not sent
    for e in mine:                                      # steps 3 and 4
        uid = e["unit"]
        u = plan.unit(uid)
        if u is None or u.dropped:
            continue
        if e.get("held"):
            if ref not in L.unacked(events, uid):
                continue
            if not _hold(plan, uid, root, events):
                continue
        if any(x.get("event") == "addendum" and x.get("unit") == uid
               and x.get("revision") == rev for x in events):
            continue
        if R._last(events, uid) == "failed":
            continue
        why = _addendum(plan, uid, source, ouid, rec, root, out)
        if why:
            refused[uid] = why
    _tell_owner(plan, source, ouid, rec, mine, refused, root, out)  # step 5


def _hold(plan: P.Plan, uid: str, root: Path, events: list[dict]) -> bool:
    """Step 3: rewrite the Plan position block of the unit's message or
    followup and hold it. Returns True when the unit turns out to have
    started (its message was read since), so it gets an addendum."""
    from agent.cli.ops import followup as fu
    from agent.lib import plan_hold
    u = plan.unit(uid)
    sent = L.current_message(plan, uid, root, events=events) or {}
    pin = {k: sent.get(k) for k in ("design_commit", "design_path")}
    block = S.build_position(plan, uid, root,
                             pin=pin if all(pin.values()) else None)
    files = [f for f in L.unit_files(plan.id, uid, u.track, root)
             if not f["addendum"]]
    for f in files:
        path = f["path"]
        if f["state"] == "active":
            continue
        _rewrite_position(path, block)
        if f["state"] == "queued":
            home = path.parent.parent
            if path.parent.name != "inbox":     # a routing folder
                home = home.parent
            consumed = home / "inbox" / ".consumed" / path.name
            consumed.parent.mkdir(parents=True, exist_ok=True)
            try:
                path.rename(consumed)
            except FileNotFoundError:           # a boot took it just now
                return True
            states = P.load_question_states(root) \
                if u.blocked_by_question else None
            units, questions = R.open_blockers(
                plan, uid, root, L.read_events(plan.id, root), states)
            wait = {"units": units, "questions": questions}
            path = plan_hold.write_followup(home, consumed, wait)
            fu._write_frontmatter_field(
                path, "blocked_at", datetime.now(timezone.utc).strftime(
                    "%Y-%m-%dT%H:%M:%SZ"))
            if not wait["units"]:
                fu._write_frontmatter_field(path, "waiting_on", [plan.owner])
        if not L.followup_meta(path)["own"].get("held_reason"):
            fu._write_frontmatter_field(path, "held_reason", HELD_REASON)
    return bool(files) and all(f["state"] == "active" for f in files)


def _rewrite_position(path: Path, block: str) -> None:
    text = path.read_text(encoding="utf-8", errors="replace")
    i = text.find(S.POSITION_HEAD)
    if i < 0:
        return
    j = text.find("\n## ", i + len(S.POSITION_HEAD))
    new = text[:i] + block.rstrip("\n") + "\n" + (text[j:] if j >= 0 else "")
    if new != text:
        path.write_text(new, encoding="utf-8")


def _addendum(plan: P.Plan, uid: str, source: P.Plan, ouid: str, rec: dict,
              root: Path, out: dict) -> str | None:
    """Step 4: a unit that has started or landed is told, and not held.
    Returns why the send path refused the addendum, or None."""
    cur = L.current_message(plan, uid, root) or {}
    body = (f"{ouid} of plan \"{source.title}\" ({source.id}) changed what "
            f"it delivers: {rec['delivers']}\n\nReason: {rec['reason']}\n\n"
            "Your unit was sent against the earlier text. Nothing of yours "
            "is held.\n")
    try:
        D.deliver_unit(
            D._td(root), plan, uid, [], D._sender(None), addendum=True,
            addendum_to=cur.get("msg_id") or None, text=body,
            subject=f"{ouid} of {source.title} changed",
            unit_hash=S._recorded_hash(plan.id, uid, root),
            revision=rec["at"])
    except RuntimeError as exc:
        out["errors"].append(f"{plan.id}: addendum to {exc}")
        return " ".join(str(exc).split()).removeprefix(f"{uid}: ")
    return None


def _previous_text(source: P.Plan, ouid: str, rec: dict, root: Path) -> str:
    for e in reversed(L.read_events(source.id, root)):
        if e.get("unit") == ouid and e.get("delivers") \
                and e.get("delivers_hash") == rec.get("previous_hash"):
            return e["delivers"]
    return "(not recorded)"


def _tell_owner(plan: P.Plan, source: P.Plan, ouid: str, rec: dict,
                mine: list[dict], refused: dict[str, str], root: Path,
                out: dict) -> None:
    """Step 5: one message to the dependent plan's owner for the revision."""
    ref, rev = f"{source.id}#{ouid}", rec["at"]
    if any(e.get("event") == "revision_told" and e.get("revision") == rev
           and e.get("outside") == ref
           and e.get("delivers_hash") == rec["delivers_hash"]
           for e in L.read_events(plan.id, root)):
        return
    from agent.cli.ops.track import send_to_track
    to = plan.owner if P.load_tracks(root).get(plan.owner) == "ok" \
        else "originator"
    lines = [f"{ouid} of plan \"{source.title}\" ({source.id}), which plan "
             f"\"{plan.title}\" ({plan.id}) waits on, changed what it "
             f"delivers. Reason: {rec['reason']}",
             f"Before: {_previous_text(source, ouid, rec, root)}",
             f"Now: {rec['delivers']}"]
    for e in mine:
        uid = e["unit"]
        if e.get("held"):
            lines.append(f"{uid} had not started and is held. When it should "
                         "go ahead against the new text, run `reflect plan "
                         f"ack {plan.id} {uid}`.")
        elif uid in refused:
            lines.append(f"{uid} had started and is not held. Its addendum "
                         f"could not be sent: {refused[uid].rstrip('.')}. "
                         "The sweep sends it when it can.")
        else:
            lines.append(f"{uid} had started and is not held; its track has "
                         "an addendum with the new text.")
    units = ", ".join(e["unit"] for e in mine)
    res = send_to_track(
        to, "\n\n".join(lines), tracks_dir=D._td(root), sender=D._sender(None),
        kind="report" if to == "originator" else "request",
        subject=f"{plan.title}: blocker {ouid} changed, {units}"[:120],
        summary=f"{ouid} of {source.title} changed: {rec['reason']}"[:400])
    if not res.get("ok"):
        out["errors"].append(f"{plan.id}: message to {to} refused: "
                             f"{res.get('violations') or res.get('message')}")
        return
    L.append_event(plan.id, {
        "event": "revision_told", "outside": ref, "revision": rev,
        "delivers_hash": rec["delivers_hash"], "to": to,
        "units": [e["unit"] for e in mine]}, root=root)


# ── the dependent plan's answer ─────────────────────────────────────────
def ack(design_id: str, uid: str, root=None,
        wait_s: float | None = D.DISPATCH_WAIT_S) -> dict:
    """``reflect plan ack``: the unit is still needed as the outside unit
    now stands. The one place an answer to a changed blocker is taken
    (question 843 may add answers here). One call answers the earliest open
    change."""
    root = L._root(root)
    got = _open(design_id, uid, root)
    if isinstance(got, dict):
        return got
    plan, u = got
    refused = _not_allowed(plan)
    if refused:
        return refused
    try:
        with D.dispatch_lock(plan.id, root, wait_s):
            open_ = L.unacked(L.read_events(plan.id, root), uid)
            if not open_:
                return _no("nothing_to_ack", f"{uid} has no changed blocker "
                           "to acknowledge")
            L.append_event(plan.id, {"event": "acked", "unit": uid,
                                     "outside": open_[0]}, root=root)
            out = {"ok": True, "plan": plan.id, "unit": uid,
                   "outside": open_[0], "open": open_[1:], "released": False,
                   "reasons": []}
            if open_[1:]:
                out["reasons"] = [f"{open_[1]} also changed; run it again"]
            else:
                _release(plan, u, root, out)
    except D.DispatchBusy as exc:
        return _no("dispatch_busy", f"{exc}. Nothing was written")
    return out


def _release(plan: P.Plan, u: P.Unit, root: Path, out: dict) -> None:
    from agent.cli.ops import followup as fu
    for f in L.unit_files(plan.id, u.id, u.track, root):
        if f["state"] == "held" \
                and f["own"].get("held_reason") == HELD_REASON:
            text = f["path"].read_text(encoding="utf-8", errors="replace")
            f["path"].write_text(
                fu._drop_frontmatter_keys(text, ("held_reason",))[0],
                encoding="utf-8")
    res = R.release_ready(plan, u.id, root,
                          reason="the changed blocker was acknowledged")
    out["released"], out["reasons"] = res["released"], res["reasons"]
