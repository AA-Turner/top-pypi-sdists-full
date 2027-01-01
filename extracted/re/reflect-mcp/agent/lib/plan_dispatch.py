# @scry.entry
# id: code.plan-accept-dispatch-sweep~487eed61
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:plan", "plan", "topic:dispatch", "dispatch", "topic:dependent-directives", "dependent-directives", "scope:substrate", "kind:code", "code"]
# summary: >
#   `reflect plan accept`, `reflect plan dispatch`, `reflect plan
#   addendum` and `reflect plan retry` (a failed unit is sent again as a
#   fresh request with retry_of): check the plan, build every unit's directive, run the send
#   check on each against the batch, record `accepted`, then send the whole
#   plan in layer order. The sweep retries an accepted plan with unsent
#   units each dispatcher tick, lands auto gates, and raises one alarm per
#   cause: a plan accepted over 15 minutes ago with an unsent unit or a
#   failed unit with waiters, a unit that has waited 24 hours on a draft
#   plan, a dispute open 60 minutes with no escalation, and a sent unit
#   whose own files are found nowhere for 15 minutes (cause not_found,
#   written whenever the set of such units changes, told only when a unit
#   is new to it). Also: send
#   whole dependency tree, mass dispatch, plan accept, plan dispatch, plan
#   sweep, plan alarm, deliver_unit, addendum for a changed edge, text
#   addendum, stale_text, draft_blocker alarm, dispute alarm. One dispatch
#   of a plan at a time: dispatch_lock on <design-id>.jsonl.dispatch.lock,
#   held by accept, dispatch, the sweep's retry and addendum; dispatch_busy
#   after a 30 second wait; the sweep skips a plan whose lock is held,
#   except that a lock a live process has held for more than 15 minutes
#   gets the send alarm with the holder's process id; a holder empties its
#   record in the lock file before it lets the lock go. Also: lock held too
#   long, _held_too_long, _holder_record, kill the holder,
#   dispatch lock, DispatchBusy, double send, sent twice, skipped,
#   not_found alarm, _alarm_not_found, sent_at, found nowhere, followup
#   closed with no outcome, closed_followups, plan retry, failed unit
#   sent again, retry_of, unit_not_failed.
# rationale: >
#   Accepting a plan sends it, so there is no state where a plan is accepted
#   and its units wait for someone to remember (design build unit P4).
# applies: sending a plan to tracks, retrying a plan send, raising a plan alarm
# seeded_questions:
#   - "How is a whole plan sent at once?"
#   - "What does the plan sweep do?"
# @scry.entry.end
"""Accept, dispatch and sweep (plan design sections 5, 12)."""
from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from agent.lib import plan as P
from agent.lib import plan_git as G
from agent.lib import plan_ledger as L
from agent.lib import plan_send as S

ALARM_AFTER_MIN = 15
DISPUTE_ALARM_MIN = L.DISPUTE_STALL_MINUTES
DRAFT_ALARM_HOURS = 24
EDGE_SUBJECT = "plan edges changed"
DISPATCH_WAIT_S = 30.0


def _root(root) -> Path:
    if root is not None:
        return Path(root)
    from agent.lib.root import resolve_project_root
    return resolve_project_root()


def _td(root: Path) -> Path:
    return root / "agent" / "runtime" / "tracks"


def _refuse(message: str, **kw) -> dict:
    return {"ok": False, "message": message, "sent": [], **kw}


# ── one dispatch of a plan at a time (design 5.2, unit P22) ─────────────
class DispatchBusy(Exception):
    """Another dispatch of the plan held its dispatch lock for the whole
    wait."""


def dispatch_lock_path(plan_id: str, root=None) -> Path:
    """``<design-id>.jsonl.dispatch.lock``, beside the ledger. It is not
    the ledger's append lock (``<design-id>.jsonl.lock``): ``append_event``
    takes that one inside a dispatch, and one file for both would wait on
    itself."""
    return Path(str(L.ledger_path(plan_id, root)) + ".dispatch.lock")


def _holder_record(path: Path) -> dict | None:
    """The record in the lock file: ``pid``, ``by`` and ``at`` of the
    process that wrote it. None for an empty file or one that does not
    parse. A holder empties the file before it lets the lock go, so a
    record is the present holder's, or one a killed holder left."""
    try:
        h = json.loads(path.read_text(encoding="utf-8"))
        return {"pid": int(h["pid"]), "by": str(h["by"]), "at": str(h["at"])}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _holder(path: Path) -> str:
    """Who wrote the lock file last, for the ``dispatch_busy`` message."""
    h = _holder_record(path)
    if h is None:
        return "another process"
    return f"process {h['pid']} ({h['by']}), since {h['at']}"


# @scry.bind lock-held-too-long~663c4658 design.plan-format-and-dispatch~ca6b5fd3#5.2 a dispatch lock a live process holds for more than 15 minutes raises the send alarm (unit P25)
def _held_too_long(plan_id: str, root: Path, now: datetime) -> bool:
    """Whether the plan's dispatch lock, found held, has been held too
    long (design 5.2): the record parses, its ``at`` is more than
    ``ALARM_AFTER_MIN`` minutes before ``now``, and its process is alive.
    An empty record is the present holder's first instant; a record whose
    process has ended was left by a killed holder. Neither is too long."""
    h = _holder_record(dispatch_lock_path(plan_id, root))
    at = L._parse_at(h["at"]) if h else None
    if at is None or (now - at).total_seconds() / 60 <= ALARM_AFTER_MIN:
        return False
    if h["pid"] <= 0:
        return False
    try:
        os.kill(h["pid"], 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True     # it exists; this user may not signal it
    except (OSError, OverflowError):
        return False
    return True


_BUSY_TAIL = (". Nothing was sent or written. Run the command again; it "
              "sends what is still unsent")
_BUSY_HOLDER = re.compile(
    r"process (\d+) \((.*)\), since (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)$")


@contextlib.contextmanager
def dispatch_lock(plan_id: str, root=None,
                  wait_s: float | None = DISPATCH_WAIT_S):
    """Hold the plan's dispatch lock. Every command that reads the plan's
    sent units and then sends (accept, dispatch, the sweep's retry,
    addendum) holds it from before that read until after its last send is
    recorded, so two of them at once cannot both send a unit. Waits up to
    ``wait_s`` seconds (0 or None: one try) and then raises
    ``DispatchBusy``. A second open of the file conflicts with the first in
    the same process too, so code that holds the lock calls the inner
    functions (``_run_locked``, ``_addendum``), never the commands."""
    path = dispatch_lock_path(plan_id, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(path), os.O_RDWR | os.O_CREAT, 0o644)
    try:
        deadline = time.monotonic() + max(0.0, float(wait_s or 0))
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise DispatchBusy(
                        f"a dispatch of {plan_id} is running: "
                        f"{_holder(path)}") from None
                time.sleep(0.05)
        try:
            # The holder record is written in place, never by a rename:
            # the lock is on this open file.
            os.ftruncate(fd, 0)
            os.pwrite(fd, json.dumps({
                "pid": os.getpid(), "by": _sender(None),
                "at": datetime.now(timezone.utc).strftime(
                    "%Y-%m-%dT%H:%M:%SZ")}).encode("utf-8"), 0)
            yield path
        finally:
            # The record is emptied before the lock is let go, so a record
            # in the file is never one of a holder that has let go while
            # its process lives on (design 5.2, "Why the record is
            # emptied").
            try:
                os.ftruncate(fd, 0)
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def _plan_key(design_id: str, root: Path) -> str | None:
    """The plan id that names the ledger and the lock, or None when the
    document is missing or holds no readable block. The id typed on the
    command line can be a prefix of it, and the sweep locks by the plan's
    id, so the lock is never named by what was typed."""
    path = P.resolve_design(design_id, root)
    if path is None:
        return None
    try:
        return P.parse_plan(path).id or None
    except P.PlanParseError:
        return None


def _one_at_a_time(design_id: str, root: Path, wait_s: float | None, fn):
    """Run ``fn`` under the plan's dispatch lock and return what it
    returns, or the ``dispatch_busy`` refusal when the lock is not free in
    ``wait_s`` seconds. A design that cannot be read gets no lock and no
    lock file: ``fn`` refuses it without reading a ledger."""
    key = _plan_key(design_id, root)
    if key is None:
        return fn()
    try:
        with dispatch_lock(key, root, wait_s):
            return fn()
    except DispatchBusy as exc:
        return _refuse(f"dispatch_busy: {exc}{_BUSY_TAIL}",
                       code="dispatch_busy")


def load_with_warnings(design_id: str, root: Path):
    """``(plan, warnings, None)`` or ``(None, [], refusal dict)``. The
    warnings of `plan check` are strings; they never stop anything."""
    path = P.resolve_design(design_id, root)
    if path is None:
        return None, [], _refuse(
            f"no document with the marker id {design_id}")
    try:
        plan = P.parse_plan(path)
    except P.PlanParseError as exc:
        return None, [], _refuse(f"plan check: {exc}", errors=exc.errors)
    errs, warns = P.check_plan_full(
        plan, tracks=P.load_tracks(root), questions=P.load_questions(root),
        resolver=P.make_resolver(root), root=root,
        question_states=P.load_question_states(root))
    if errs:
        return None, [], _refuse(
            "plan check: " + "; ".join(map(str, errs)), errors=errs)
    return plan, [str(w) for w in warns], None


def load_checked(design_id: str, root: Path):
    """``(plan, None)`` or ``(None, refusal dict)``."""
    plan, _, refusal = load_with_warnings(design_id, root)
    return plan, refusal


def block_hash(plan: P.Plan) -> str:
    body = dict(P.find_blocks(plan.text))
    return hashlib.sha1(body[plan.block_line].encode("utf-8")
                        ).hexdigest()[:12]


def directive(plan: P.Plan, uid: str) -> dict:
    """The directive of a unit before the send path adds its position."""
    u = plan.unit(uid)
    parts = [x for x in (P.shared_text(plan), P.section_text(plan, uid))
             if x]
    subject = f"{plan.title} {uid}: {u.title}"
    return {"subject": subject[:120], "summary": u.title[:500],
            "body": "\n\n".join(parts), "track": u.track}


def _sender(sender: str | None) -> str:
    if sender:
        return sender
    t = os.environ.get("REFLECT_TRACK", "")
    return t if t and t != "main" else "originator"


def deliver_unit(td: Path, plan: P.Plan, uid: str, batch: list[str],
                 sender: str, addendum_to: str | None = None,
                 text: str | None = None, addendum: bool = False,
                 subject: str | None = None,
                 unit_hash: str | None = None,
                 retry_of: str | None = None,
                 revision: str | None = None) -> dict:
    """Put one unit's directive in its track's inbox. The one place a
    delivery is made, so a held-delivery path can be added beside it.

    An addendum (``addendum`` true, or ``addendum_to`` naming the unit's
    current message) carries ``text`` instead of the unit's section, and
    its subject ends with ``subject``, which says what changed.
    ``unit_hash`` is the hash the message declares and the ledger records;
    without it the send path uses the unit's current hash. A retry
    (``retry_of``, the id of the unit's earlier message) is a fresh
    directive, not a reply: ``text`` is its whole body before the
    code-written blocks, and the message and its ``sent`` event carry
    ``retry_of``. ``revision`` (the ``at`` of an ``export_revised`` event)
    is recorded on the addendum `plan revise-export` sends."""
    from agent.cli.ops.track import send_to_track
    d = directive(plan, uid)
    extra: dict = {"plan": plan.id, "unit": uid}
    # A unit that cannot start yet wakes nobody (design section 6). An
    # addendum is read beside the unit and goes to the inbox.
    root = td.parents[2]
    held, holder = None, None
    if not (addendum or addendum_to):
        from agent.lib import plan_hold
        held = plan_hold.waits(plan, uid, root)
        if held:
            def holder(msg_path: Path) -> None:
                plan_hold.write_followup(td / d["track"], msg_path, held)
    subj = d["subject"]
    if addendum or addendum_to:
        extra["addendum"] = True
        from agent.lib.subject_fit import fit_subject
        subj = fit_subject(f"{plan.title} {uid}: addendum, "
                           f"{subject or EDGE_SUBJECT}")
    elif retry_of:
        extra["retry_of"] = retry_of
    if unit_hash:
        extra["unit_hash"] = unit_hash
    if revision:
        extra["revision"] = revision
    res = send_to_track(
        d["track"], text or d["body"], tracks_dir=td, sender=sender,
        kind="request", subject=subj, summary=d["summary"],
        in_reply_to=addendum_to or None, extra_frontmatter=extra,
        plan_batch=batch, held_writer=holder,
        # A unit's replies are named above. Its directive is not one,
        # though a retry's text names the failed message's id.
        autofill_reply=False)
    if not res.get("ok"):
        raise RuntimeError(f"{uid}: " + "; ".join(
            f"{v['code']}: {v['message']}"
            for v in (res.get("violations") or [])) or res.get("message"))
    if held:
        L.append_event(plan.id, {"event": "held", "unit": uid,
                                 "waiting_on": held["units"],
                                 "questions": held["questions"]}, root=root)
        res["held"] = True
    return res


def _sendable(plan: P.Plan) -> list[str]:
    return [u.id for u in P.live_units(plan) if not u.is_gate]


def _layer_order(plan: P.Plan, ids: set[str]) -> list[str]:
    return [u for row in P.layers(plan) for u in row if u in ids]


def _changed_edges(plan: P.Plan, root: Path) -> list[tuple[str, str]]:
    """Sent units whose blockers or waiters differ from what they were
    sent with, as ``(unit, id of the unit's current message)``: the
    message an addendum replies to (`plan_ledger.current_message`)."""
    events = L.read_events(plan.id, root)
    last_edges: dict[str, tuple] = {}
    for e in events:
        if e.get("event") in ("sent", "addendum") and e.get("unit"):
            last_edges[e["unit"]] = (tuple(e.get("blocked_by") or []),
                                     tuple(e.get("unblocks") or []))
    out = []
    for uid, (bl, ws) in last_edges.items():
        if plan.unit(uid) is None or plan.unit(uid).dropped:
            continue
        now = (tuple(P.blockers(plan, uid)), tuple(P.waiters(plan, uid)))
        if now != (bl, ws):
            cur = L.current_message(plan, uid, root, events=events) or {}
            out.append((uid, cur.get("msg_id") or ""))
    return out


def _run(design_id: str, root, record_accept: bool, dry_run: bool,
         only, sender, wait_s: float | None = DISPATCH_WAIT_S) -> dict:
    """Accept or dispatch, one at a time for a plan (design 5.2). A dry
    run writes nothing and takes no lock."""
    root = _root(root)

    def body() -> dict:
        return _run_locked(design_id, root, record_accept, dry_run, only,
                           sender)
    return body() if dry_run else _one_at_a_time(design_id, root, wait_s,
                                                 body)


def _run_locked(design_id: str, root, record_accept: bool, dry_run: bool,
                only, sender) -> dict:
    """The body of accept and dispatch. The caller holds the plan's
    dispatch lock, except on a dry run."""
    root = _root(root)
    plan, warns, refusal = load_with_warnings(design_id, root)
    if refusal:
        return refusal
    td, who = _td(root), _sender(sender)
    if not (record_accept or dry_run or L.is_accepted(plan.id, root)):
        return _refuse(f"{plan.id} is not accepted; `reflect plan accept "
                       f"{plan.id}` records the go-ahead and sends it")
    # The pin (design 4.1, 5.1 step 1): a directive says which commit of
    # the design it was sent from, so the design must be committed.
    try:
        pin = G.find_pin(root, plan.path)
    except G.PinError as exc:
        return _refuse(f"design_not_committed: {exc}. A directive links "
                       "the design at the commit it was sent from; nothing "
                       "was written or sent", code="design_not_committed")
    sent = L.sent_units(plan.id, root)
    todo = {u for u in _sendable(plan) if u not in sent}
    if only:
        only = set(only)
        bad = [u for u in only if u not in todo]
        if bad:
            return _refuse(f"--only names units that are not unsent: {bad}")
        need = sorted({n for u in only for n in P.neighbors(plan, u)
                       if n not in sent and n not in only}, key=P._idkey)
        if need:
            return _refuse(
                "--only breaks the closure rule: a unit is sent only with "
                f"its blockers and waiters. Add: {', '.join(need)}",
                add=need)
        todo = only
    order = _layer_order(plan, todo)
    changed = [] if only else _changed_edges(plan, root)
    pre: dict[str, str] = {}
    pre_warns: dict[str, list[str]] = {}
    for uid in order:
        d = directive(plan, uid)
        c = S.check_send(td, d["track"], {"plan": plan.id, "unit": uid},
                         d["body"], batch=order, assume_accepted=True,
                         pin=pin)
        if c.violations:
            return _refuse(f"{uid}: " + "; ".join(
                f"{v['code']}: {v['message']}" for v in c.violations))
        pre[uid] = c.body
        pre_warns[uid] = [f"{w['code']}: {w['message']}"
                          for w in c.warnings]
    if dry_run:
        # What a dry run shows is what would be sent: each directive with
        # its References block, the pin it would carry and the warnings
        # the send check returns for it. Nothing is written.
        return {"ok": True, "dry_run": True, "sent": [], "would_send": [
            {"unit": u, **{**directive(plan, u), "body": pre[u]},
             "pin": pin, "warnings": pre_warns[u]}
            for u in order],
            "addenda": [u for u, _ in changed], "pin": pin,
            "warnings": warns}
    h = block_hash(plan)
    events = L.read_events(plan.id, root)
    last_pin = L.plan_pin(plan, root) or {}
    if record_accept and not any(e["event"] == "accepted" for e in events):
        L.append_event(plan.id, {"event": "accepted", "doc_hash": h, **pin},
                       root=root)
    elif last_pin.get("design_commit") != pin["design_commit"] or (
            (order or changed) and not any(
                e.get("doc_hash") == h for e in events
                if e["event"] in ("accepted", "revised"))):
        # The design was committed again since the last accepted or
        # revised event (or that event has no pin), or the block changed.
        L.append_event(plan.id, {"event": "revised", "doc_hash": h, **pin,
                                 "units_changed": order + [u for u, _ in
                                                           changed]},
                       root=root)
    done: list[str] = []
    held: list[str] = []
    try:
        for uid in order:
            if deliver_unit(td, plan, uid, order, who).get("held"):
                held.append(uid)
            done.append(uid)
        for uid, current_msg in changed:
            earlier = _earlier_hash(plan, uid, root)
            deliver_unit(td, plan, uid, [], who, addendum=True,
                         addendum_to=current_msg or None,
                         text=_addendum_text(plan, uid, bool(earlier)),
                         unit_hash=earlier)
            done.append(uid + " (addendum)")
    except Exception as exc:  # noqa: BLE001 - the sweep finishes the job
        return {"ok": False, "message": f"send stopped after {len(done)} "
                f"of {len(order)}: {exc}", "sent": done, "held": held,
                "warnings": warns}
    return {"ok": True, "message": f"sent {len(done)} unit(s)" + (
                f", {len(held)} of them held until they can start"
                if held else ""),
            "sent": [u for u in done if "(" not in u], "held": held,
            "addenda": [u for u in done if "(" in u], "warnings": warns}


def _earlier_hash(plan: P.Plan, uid: str, root: Path) -> str | None:
    """The hash on the unit's latest ``sent`` or ``addendum`` event when
    the unit's text has changed since, else None (design 12, changed
    edge). A unit sent before shared sections counted keeps a hash of its
    section alone; that is the same text while the section is unchanged."""
    recorded = S._recorded_hash(plan.id, uid, root)
    same = {S.unit_hash(plan, uid), S._section_only_hash(plan, uid)}
    return recorded if recorded and recorded not in same else None


def _addendum_text(plan: P.Plan, uid: str, text_changed: bool = False
                   ) -> str:
    """The body of the addendum code sends for a changed edge. It carries
    no unit text, and says whether the unit's text changed as well."""
    ws, bl = P.waiters(plan, uid), P.blockers(plan, uid)
    head = ("The plan changed after this unit was sent. Its blockers are "
            f"now {', '.join(bl) or 'none'} and the units waiting on it "
            f"are now {', '.join(ws) or 'none'}. The block below is "
            "current; ")
    if not text_changed:
        return head + "the text of the unit is unchanged."
    return (head + "the text of the unit changed as well. This message "
            f"does not hold the new text: the plan's owner ({plan.owner}) "
            "sends it as its own addendum. Until it arrives, the text you "
            "were sent stands.")


def addendum(design_id: str, unit: str, text: str, subject: str | None = None,
             root=None, sender: str | None = None,
             wait_s: float | None = DISPATCH_WAIT_S) -> dict:
    """``reflect plan addendum``: send a sent unit's track new text, in
    reply to the unit's current message (its first, or its latest
    retry's), and record ``addendum`` with the unit's current hash and
    the plan's pin (design 12, changed unit text). `plan resolve` sends
    its revised text through this too. It holds the plan's dispatch lock
    from before it reads the ledger until the send is recorded (design
    5.2)."""
    root = _root(root)
    return _one_at_a_time(
        design_id, root, wait_s,
        lambda: _addendum(design_id, unit, text, subject, root, sender))


def _addendum(design_id: str, unit: str, text: str, subject: str | None,
              root, sender: str | None) -> dict:
    """The body of ``addendum``. The caller holds the plan's dispatch
    lock."""
    root = _root(root)
    plan, refusal = load_checked(design_id, root)
    if refusal:
        return refusal
    u = plan.unit(unit)
    if u is None:
        return _refuse(f"{unit} is not a unit of {plan.id}")
    if u.dropped or u.is_gate:
        return _refuse(f"{unit} is " + ("dropped" if u.dropped else "a gate")
                       + " and has no directive to add to")
    if not (text or "").strip():
        return _refuse("--text is empty; an addendum says what changed")
    first = L.current_message(plan, unit, root)
    if first is None:
        return _refuse(f"{unit} has no sent event, so there is no message "
                       f"to add to; `reflect plan dispatch {plan.id}` sends "
                       "it with its current text")
    try:
        G.find_pin(root, plan.path)
    except G.PinError as exc:
        return _refuse(f"design_not_committed: {exc}. An addendum names the "
                       "commit of the design it was written from; nothing "
                       "was sent", code="design_not_committed")
    try:
        res = deliver_unit(_td(root), plan, unit, [], _sender(sender),
                           addendum=True,
                           addendum_to=first.get("msg_id") or None,
                           text=text.strip() + "\n",
                           subject=(subject or "unit text changed").strip())
    except RuntimeError as exc:
        return _refuse(str(exc))
    last = L.events_for(plan.id, unit, root)[-1]
    return {"ok": True, "sent": [unit], "unit": unit, "track": u.track,
            "message": f"addendum for {unit} sent to {u.track}",
            "msg_id": last.get("msg_id"), "unit_hash": last.get("unit_hash"),
            "design_commit": last.get("design_commit"),
            "in_reply_to": first.get("msg_id"),
            "inbox_path": res.get("inbox_path")}


def _retry_text(plan: P.Plan, uid: str, earlier: dict, failed: dict,
                note: str | None) -> str:
    """The body of a retry before the code-written blocks: one paragraph
    on the failure, the note if any, then the unit's current text."""
    reason = " ".join(str(failed.get("reason") or "").split())
    para = (f"This unit was sent before and failed. Its earlier message "
            f"is {earlier.get('msg_id')}, sent {earlier.get('at')}. It was "
            f"closed as failed at {failed.get('at')}, "
            + (f"with the reason: {reason.rstrip('.')}. " if reason
               else "with no reason recorded. ")
            + "This message is a fresh directive for the same unit, not a "
            "reply: work from it and from the followup made from it. The "
            "unit's text below is as the design has it now.")
    parts = [para]
    if (note or "").strip():
        parts.append(note.strip())
    parts.append(directive(plan, uid)["body"])
    return "\n\n".join(parts)


def retry(design_id: str, unit: str, note: str | None = None, root=None,
          sender: str | None = None,
          wait_s: float | None = DISPATCH_WAIT_S) -> dict:
    """``reflect plan retry``: send a failed unit's track a fresh
    directive for the same unit (design 12, "A failed unit"; unit P21).

    Refused unless the unit's last event of ``sent``, ``landed`` and
    ``failed`` is ``failed``; the refusal names the unit's state. The
    message is a new request, not a reply and not an addendum, with
    ``retry_of`` naming the unit's earlier message; the send path records
    a further ``sent`` event that holds ``retry_of`` too. The waiters are
    not touched. It holds the plan's dispatch lock from before it reads
    the ledger until the send is recorded, as `addendum` does (design
    5.2), so two retries of one failure cannot both send."""
    root = _root(root)
    return _one_at_a_time(
        design_id, root, wait_s,
        lambda: _retry(design_id, unit, note, root, sender))


def _retry(design_id: str, unit: str, note: str | None, root,
           sender: str | None) -> dict:
    """The body of ``retry``: the ledger read and the send. The caller
    holds the plan's dispatch lock."""
    root = _root(root)
    plan, refusal = load_checked(design_id, root)
    if refusal:
        return refusal
    u = plan.unit(unit)
    if u is None:
        return _refuse(f"{unit} is not a unit of {plan.id}")
    if u.dropped or u.is_gate:
        return _refuse(f"{unit} is " + ("dropped" if u.dropped else "a gate")
                       + " and has no directive to send again")
    events = L.events_for(plan.id, unit, root)
    if not S._reopened(plan.id, unit, root):
        state = L.unit_state(plan, unit, root)
        return _refuse(
            f"{unit} is {state}, not failed. `plan retry` sends again only "
            "a unit whose last event of sent, landed and failed is failed; "
            "nothing was sent", state=state, code="unit_not_failed")
    failed = [e for e in events if e.get("event") == "failed"][-1]
    earlier = L.current_message(plan, unit, root)
    if earlier is None:
        return _refuse(f"{unit} has a failed event and no sent event, so "
                       f"there is no earlier message; `reflect plan dispatch "
                       f"{plan.id}` sends it")
    try:
        G.find_pin(root, plan.path)
    except G.PinError as exc:
        return _refuse(f"design_not_committed: {exc}. A directive links "
                       "the design at the commit it was sent from; nothing "
                       "was written or sent", code="design_not_committed")
    try:
        res = deliver_unit(_td(root), plan, unit, [], _sender(sender),
                           text=_retry_text(plan, unit, earlier, failed, note),
                           retry_of=str(earlier.get("msg_id") or ""))
    except RuntimeError as exc:
        return _refuse(str(exc))
    last = L.current_message(plan, unit, root) or {}
    return {"ok": True, "sent": [unit], "unit": unit, "track": u.track,
            "message": f"retry of {unit} sent to {u.track}",
            "msg_id": last.get("msg_id"),
            "retry_of": earlier.get("msg_id"),
            "failed_at": failed.get("at"),
            "inbox_path": res.get("inbox_path")}


def accept(design_id: str, root=None, sender: str | None = None,
           only=None, dry_run: bool = False,
           wait_s: float | None = DISPATCH_WAIT_S) -> dict:
    """Record the originator's go-ahead and send the whole plan."""
    return _run(design_id, root, True, dry_run, only, sender, wait_s)


def dispatch(design_id: str, root=None, dry_run: bool = False, only=None,
             sender: str | None = None,
             wait_s: float | None = DISPATCH_WAIT_S) -> dict:
    """Send every unit with no ``sent`` event, on an accepted plan."""
    return _run(design_id, root, False, dry_run, only, sender, wait_s)


# ── sweep ───────────────────────────────────────────────────────────────
def _parse_at(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc)


def sweep(root=None, now: datetime | None = None) -> dict:
    """Run the sweep's steps on every plan with a ledger: retry unsent
    units of accepted plans, land auto gates, raise one alarm per cause
    and adopt held units as benchmark deliverables. Never raises; a plan
    that fails is named in ``errors``. A plan whose dispatch lock another
    command holds is named in ``skipped``: its retry and its send alarm
    wait for the next tick, unless a live process has held the lock for
    more than 15 minutes, which gets the send alarm (design 5.2)."""
    root = _root(root)
    now = now or datetime.now(timezone.utc)
    out = {"retried": [], "skipped": [], "alarmed": [], "adopted": [],
           "disputed": [], "released": [],
           "errors": []}
    pdir = root / "agent" / "runtime" / "state" / "plans"
    for f in sorted(pdir.glob("*.jsonl")) if pdir.is_dir() else []:
        pid = f.stem
        try:
            _sweep_one(pid, root, now, out)
        except Exception as exc:  # noqa: BLE001
            out["errors"].append(f"{pid}: {exc}")
        _adopt_held(pid, root, out)
    return out


def _adopt_held(pid: str, root: Path, out: dict) -> None:
    """Step 7, "Adopt" (design 5.4, 4.4): a unit with a ``held`` event, no
    ``released`` event after it and no ``adopted`` event gets its
    benchmark deliverable. The planning pass reads inbox messages only,
    so this is where a held unit gets one. Runs for every plan ledger,
    whatever the steps before it did, and never raises."""
    try:
        from agent.runtime.benchmark import plan_adopt
        done, errors = plan_adopt.adopt_held(pid, root)
    except Exception as exc:  # noqa: BLE001
        done, errors = [], [f"{pid}: adopt: {exc}"]
    out["adopted"].extend(done)
    out["errors"].extend(errors)


def _sweep_one(pid: str, root: Path, now: datetime, out: dict) -> None:
    """The sweep's steps for one plan, in order (design 5.4). Each step is
    its own function and none returns early for the others, so a new step
    is one more line at the end."""
    events = L.read_events(pid, root)
    acc = next((e for e in events if e["event"] == "accepted"), None)
    path = P.resolve_design(pid, root)
    if acc is None or path is None:
        return
    plan = P.parse_plan(path)
    # Step 5 runs first, so step 2 releases nothing a cut-off
    # `revise-export` has yet to hold, and for a complete plan too.
    _finish_revisions(plan, root, out)                          # step 5
    if L.plan_state(plan, root) == "complete":
        return
    unsent, error, busy = _retry_unsent(plan, acc, root, out, now)  # step 1
    states = _land_auto_gates(plan, root, out)                  # step 4
    _release_held(plan, root, out)                              # step 2
    alarmed = [                                                 # steps 3, 6
        not busy and _alarm_send(plan, acc, unsent, states, error, now,
                                 root),
        _alarm_draft_blockers(plan, states, now, root),
        _alarm_disputes(plan, now, root),
        _alarm_not_found(plan, states, now, root),
        _alarm_not_released(plan, now, root),
    ]
    if any(alarmed):
        out["alarmed"].append(pid)
    _finish_disputes(plan, root, out)                           # step 6


def _finish_revisions(plan: P.Plan, root: Path, out: dict) -> None:
    """Step 5, "Contract changes" (design 5.4, 12.1): finish a `plan
    revise-export` that was cut off, or that did not get this plan's lock.

    What it could not do, a refused addendum or owner's message, goes to
    ``errors`` and the plan's other steps still run."""
    from agent.lib import plan_exports
    try:
        out.setdefault("revised", []).extend(plan_exports.finish(plan, root))
    except Exception as exc:  # noqa: BLE001
        out["errors"].append(f"{plan.id}: contract changes: {exc}")


def _finish_disputes(plan: P.Plan, root: Path, out: dict) -> None:
    """Step 6, the first half (design 5.6.3): a `plan dispute` that was cut
    off after it held the followup gets its owner request and its
    ``disputed`` event here, through the function the command itself
    calls."""
    from agent.lib import plan_dispute
    out.setdefault("disputed", []).extend(
        plan_dispute.sweep_unfinished(plan, root))


def _retry_unsent(plan: P.Plan, acc: dict, root: Path, out: dict,
                  now: datetime) -> tuple[list[str], str, bool]:
    """Step 1: an accepted plan with unsent units gets `plan dispatch`.
    Returns the units still unsent, the last send error, and whether the
    retry was skipped. The sweep does not wait for the plan's dispatch
    lock: when another command holds it, that command is sending, so the
    plan is named in ``out["skipped"]`` and the caller raises no send
    alarm this tick (design 5.2).

    A lock a live process has held for more than 15 minutes is not a
    command that is sending. The plan is still named in ``skipped`` and
    no retry runs, but the skip is not reported: the caller runs the send
    alarm, with the refusal cut after the holder as the send error. The
    cut text names the process and the time it took the lock, so one
    holder raises one alarm, and it does not tell the originator to run a
    command that would be refused."""
    def unsent() -> list[str]:
        sent = L.sent_units(plan.id, root)
        return [u for u in _sendable(plan) if u not in sent]

    left, error = unsent(), ""
    if left:
        res = _run(plan.id, root, False, False, None, acc.get("by"),
                   wait_s=0)
        if res.get("code") == "dispatch_busy":
            out["skipped"].append(plan.id)
            if _held_too_long(plan.id, root, now):
                return left, res["message"].removesuffix(_BUSY_TAIL), False
            return left, "", True
        out["retried"].append(plan.id)
        error = "" if res["ok"] else res["message"]
        left = unsent()
    return left, error, False


def _release_held(plan: P.Plan, root: Path, out: dict) -> None:
    """Step 2, the net under a land or an answer that did not release: a
    held unit with nothing left to wait on is released, unless the hold is
    the track's own (design 5.4 step 2)."""
    from agent.lib import plan_release as R
    states = None
    for u in P.live_units(plan):
        events = L.read_events(plan.id, root)
        if u.is_gate or R._last(events, u.id) != "sent":
            continue
        if u.blocked_by_question and states is None:
            states = P.load_question_states(root) or {}
        # The ledger first: it is cheap, and reading a unit's files is not.
        if R.not_ready_reasons(plan, u.id, root, events, states):
            continue
        held = [f for f in R.unit_followups(plan.id, u.id, u.track, root)
                if f["state"] == "held"]
        if not held:
            continue
        since = R.ready_since(plan, u.id, root, events)
        own = [f["path"] for f in held if R.is_own_hold(f, since)]
        if len(own) == len(held):
            continue
        res = R.release_ready(plan, u.id, root, question_states=states,
                              reason="the sweep found nothing left to wait on",
                              leave=own)
        if res["released"]:
            out["released"].append(f"{plan.id}#{u.id}")


def _land_auto_gates(plan: P.Plan, root: Path, out: dict) -> dict[str, str]:
    """Step 4: an auto gate lands when every blocker has, and the units
    that wait on it are released in the same sweep. Returns the unit states
    after the gates."""
    st = L.unit_states(plan, root)
    for u in plan.units:
        if u.auto and u.is_gate and st.get(u.id) == "gate" and all(
                st.get(b) == "landed" for b in P.blockers(plan, u.id)):
            L.append_event(plan.id, {"event": "landed", "unit": u.id,
                                     "reason": "auto gate: blockers landed"},
                           root=root)
            st[u.id] = "landed"
            from agent.lib import plan_release as R
            released, _ = R.release_waiters(plan, u.id, root,
                                            f"gate {u.id} landed")
            out["released"] += [f"{r['plan']}#{r['unit']}" for r in released]
    return st


def _last_alarm(plan: P.Plan, root: Path, cause: str | None) -> dict | None:
    """The last ``alarm`` event of one cause. The send alarm has no
    ``cause`` field."""
    last = None
    for e in L.read_events(plan.id, root):
        if e.get("event") == "alarm" and e.get("cause") == cause:
            last = e
    return last


def _failed_units(plan: P.Plan, states: dict[str, str], root: Path
                  ) -> dict[str, dict]:
    """Each failed unit with its last ``failed`` event's time and reason
    and the units that wait on it: in its own plan, and in other accepted
    plans that name it by a qualified id."""
    out: dict[str, dict] = {}
    for uid, st in states.items():
        if st != "failed":
            continue
        ev = [e for e in L.events_for(plan.id, uid, root)
              if e.get("event") == "failed"][-1]
        waiting = list(P.waiters(plan, uid))
        for other, names in P.dependents(plan.id, uid, root):
            if L.is_accepted(other.id, root):
                waiting += [f"{n} of plan \"{other.title}\"" for n in names]
        out[uid] = {"at": ev.get("at"), "reason": ev.get("reason") or "",
                    "waiting": waiting}
    return out


def _alarm_send(plan: P.Plan, acc: dict, unsent: list[str],
                states: dict[str, str], error: str, now: datetime,
                root: Path) -> bool:
    """Step 3: a plan with a unit still unsent 15 minutes after the later
    of its accept and its document's last change, or a failed unit, with
    or without waiters. An ``alarm`` event is appended when the cause
    changes. The originator is told only of what is new: a stuck unit, a
    failed unit or failure time, or an error. A unit that leaves the alarm
    is recorded and sends nothing. The error counts only while a unit is
    stuck. It is the one message a failure sends: `followup close
    --failed` appends the event and sends nothing. Returns whether a
    message was sent."""
    failed = _failed_units(plan, states, root)
    # The 15 minutes count from the later of the accept and the document's
    # last change, so a unit being added to the block of an accepted plan
    # is not alarmed while the edit is in progress.
    accepted_at = _parse_at(acc["at"])
    changed_at = (G.last_change(root, plan.path) if unsent and plan.path
                  else None)
    since = max(accepted_at, changed_at) if changed_at else accepted_at
    age = (now - since).total_seconds() / 60
    stuck = unsent if age > ALARM_AFTER_MIN else []
    if not stuck:
        error = ""
    units = sorted(set(stuck) | set(failed), key=P._idkey)
    if not units:
        return False
    failed_at = {u: f["at"] for u, f in failed.items()}
    last = _last_alarm(plan, root, None)
    before = (last or {}).get("units") or []
    failed_before = (last or {}).get("failed_at") or {}
    error_before = (last or {}).get("error", "")
    if last and (before, error_before, failed_before) == (units, error,
                                                          failed_at):
        return False
    L.append_event(plan.id, {"event": "alarm", "units": units,
                             "age_minutes": int(age), "error": error,
                             "failed_at": failed_at}, root=root)
    if not (set(units) - set(before)
            or any(failed_before.get(u) != at for u, at in failed_at.items())
            or (error and error != error_before)):
        return False
    lines = []
    if stuck and since > accepted_at:
        lines.append(f"Not sent {int(age)} minutes after the plan's document "
                     f"last changed: {', '.join(stuck)}.")
    elif stuck:
        lines.append(f"Accepted {int(age)} minutes ago and not sent: "
                     f"{', '.join(stuck)}.")
    for u in sorted(failed, key=P._idkey):
        f = failed[u]
        why = f": {f['reason']}" if f["reason"] else ", with no reason given"
        lines.append(f"{u} failed{why.rstrip('.')}. " + (
            f"Still waiting on it: {', '.join(f['waiting'])}."
            if f["waiting"] else "No unit waits on it."))
    if error:
        lines.append(f"Last send error: {error}")
    if error.startswith("dispatch_busy"):
        # A retry would be refused; say who holds the lock instead.
        lines += _busy_lines(error, now)
    elif stuck:
        lines.append(f"Retry with `reflect plan dispatch {plan.id}`.")
    _tell_originator(plan, root, f"Plan alarm: {plan.title}", lines)
    return True


def _busy_lines(error: str, now: datetime) -> list[str]:
    """The lines of the send alarm's message for a dispatch lock held too
    long, in place of "Retry with": who holds it and since when, read
    from the send error, which ends with the holder. The lock file is not
    read again, so the message names the holder the alarm event names."""
    m = _BUSY_HOLDER.search(error)
    if not m:
        return ["Another process holds this plan's dispatch lock. No "
                "dispatch of this plan can run until that process ends."]
    pid, by, at = m.groups()
    minutes = int((now - _parse_at(at)).total_seconds() // 60)
    return [
        f"Process {pid} ({by}) has held this plan's dispatch lock since "
        f"{at}, {minutes} minutes.",
        "No dispatch of this plan can run until that process ends: a "
        "command for it is refused, and each tick skips its retry.",
        f"Ending it (`kill {pid}`) lets the next tick send what is unsent."]


def _alarm_draft_blockers(plan: P.Plan, states: dict[str, str],
                          now: datetime, root: Path) -> bool:
    """Step 3, the 24-hour alarm: a sent unit that waits on a unit of a
    plan nobody has accepted. It is raised 24 hours after the unit was
    sent and once more for each further 24 hours the plan stays a draft.
    A unit that leaves the alarm is recorded and sends nothing."""
    first_sent: dict[str, datetime] = {}
    for e in L.read_events(plan.id, root):
        if e.get("event") == "sent" and e.get("unit") not in first_sent:
            first_sent[e["unit"]] = _parse_at(e["at"])
    periods: dict[str, int] = {}
    waits: dict[str, list[dict]] = {}
    for uid, at in first_sent.items():
        if states.get(uid) in (None, "landed", "failed", "dropped"):
            continue
        drafts = L.draft_blockers(plan, uid, root)
        n = int((now - at).total_seconds() // (DRAFT_ALARM_HOURS * 3600))
        if drafts and n >= 1:
            periods[uid], waits[uid] = n, drafts
    if not periods:
        return False
    last = _last_alarm(plan, root, "draft_blocker")
    before = (last or {}).get("periods") or {}
    if before == periods:
        return False
    units = sorted(periods, key=P._idkey)
    L.append_event(plan.id, {
        "event": "alarm", "cause": "draft_blocker", "units": units,
        "periods": periods, "error": "",
        "age_minutes": max(periods.values()) * DRAFT_ALARM_HOURS * 60},
        root=root)
    if not any(n > before.get(u, 0) for u, n in periods.items()):
        return False
    lines, plans = [], {}
    for uid in units:
        for d in waits[uid]:
            plans[d["plan"]] = d["plan_title"]
            lines.append(
                f"{uid} was sent {periods[uid] * DRAFT_ALARM_HOURS} hours "
                f"ago and waits on {d['unit']} of plan \"{d['plan_title']}"
                f"\" ({d['plan']}), which is a draft: nobody has accepted "
                "it.")
    for pid, title in plans.items():
        lines.append(f"These units cannot start until plan \"{title}\" is "
                     f"accepted (`reflect plan accept {pid}`) and the units "
                     "they wait on land.")
    lines.append(f"This alarm repeats each {DRAFT_ALARM_HOURS} hours the "
                 "plan stays a draft.")
    _tell_originator(plan, root,
                     f"Plan alarm: {plan.title} waits on a draft plan", lines)
    return True


def _alarm_disputes(plan: P.Plan, now: datetime, root: Path) -> bool:
    """Step 6, the alarm half: a dispute open 60 minutes with no
    escalation and no resolution. An ``alarm`` event is appended when the
    set of such disputes changes, and the originator is told only when a
    dispute is new to it. Finishing a dispute that was cut off is not
    here."""
    due = [d for d in L.open_disputes(plan, root, now)
           if d["age_minutes"] > DISPUTE_ALARM_MIN
           and not d["escalated"]]
    if not due:
        return False
    ids = sorted(str(d.get("dispute") or f"{d['unit']}@{d.get('at')}")
                 for d in due)
    last = _last_alarm(plan, root, "dispute")
    before = (last or {}).get("disputes") or []
    if before == ids:
        return False
    units = sorted({d["unit"] for d in due}, key=P._idkey)
    L.append_event(plan.id, {
        "event": "alarm", "cause": "dispute", "units": units,
        "disputes": ids, "error": "",
        "age_minutes": int(max(d["age_minutes"] for d in due))}, root=root)
    if not set(ids) - set(before):
        return False
    lines = []
    for d in due:
        owner = d.get("owner") or plan.owner
        lines.append(
            f"Unit {d['unit']} of plan \"{plan.title}\" ({plan.id}) has "
            f"been held on a disagreement for {int(d['age_minutes'])} "
            f"minutes. The plan's owner ({owner}) has not resolved it or "
            "put it to you as a question.")
        lines.append(f"The unit text says: {d.get('unit_says', '')}")
        lines.append(f"The design says: {d.get('design_says', '')}")
        if d.get("would_differ"):
            lines.append(f"How they differ: {d['would_differ']}")
    lines.append("The unit stays held, and the units that wait on it stay "
                 "held, until the dispute is resolved.")
    _tell_originator(plan, root, f"Plan alarm: dispute open over "
                     f"{DISPUTE_ALARM_MIN} minutes in {plan.title}", lines)
    return True


# @scry.bind not-found-alarm~7fe6777a design.plan-format-and-dispatch~ca6b5fd3#5.4 a sent unit found nowhere raises the not_found alarm (unit P24)
def _failed_try_ids(events: list[dict], uid: str) -> set[str]:
    """The ``msg_id`` of each ``sent`` event of the unit that stands
    before its latest ``failed`` event: the messages of tries that
    failed."""
    ids: set[str] = set()
    seen: list[str] = []
    for e in events:
        if e.get("unit") != uid:
            continue
        if e.get("event") == "sent" and e.get("msg_id"):
            seen.append(str(e["msg_id"]))
        elif e.get("event") == "failed":
            ids.update(seen)
    return ids


def _alarm_not_found(plan: P.Plan, states: dict[str, str], now: datetime,
                     root: Path) -> bool:
    """Step 3, a sent unit found nowhere (design 5.4): a unit whose state
    is ``sent`` in ``states`` and again in a second reading, and whose
    latest ``sent`` event is over 15 minutes old. One reading can miss a
    file the dispatcher is moving, so one reading alarms nothing.

    The units kept, each with the time of its latest ``sent``, are
    compared with the ``sent_at`` of the latest ``not_found`` alarm. When
    they differ one alarm is appended with the set as it is now, the
    empty set included. The originator is told only when a unit, with
    that time, is new to the set, so a unit repaired and lost again is
    told again and a repair alone is not. Returns whether a message was
    sent."""
    events = L.read_events(plan.id, root)
    latest: dict[str, str] = {}
    for e in events:
        if e.get("event") == "sent" and e.get("unit"):
            latest[e["unit"]] = str(e.get("at") or "")
    found: dict[str, str] = {}
    ages: list[float] = []
    for uid, st in states.items():
        at = L._parse_at(latest.get(uid))
        if st != "sent" or at is None:
            continue
        age = (now - at).total_seconds() / 60
        if age > ALARM_AFTER_MIN and L.unit_state(plan, uid, root) == "sent":
            found[uid] = latest[uid]
            ages.append(age)
    last = _last_alarm(plan, root, "not_found")
    before = (last or {}).get("sent_at") or {}
    if found == before:
        return False
    units = sorted(found, key=P._idkey)
    L.append_event(plan.id, {
        "event": "alarm", "cause": "not_found", "units": units,
        "sent_at": found, "error": "",
        "age_minutes": int(max(ages, default=0))}, root=root)
    if all(before.get(u) == at for u, at in found.items()):
        return False
    lines = [f"Sent and found nowhere in plan \"{plan.title}\" ({plan.id}): "
             f"{', '.join(units)}. Each has a `sent` event and no `landed` "
             "or `failed` event, and its track holds no message and no "
             "open followup of its own for it."]
    for uid in units:
        failed_tries = _failed_try_ids(events, uid)
        sent = {str(e["msg_id"]) for e in events if e.get("event") == "sent"
                and e.get("unit") == uid and e.get("msg_id")}
        track = plan.unit(uid).track
        own, other = [], []
        for c in L.closed_followups(plan.id, uid, track, root):
            if c["msg_id"] in failed_tries:
                continue
            try:
                shown = c["path"].relative_to(root)
            except ValueError:
                shown = c["path"]
            (own if c["msg_id"] in sent else other).append(shown)
        line = f"{uid} (track {track}) was last sent at {found[uid]}."
        if not own and not other:
            line += " No closed followup of its own was found."
        elif not own:
            line += f" No followup made from {uid}'s message was found."
        lines.append(line)
        # One paragraph each, so every path keeps its own line when the
        # message is rendered.
        lines += [f"Its followup was closed with no outcome: {p}"
                  for p in own]
        lines += ["Also closed, and not made from a message the ledger has "
                  f"for {uid}: {p}. Read it before moving it." for p in other]
        lines.append(f"If the work of {uid} is on main, run `reflect plan "
                     f"land {plan.id} {uid}`.")
        # The second repair needs a followup to move; without one the unit
        # is failed by command and sent again (unit P29).
        if own:
            lines.append("If it is not on main, move that followup back "
                         "into its `followup/` folder, so the track "
                         "finishes it or closes it with `--failed`.")
        else:
            lines.append("If it is not on main, there is no followup made "
                         f"from {uid}'s message to move back. Run `reflect "
                         f'plan fail {plan.id} {uid} --reason "<why>"` and '
                         f"then `reflect plan retry {plan.id} {uid}`, which "
                         "sends it again.")
    lines.append("Nothing that waits on one of these units is released "
                 "until that unit lands.")
    _tell_originator(plan, root, f"Plan alarm: units of {plan.title} sent "
                     "and found nowhere", lines)
    return True


# @scry.bind not-released-alarm~b7f9bb2f design.plan-format-and-dispatch~ca6b5fd3#5.4 a held unit with nothing left to wait on raises the not_released alarm (unit P16)
def _not_released(plan: P.Plan, now: datetime, root: Path
                  ) -> dict[str, tuple[str, list[str]]]:
    """Held units whose blockers have landed and whose questions are
    answered, held for more than 15 minutes: ``{unit: (since, reasons)}``.
    ``since`` is the latest of the unit's ``sent``, the time it became
    ready and its latest ``blocker_changed``. A unit with an open dispute
    (step 6 alarms it) and one whose held followups are all its track's own
    holds are not counted."""
    from agent.lib import plan_release as R
    events = L.read_events(plan.id, root)
    out: dict[str, tuple[str, list[str]]] = {}
    states = None
    for u in P.live_units(plan):
        if u.is_gate or R._last(events, u.id) != "sent" \
                or L._open_dispute(events, u.id) \
                or L.unit_state(plan, u.id, root) != "held":
            continue
        if u.blocked_by_question and states is None:
            states = P.load_question_states(root) or {}
        if any(R.open_blockers(plan, u.id, root, events, states)):
            continue
        held = [f for f in R.unit_followups(plan.id, u.id, u.track, root)
                if f["state"] == "held"]
        ready = R.ready_since(plan, u.id, root, events)
        if not held or all(R.is_own_hold(f, ready) for f in held):
            continue
        since = max([ready or ""] + [
            str(e.get("at") or "") for e in events if e.get("unit") == u.id
            and e.get("event") in ("sent", "blocker_changed")])
        at = L._parse_at(since)
        if at is None or (now - at).total_seconds() / 60 <= ALARM_AFTER_MIN:
            continue
        why = R.not_ready_reasons(plan, u.id, root, events, states)
        for f in held:
            why += [w for w in R._followup_waits(f) if w not in why]
        out[u.id] = (since, why)
    return out


def _alarm_not_released(plan: P.Plan, now: datetime, root: Path) -> bool:
    """Step 3, the third cause: written by the rule of ``not_found``, with
    ``since`` in the place of ``sent_at``. Returns whether a message was
    sent."""
    found = _not_released(plan, now, root)
    since = {u: at for u, (at, _) in found.items()}
    last = _last_alarm(plan, root, "not_released")
    before = (last or {}).get("since") or {}
    if since == before:
        return False
    units = sorted(since, key=P._idkey)
    L.append_event(plan.id, {
        "event": "alarm", "cause": "not_released", "units": units,
        "since": since, "error": "",
        "age_minutes": int(max(
            ((now - L._parse_at(at)).total_seconds() / 60
             for at in since.values()), default=0))}, root=root)
    if all(before.get(u) == at for u, at in since.items()):
        return False
    lines = [f"Held for more than {ALARM_AFTER_MIN} minutes with every "
             f"blocker landed, in plan \"{plan.title}\" ({plan.id}): "
             f"{', '.join(units)}."]
    for uid in units:
        why = found[uid][1] or ["nothing is left to wait on, and the "
                                "followup was not moved"]
        lines.append(f"{uid} (track {plan.unit(uid).track}), since "
                     f"{found[uid][0]}: {'; '.join(why)}.")
    lines.append("Nothing that waits on one of these units is released "
                 "until that unit lands.")
    _tell_originator(plan, root, f"Plan alarm: units of {plan.title} held "
                     "and not released", lines)
    return True


def _tell_originator(plan: P.Plan, root: Path, subject: str,
                     lines: list[str]) -> None:
    """One message to the originator about ``plan``. It ends with a line
    that links the plan's page on the dashboard, with the full host,
    because the message is read in email (design section 8, unit P8)."""
    from agent.cli.ops.track import send_to_track
    from agent.lib.dashboard_url import dashboard_url
    body = lines + [f"Plan: [{plan.title}]({dashboard_url()}/plans/{plan.id})"]
    send_to_track(
        "originator", "\n\n".join(body), tracks_dir=_td(root),
        sender="originator", kind="report", subject=subject[:120],
        summary="; ".join(lines)[:480])