# @scry.entry
# id: code.plan-ledger-unit-states~abce5a72
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:plan", "plan", "topic:plan-ledger", "plan-ledger", "scope:substrate", "kind:code", "code"]
# summary: >
#   Append-only ledger of a plan's events (accepted, sent, held, released,
#   landed, failed, dropped, revised, addendum, alarm, adopted,
#   blocker_changed, acked, disputed, dispute_escalated, dispute_resolved) at
#   agent/runtime/state/plans/<design-id>.jsonl, and the computed state of
#   each unit (draft, unsent, queued, held, ready, running, landed, failed,
#   dropped, gate), unit_detail with outside blockers' plan states, plan_pin,
#   open disputes held with reason disagreement and a plan stalled after 60
#   minutes of dispute. A unit's state is read from its own files:
#   unit_files lists every unread message and open followup that declares
#   the plan and unit (inbox, inbox/.routing-hold, inbox/.routing-n0,
#   followup, blocked-on-trigger), followup_meta is the one frontmatter
#   reader, and locate leaves out an addendum's files, so `sent` means the
#   unit's files are found nowhere. Also: plan ledger, unit_detail,
#   plan_pin, open_disputes, unit_state, plan_state, append_event,
#   plan events jsonl, sent record, landed record, locate, unit_files,
#   followup_meta, routing hold queued, addendum decides no state, sent
#   not found.
# rationale: >
#   Progress never lives in the plan block, so editing a design never
#   changes what has happened (design.plan-format-and-dispatch~ca6b5fd3,
#   build unit P2).
# applies: recording a plan event, asking what state a plan unit is in, finding the message a plan reply answers (current_message: the latest sent with retry_of or else the first sent)
# seeded_questions:
#   - "Where is a plan unit's sent record kept?"
#   - "How is a unit's state computed?"
#   - "Why does a unit in the routing hold show queued?"
#   - "Does an addendum's followup make a held unit running?"
# @scry.entry.end
"""Plan ledger and computed unit states (plan design section 4)."""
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

import yaml

from agent.lib import plan as P

EVENTS = frozenset({
    "accepted", "sent", "held", "released", "landed", "failed", "dropped",
    "revised", "addendum", "alarm",
    "adopted", "blocker_changed", "acked",
    "exported", "export_revised", "revision_told",
    "disputed", "dispute_escalated", "dispute_resolved",
})
LOCK_WAIT_S = 10.0
DISPUTE_STALL_MINUTES = 60


class LedgerError(Exception):
    pass


def _root(root) -> Path:
    if root is not None:
        return Path(root)
    from agent.lib.root import resolve_project_root
    return resolve_project_root()


def ledger_path(plan_id: str, root=None) -> Path:
    return _root(root) / "agent" / "runtime" / "state" / "plans" / \
        f"{plan_id}.jsonl"


def _actor() -> str:
    t = os.environ.get("REFLECT_TRACK", "")
    return t if t and t != "main" else "originator"


@contextlib.contextmanager
def _locked(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(path) + ".lock", os.O_RDWR | os.O_CREAT, 0o644)
    try:
        deadline = time.monotonic() + LOCK_WAIT_S
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise LedgerError(f"plan ledger lock not free in "
                                      f"{LOCK_WAIT_S:.0f}s: {path}") from None
                time.sleep(0.01)
        try:
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def append_event(plan_id: str, event: dict, root=None) -> dict:
    """Append one JSON line. ``event`` holds the ``event`` name and its
    fields; ``at``, ``by`` and ``plan`` are filled in."""
    name = event.get("event")
    if name not in EVENTS:
        raise LedgerError(f"unknown plan event {name!r}; one of "
                          f"{sorted(EVENTS)}")
    row = {"at": datetime.now(tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"), "by": _actor(), "plan": plan_id}
    row.update(event)
    path = ledger_path(plan_id, root)
    line = json.dumps(row, sort_keys=False) + "\n"
    with _locked(path):
        with open(path, "ab") as fh:
            fh.write(line.encode("utf-8"))
            fh.flush()
            os.fsync(fh.fileno())
    return row


def read_events(plan_id: str, root=None, with_warnings: bool = False):
    path = ledger_path(plan_id, root)
    events: list[dict] = []
    warns: list[str] = []
    if path.is_file():
        for n, raw in enumerate(path.read_text(
                encoding="utf-8", errors="replace").splitlines(), 1):
            if not raw.strip():
                continue
            try:
                events.append(json.loads(raw))
            except ValueError:
                warns.append(f"{path.name} line {n} is not JSON; skipped")
    return (events, warns) if with_warnings else events


def events_for(plan_id: str, unit: str, root=None) -> list[dict]:
    return [e for e in read_events(plan_id, root) if e.get("unit") == unit]


def is_accepted(plan_id: str, root=None) -> bool:
    return any(e.get("event") == "accepted"
               for e in read_events(plan_id, root))


def current_message(plan, unit: str, root=None,
                    events: list[dict] | None = None) -> dict | None:
    """The message the unit's track works from, and so the one a reply
    goes to (an addendum, the `plan drop` message): the unit's latest
    ``sent`` event that has ``retry_of``, or its first ``sent`` event
    when none has; None for a unit with no ``sent`` event. A second
    ``sent`` with no ``retry_of`` is the trace of a double send and is
    never the unit's message (design 12, "The unit's current message").
    ``plan`` is a plan or its id."""
    if events is None:
        events = read_events(_plan_id(plan), root)
    first = retry = None
    for e in events:
        if e.get("event") == "sent" and e.get("unit") == unit:
            if first is None:
                first = e
            if e.get("retry_of"):
                retry = e
    return retry or first


def sent_units(plan_id: str, root=None) -> set[str]:
    """Units with a ``sent`` event that no later ``failed`` has reopened
    for a fresh send (a retry appends another ``sent``)."""
    return {e["unit"] for e in read_events(plan_id, root)
            if e.get("event") == "sent" and e.get("unit")}


def _unit_events(events: list[dict], uid: str) -> list[dict]:
    return [e for e in events if e.get("unit") == uid]


# ── exported units (design 12.1, unit P16) ──────────────────────────────
def delivers_hash(text: str) -> str:
    """The hash of a ``delivers`` text, as the ``sent`` event's ``outside``
    map and the export record keep it."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def export_records(events: list[dict]) -> dict[str, dict]:
    """Each exported unit's export record: its latest ``exported`` or
    ``export_revised`` event."""
    out: dict[str, dict] = {}
    for e in events:
        if e.get("event") in ("exported", "export_revised") and e.get("unit"):
            out[e["unit"]] = e
    return out


def unacked(events: list[dict], uid: str) -> list[str]:
    """The outside ids of the unit's ``blocker_changed`` events that hold it
    and that no ``acked`` has answered, earliest first (ledger line order).
    An event with ``held: false`` was written for a unit that had started:
    it holds nothing."""
    open_: list[str] = []
    for e in events:
        if e.get("unit") != uid:
            continue
        if e.get("event") == "blocker_changed" and e.get("held") is not False:
            if e.get("outside") not in open_:
                open_.append(e.get("outside"))
        elif e.get("event") == "acked" and e.get("outside") in open_:
            open_.remove(e.get("outside"))
    return open_


# ── where a unit's message or followup sits ─────────────────────────────
# @scry.bind unit-own-files~f1be4688 design.plan-format-and-dispatch~ca6b5fd3#4.2 a unit's own files decide its state (unit P23)
# Kept for plan_view (unit P7), which finds a row's links with them;
# they go when it reads unit_files. Nothing here decides a state by them.
_FM_PLAN = re.compile(r"^plan:\s*(\S+)\s*$", re.M)
_FM_UNIT = re.compile(r"^unit:\s*(\S+)\s*$", re.M)


def _blocks(text: str) -> list[dict]:
    """The first two frontmatter blocks: a file's own, and in an
    auto-created followup the consumed message's, which follows it."""
    lines = text.split("\n")
    idx = [i for i, ln in enumerate(lines[:400]) if ln.strip() == "---"][:4]
    if not idx or idx[0] != 0:
        return []
    out = []
    for a, b in zip(idx[0::2], idx[1::2]):
        try:
            d = yaml.safe_load("\n".join(lines[a + 1:b]))
        except yaml.YAMLError:
            d = None
        out.append(d if isinstance(d, dict) else {})
    return out


def _meta(text: str) -> dict:
    blocks = _blocks(text)
    out = {"plan": None, "unit": None, "addendum": False, "msg_id": None,
           "own": blocks[0] if blocks else {}}
    for b in blocks:
        if b.get("plan") and b.get("unit"):
            out.update(plan=str(b["plan"]), unit=str(b["unit"]),
                       addendum=bool(b.get("addendum")),
                       msg_id=str(b["id"]) if b.get("id") else None)
            break
    return out


def followup_meta(path) -> dict:
    """What a message or a followup declares: ``plan``, ``unit``,
    ``addendum`` and ``msg_id`` (the message's ``id:``) from the first
    frontmatter block that has a plan and a unit; ``own`` is the file's
    own (first) block. The one reader of a
    unit's files: ``locate``, the release and ``reflect followup close``
    all go through it, so they agree on whose file a file is."""
    try:
        return _meta(Path(path).read_text(encoding="utf-8",
                                          errors="replace"))
    except OSError:
        return _meta("")


def _homes(track_dir: Path):
    """``(folder holding inbox/ and followup/, wake.lock path or None)``."""
    yield track_dir, track_dir / "wake.lock"
    inst = track_dir / ".instances"
    if inst.is_dir():
        for d in sorted(inst.iterdir()):
            if d.is_dir():
                yield d, d / "wake.lock"


def _pid_alive(lock: Path) -> bool:
    try:
        pid = int(lock.read_text().split()[0])
        os.kill(pid, 0)
        return True
    except (OSError, ValueError, IndexError):
        return False


# the two folders of a track's inbox that hold mail no boot has taken
ROUTING_DIRS = (".routing-n0", ".routing-hold")


def _places(home: Path, track_level: bool):
    """``(state, folder)`` for each place an unread message or an open
    followup can sit under one holder. The two routing folders belong to
    the track's own inbox only (``_route_inbox`` in
    agent/runtime/dispatch.py): ``.routing-hold/`` is mail no instance
    was free to take, ``.routing-n0/`` is mail given to instance 0 that
    its boot has not consumed. An instance's inbox has neither."""
    yield "held", home / "followup" / "blocked-on-trigger"
    yield "active", home / "followup"
    yield "queued", home / "inbox"
    if track_level:
        for r in ROUTING_DIRS:
            yield "queued", home / "inbox" / r


def _holder_files(home: Path, track_level: bool):
    """``(state, path)`` for each unread message and open followup under
    one holder, listed one folder at a time: the next folder is listed
    after the caller has read the files of the one before it."""
    for state, d in _places(home, track_level):
        for f in sorted(d.glob("*.md")) if d.is_dir() else []:
            yield state, f


def _track_files(plan_id: str, track: str, root=None, uid: str | None = None
                 ) -> list[dict]:
    """One walk of a track's holders: every unread message and open
    followup that declares the plan (and ``uid``, when given), as
    ``unit_files`` returns them, each with its ``unit``."""
    tdir = _root(root) / "agent" / "runtime" / "tracks" / track
    out = []
    for home, lock in _homes(tdir):
        inst = int(home.name) if home.parent.name == ".instances" and \
            home.name.isdigit() else None
        live = None
        for state, f in _holder_files(home, home == tdir):
            try:
                text = f.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            # A file that names neither cannot declare them; this
            # only saves the YAML parse of every other file.
            if plan_id not in text or (uid is not None and uid not in text):
                continue
            m = _meta(text)
            if m["plan"] != plan_id or (uid is not None and m["unit"] != uid):
                continue
            if live is None:
                live = _pid_alive(lock)
            out.append({"path": f, "state": state, "track": track,
                        "instance": inst, "addendum": m["addendum"],
                        "own": m["own"], "live": live, "unit": m["unit"]})
    return out


class PlanReading:
    """One reading of a plan: its ledger events, and every unread message
    and open followup that declares it, from one walk of each track a
    unit of the plan names (unit P31). The state functions take it and
    then read nothing from disk, so a row's state, links and holder agree.

    It lasts one call: ``plan_view`` and one row of ``plan_list`` make one
    and drop it. Code that appends to the ledger or moves a file passes
    none, or makes a new one after its write. ``of`` gives the reading of
    another plan (an outside blocker, a dependent), made once and shared
    by every reading that came from this one."""

    def __init__(self, plan: P.Plan, root=None, book: dict | None = None):
        self.plan_id = plan.id
        self.root = root
        self.book = {} if book is None else book
        self.book[plan.id] = self
        self.events = read_events(plan.id, root)
        self._files: dict[str, list[dict]] = {}
        for track in sorted({u.track for u in plan.units if u.track}):
            self.track_files(track)

    def track_files(self, track: str) -> list[dict]:
        if track not in self._files:
            self._files[track] = _track_files(self.plan_id, track, self.root)
        return self._files[track]

    def of(self, plan: P.Plan) -> "PlanReading":
        return self.book.get(plan.id) or PlanReading(plan, self.root,
                                                     self.book)


def read_plan(plan: P.Plan, root=None) -> PlanReading:
    return PlanReading(plan, root)


def _events(plan_id: str, root, reading: PlanReading | None) -> list[dict]:
    return read_events(plan_id, root) if reading is None else reading.events


def unit_files(plan_id: str, uid: str, track: str, root=None,
               reading: PlanReading | None = None) -> list[dict]:
    """Every unread message and open followup under the track's holders
    whose frontmatter declares the plan and the unit, addenda included:
    ``{path, state, track, instance, addendum, own, live, unit}``.
    ``state`` is ``held``, ``active`` or ``queued``; ``addendum`` is true
    for an addendum's file, which is not the unit's own (design 4.2);
    ``live`` says whether the holder's wake.lock names a running process.
    Closed followups and consumed messages are not read."""
    if reading is None:
        return _track_files(plan_id, track, root, uid)
    if reading.plan_id != plan_id:
        raise LedgerError(
            f"a reading of {reading.plan_id} cannot answer for {plan_id}")
    return [f for f in reading.track_files(track) if f["unit"] == uid]


def closed_followups(plan_id: str, uid: str, track: str, root=None
                     ) -> list[dict]:
    """The unit's own followups in a ``followup/.completed/`` folder,
    under every holder of the track: ``{path, instance, msg_id}``.
    ``msg_id`` is the ``id:`` of the message the followup was made from,
    or None when the file holds none. An addendum's followup is not the
    unit's own and is left out (design 4.2). Decides no state: the
    ``not_found`` alarm prints these paths (design 5.4 step 3, unit
    P24)."""
    tdir = _root(root) / "agent" / "runtime" / "tracks" / track
    out = []
    for home, _lock in _homes(tdir):
        inst = int(home.name) if home.parent.name == ".instances" and \
            home.name.isdigit() else None
        d = home / "followup" / ".completed"
        for f in sorted(d.glob("*.md")) if d.is_dir() else []:
            try:
                text = f.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if plan_id not in text or uid not in text:
                continue
            m = _meta(text)
            if m["plan"] != plan_id or m["unit"] != uid or m["addendum"]:
                continue
            out.append({"path": f, "instance": inst, "msg_id": m["msg_id"]})
    return out


def locate(plan_id: str, unit: str, track: str, root=None,
           reading: PlanReading | None = None) -> str | None:
    """``running``, ``held``, ``ready``, ``queued`` or None, from the
    unit's own files only. An addendum's message, and the followup a wake
    makes from it, decide no state (design 4.2)."""
    found: set[str] = set()
    for f in unit_files(plan_id, unit, track, root, reading):
        if f["addendum"]:
            continue
        if f["state"] == "active":
            found.add("running" if f["live"] else "ready")
        else:
            found.add(f["state"])
    for st in ("running", "held", "ready", "queued"):
        if st in found:
            return st
    return None


def _open_dispute(events: list[dict], uid: str) -> dict | None:
    """The unit's ``disputed`` event while no ``dispute_resolved`` follows
    it (design 4.2)."""
    last = None
    for e in _unit_events(events, uid):
        if e.get("event") == "disputed":
            last = e
        elif e.get("event") == "dispute_resolved":
            last = None
    return last


def _state_and_reason(plan: P.Plan, uid: str, root=None,
                      events: list[dict] | None = None,
                      reading: PlanReading | None = None
                      ) -> tuple[str, str | None]:
    """The one place that names a unit's state, with the reason when the
    state is ``held`` for a cause the ledger knows (``disagreement``)."""
    u = plan.unit(uid)
    if u is None:
        raise LedgerError(f"unit {uid} is not in plan {plan.id}")
    if u.dropped:
        return "dropped", None
    if events is None:
        events = _events(plan.id, root, reading)
    mine = [e for e in _unit_events(events, uid)
            if e.get("event") in ("sent", "landed", "failed")]
    last = mine[-1]["event"] if mine else None
    if last in ("landed", "failed"):
        return last, None
    if not any(e.get("event") == "accepted" for e in events):
        return "draft", None
    if u.is_gate:
        return "gate", None
    if last != "sent":
        return "unsent", None
    if _open_dispute(events, uid):
        return "held", "disagreement"
    where = locate(plan.id, uid, u.track, root, reading) or "sent"
    if where == "held" and unacked(events, uid):
        return "held", "blocker_changed"
    return where, None


def unit_state(plan: P.Plan, uid: str, root=None,
               reading: PlanReading | None = None) -> str:
    return _state_and_reason(plan, uid, root, reading=reading)[0]


def _outside_entry(ref: str, doc: str, ouid: str, resolver, root,
                   reading: PlanReading | None = None) -> dict:
    """What one outside blocker looks like to a view: the outside plan's
    state and whether the named unit has landed (design 12.1)."""
    entry = {"ref": ref, "plan": doc, "unit": ouid, "plan_title": None,
             "plan_state": "unreadable", "unit_state": None,
             "landed": False, "label": ""}
    try:
        oplan = resolver(doc)
        entry["plan_title"] = oplan.title
        other = None if reading is None else reading.of(oplan)
        entry["plan_state"] = plan_state(oplan, root, reading=other)
        entry["unit_state"] = unit_state(oplan, ouid, root, other) \
            if oplan.unit(ouid) else None
        entry["landed"] = entry["unit_state"] == "landed"
    except (P.PlanLookupError, LedgerError):
        pass
    name = entry["plan_title"] or doc
    entry["label"] = ("landed" if entry["landed"] else
                      f"waiting on plan {name} ({entry['plan_state']})")
    return entry


def unit_detail(plan: P.Plan, uid: str, root=None, resolver=None,
                reading: PlanReading | None = None) -> dict:
    """``unit_state`` plus what a view shows beside it: ``reason``
    (``disagreement`` for an open dispute, ``blocker_changed`` with
    ``reason_ref``, the qualified id of the earliest unacknowledged outside
    unit) and, for each outside blocker, the outside plan's state.
    ``resolver`` is ``plan.make_resolver(root)`` when not given."""
    state, reason = _state_and_reason(plan, uid, root, reading=reading)
    outside = []
    refs = P.outside_blockers(plan, uid)
    if refs:
        if resolver is None:
            resolver = P.make_resolver(_root(root))
        outside = [_outside_entry(f"{d}#{o}", d, o, resolver, root,
                                  reading)
                   for d, o in refs]
    ref = None
    if reason == "blocker_changed":
        ref = unacked(_events(plan.id, root, reading), uid)[0]
    return {"unit": uid, "state": state, "reason": reason,
            "reason_ref": ref, "outside": outside}


def _plan_id(plan) -> str:
    return plan if isinstance(plan, str) else plan.id


def plan_pin(plan, root=None) -> dict | None:
    """``design_commit`` and ``design_path`` of the latest ``accepted`` or
    ``revised`` event, or None when that event wrote none (design 4.1)."""
    last = None
    for e in read_events(_plan_id(plan), root):
        if e.get("event") in ("accepted", "revised"):
            last = e
    if last is None or not last.get("design_commit"):
        return None
    return {"design_commit": last["design_commit"],
            "design_path": last.get("design_path")}


def _parse_at(at) -> datetime | None:
    try:
        return datetime.strptime(str(at), "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc)
    except ValueError:
        return None


def escalation(events: list[dict], uid: str) -> dict | None:
    """The ``dispute_escalated`` event of the unit's open dispute: the
    latest one after its ``disputed`` event (design 5.6.4). None when the
    unit has no open dispute or the owner has not escalated it. The one
    place that decides "escalated": an escalated dispute waits on a
    numbered question, so it raises no alarm and does not stall the plan."""
    last = None
    for e in _unit_events(events, uid):
        if e.get("event") in ("disputed", "dispute_resolved"):
            last = None
        elif e.get("event") == "dispute_escalated":
            last = e
    return last if _open_dispute(events, uid) else None


def open_disputes(plan: P.Plan, root=None, now: datetime | None = None,
                  reading: PlanReading | None = None) -> list[dict]:
    """The open ``disputed`` event of each live unit, each with
    ``age_minutes``, ``escalated`` and, once the owner has escalated it,
    ``question``."""
    now = now or datetime.now(tz=timezone.utc)
    events = _events(plan.id, root, reading)
    out = []
    for u in plan.units:
        if u.dropped:
            continue
        ev = _open_dispute(events, u.id)
        if ev is None:
            continue
        at = _parse_at(ev.get("at"))
        age = (now - at).total_seconds() / 60 if at else 0.0
        esc = escalation(events, u.id)
        out.append({**ev, "age_minutes": age, "escalated": esc is not None,
                    "question": (esc or {}).get("question")})
    return out


def unit_states(plan: P.Plan, root=None,
                reading: PlanReading | None = None) -> dict[str, str]:
    return {u.id: unit_state(plan, u.id, root, reading) for u in plan.units}


def draft_blockers(plan: P.Plan, uid: str, root=None, resolver=None,
                   reading: PlanReading | None = None) -> list[dict]:
    """The outside blockers of a unit whose plan has no ``accepted``
    event, as ``{plan, plan_title, unit}`` (design 12.1). A plan that
    cannot be read is left out; `plan check` refuses it."""
    refs = P.outside_blockers(plan, uid)
    if not refs:
        return []
    if resolver is None:
        resolver = P.make_resolver(_root(root))
    out = []
    for doc, ouid in refs:
        try:
            oplan = resolver(doc)
        except P.PlanLookupError:
            continue
        accepted = is_accepted(oplan.id, root) if reading is None else any(
            e.get("event") == "accepted" for e in reading.of(oplan).events)
        if not accepted:
            out.append({"plan": oplan.id, "plan_title": oplan.title,
                        "unit": ouid})
    return out


def open_alarm(plan: P.Plan, root=None,
               reading: PlanReading | None = None) -> dict | None:
    """The last ``alarm`` event of a cause, while that cause still holds.
    An alarm with no ``cause`` is the send alarm (unsent or failed
    units); ``draft_blocker`` holds while a named unit still waits on a
    draft plan; ``dispute`` while a named dispute is open and has not
    been escalated to the originator; ``not_found`` while a named unit
    is still ``sent``, which is sent with its own files found nowhere;
    ``not_released`` while a named unit is still held with no open
    dispute."""
    events = _events(plan.id, root, reading)
    last: dict[str, dict] = {}
    for e in events:
        if e.get("event") == "alarm":
            last[e.get("cause") or "send"] = e
    if not last:
        return None
    st = unit_states(plan, root, reading)
    a = last.get("send")
    if a and any(st.get(x) in ("unsent", "failed")
                 for x in a.get("units", [])):
        return a
    a = last.get("draft_blocker")
    if a and any(st.get(x) not in ("landed", "failed", "dropped")
                 and plan.unit(x) is not None
                 and draft_blockers(plan, x, root, reading=reading)
                 for x in a.get("units", [])):
        return a
    a = last.get("dispute")
    if a:
        still = {str(d.get("dispute")) for u in plan.units
                 for d in [_open_dispute(events, u.id)]
                 if d and escalation(events, u.id) is None}
        if still & set(a.get("disputes", [])):
            return a
    a = last.get("not_found")
    if a and any(st.get(x) == "sent" for x in a.get("units", [])):
        return a
    a = last.get("not_released")
    if a and any(st.get(x) == "held" and not _open_dispute(events, x)
                 for x in a.get("units", [])):
        return a
    return None


def plan_state(plan: P.Plan, root=None, now: datetime | None = None,
               reading: PlanReading | None = None) -> str:
    events = _events(plan.id, root, reading)
    if not any(e.get("event") == "accepted" for e in events):
        return "draft"
    st = unit_states(plan, root, reading)
    live = [s for u, s in st.items() if s != "dropped"]
    if live and all(s == "landed" for s in live):
        return "complete"
    if "failed" in live or open_alarm(plan, root, reading):
        return "stalled"
    if any(d["age_minutes"] > DISPUTE_STALL_MINUTES
           and not d["escalated"]
           for d in open_disputes(plan, root, now, reading)):
        return "stalled"
    return "accepted"
