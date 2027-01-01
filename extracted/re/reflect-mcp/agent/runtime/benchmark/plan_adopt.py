# <!-- @scry.entry
# id: code.benchmark-plan-adopt~4d666b4a
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:plan"
#   - "plan"
#   - "topic:planning-pass"
#   - "planning-pass"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:deliverable-records"
#   - "deliverable-records"
#   - "kind:code"
#   - "code"
# summary: >
#   Plan adoption: the one function that turns a plan unit into its
#   benchmark deliverable, by code and with no planner model call (unit
#   P14 of design.plan-format-and-dispatch~ca6b5fd3, section 4.4).
#   adopt() opens one deliverable and one task from the plan block
#   (title, category, the section's Acceptance paragraph, estimate_model
#   plan-adopt, extras plan and plan_unit) and appends `adopted` to the
#   plan ledger; for a unit already adopted it links a later message and
#   counts it by the lifecycle state rule, except an addendum whose
#   unit_hash equals the unit's earlier sent or addendum event. A later
#   message of a unit never adopted is left to the planner's model call.
#   Callers: the dispatcher's planning commit (inbox messages) and the
#   plan sweep's step 7 (held units). Also: plan adopt, adopt_message,
#   adopt_held, route, acceptance_text, adopted event, plan directive
#   deliverable, held unit deliverable, plan_unit extras, no model call.
# rationale: >
#   A plan unit is the declaration of one deliverable before it exists.
#   Without adoption the planner's model invents a second name, category
#   and task list for it, and a held unit has no record to hold an
#   estimate.
# applies: >
#   changing how a plan directive gets its deliverable, debugging a unit
#   that shows a dash for its estimate, adding a caller of adopt, reading
#   an `adopted` event in a plan ledger
# seeded_questions:
#   - "How does a plan unit get its benchmark deliverable?"
#   - "Which code writes the adopted event in a plan ledger?"
#   - "Why did a plan addendum count a reopen?"
#   - "plan adopt held unit sweep step 7"
# implements:
#   - "design.plan-format-and-dispatch~ca6b5fd3"
# @scry.entry.end -->
"""Plan adoption (plan design 4.4): a plan unit becomes one deliverable.

The rule, for a message with ``plan:`` and ``unit:`` in its frontmatter:

1. The ledger has an ``adopted`` event for the unit and that deliverable
   exists. A message already linked writes nothing. An addendum whose
   ``unit_hash`` equals the unit's previous ``sent`` or ``addendum``
   event (the latest one whose ``msg_id`` is not the message's own) is
   linked and counts nothing. Any other message is linked and counted
   by the state rule (``apply_correction``).
2. No ``adopted`` event, and the message is not the one named by the
   unit's first ``sent`` event: nothing is opened or written, and the
   planning pass handles the message with its model call.
3. Otherwise a deliverable and its one task are opened from the plan
   block and ``adopted`` is appended to the plan's ledger.

Everything is read and written inside one ``BEGIN IMMEDIATE``
transaction on the scry database, so two callers cannot both open.
"""
# @scry.bind plan-adopt-impl~4d666b4a design.plan-format-and-dispatch~ca6b5fd3#P14
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agent.lib import plan as P
from agent.lib import plan_ledger as L
from agent.runtime.benchmark import bmk9_planning_pass as bmk9
from agent.runtime.benchmark.bmk2_lifecycle import (
    ROLE_PLANNING_PASS,
    apply_correction,
    open_deliverable,
    open_task,
    record_inbox_linkage,
)
from agent.runtime.benchmark.records import Records
from agent.runtime.benchmark.record_ledger import tracks_root_for
from agent.runtime.holders import first_frontmatter

# Written to estimate_model: no planning model ran (design 4.4).
ESTIMATE_MODEL = "plan-adopt"
BY = "plan-adopt"


class AdoptError(RuntimeError):
    """The unit could not be adopted now. The caller tries again later."""


@dataclass
class AdoptResult:
    # opened | linked | counted | already | model
    action: str
    plan: str
    unit: str
    deliverable_id: str | None = None
    task_id: str | None = None
    # The opened record, for the wake's plan block (action == "opened").
    planned: Any = None


def _clean(value: str) -> str:
    return (value or "").strip().strip("'\"").strip()


def declaration(text: str) -> dict[str, Any] | None:
    """The plan declaration of a message, or None when it has none."""
    fm = first_frontmatter(text or "")
    plan, unit = _clean(fm.get("plan", "")), _clean(fm.get("unit", ""))
    if not plan or not unit:
        return None
    return {
        "plan": plan, "unit": unit, "id": _clean(fm.get("id", "")),
        "addendum": _clean(fm.get("addendum", "")).lower() == "true",
        "unit_hash": _clean(fm.get("unit_hash", "")),
    }


def _unit_events(plan_id: str, unit: str, root: Path) -> list[dict]:
    return [e for e in L.read_events(plan_id, root) if e.get("unit") == unit]


def _is_first_message(events: list[dict], msg_id: str) -> bool:
    first = next((e for e in events if e.get("event") == "sent"), None)
    return bool(msg_id) and first is not None and first.get("msg_id") == msg_id


def _previous_hash(events: list[dict], msg_id: str) -> str | None:
    """The hash of the latest ``sent`` or ``addendum`` event of the unit
    whose ``msg_id`` is not ``msg_id``. The send path appends a message's
    own event as soon as the file is written, so that one is skipped."""
    for e in reversed(events):
        if e.get("event") in ("sent", "addendum") \
                and e.get("msg_id") != msg_id:
            return e.get("unit_hash")
    return None


def route(text: str, root: Path) -> str | None:
    """How the planning pass handles a message: None (no declaration),
    ``adopt`` (by code) or ``model`` (rule 2). Reads the plan ledger and
    writes nothing. A ledger that cannot be read answers ``adopt``, so
    the failure shows at the adoption and is retried."""
    decl = declaration(text)
    if decl is None:
        return None
    try:
        events = _unit_events(decl["plan"], decl["unit"], Path(root))
    except Exception:  # noqa: BLE001
        return "adopt"
    if any(e.get("event") == "adopted" for e in events):
        return "adopt"
    return "adopt" if _is_first_message(events, decl["id"]) else "model"


def opens_first(text: str, root: Path) -> bool:
    """True when the message is the first message of a unit that has no
    ``adopted`` event: the one case the dispatcher adopts before the
    lifecycle reconcile and before any model call, and also for a holder
    in a planning back-off (design 4.4, unit P20). Opening a record from
    the plan block needs neither a model nor current deliverable states.
    Reads the plan ledger and writes nothing. A message with no
    declaration, a later message of the unit, a unit with an ``adopted``
    event (rule 1 counts by the deliverable's state, so it waits for the
    reconcile) and a ledger that cannot be read all answer False."""
    decl = declaration(text)
    if decl is None:
        return False
    try:
        events = _unit_events(decl["plan"], decl["unit"], Path(root))
    except Exception:  # noqa: BLE001
        return False
    if any(e.get("event") == "adopted" for e in events):
        return False
    return _is_first_message(events, decl["id"])


def acceptance_text(plan: P.Plan, uid: str) -> str:
    """The unit's acceptance check: the paragraph of its section that
    starts with "Acceptance", whole; else ``delivers``; else ``title``."""
    para: list[str] = []
    for line in P.section_text(plan, uid).splitlines() + [""]:
        if line.strip():
            para.append(line)
            continue
        if para and para[0].lstrip().startswith("Acceptance"):
            return "\n".join(para).strip()
        para = []
    u = plan.unit(uid)
    return u.delivers_text() if u else ""


def _linked(extras: dict, path: str) -> bool:
    return any(isinstance(m, dict) and m.get("msg_path") == path
               for m in (extras.get("inbox_messages") or []))


def _load_unit(plan_id: str, unit_id: str, root: Path):
    path = P.resolve_design(plan_id, root)
    if path is None:
        raise AdoptError(f"no document with the marker id {plan_id}")
    plan = P.parse_plan(path)
    unit = plan.unit(unit_id)
    if unit is None or unit.dropped or unit.is_gate or not unit.track:
        raise AdoptError(f"{plan_id}#{unit_id} is not a unit with a track")
    if unit.category not in P.CATEGORIES:
        raise AdoptError(f"{plan_id}#{unit_id}: category {unit.category!r} "
                         "is not a benchmark category")
    return plan, unit


def _open(w, plan_id: str, unit_id: str, root: Path, db_path: Path,
          link_path: str, msg_at: str, queue_depth: int) -> AdoptResult:
    """Rule 3: one deliverable and its one task, from the plan block."""
    from agent.lib.version import running_version
    from agent.lib.wake_model import track_work_model

    plan, unit = _load_unit(plan_id, unit_id, root)
    acceptance = acceptance_text(plan, unit_id)
    now = bmk9._now_iso()
    did = bmk9._make_scry_id("deliverable", unit.title,
                             salt=f"plan:{plan_id}#{unit_id}")
    tid = bmk9._make_scry_id("task", unit.title, salt=f"{did}:0")
    est = dict(
        category=unit.category, model=ESTIMATE_MODEL,
        reflect_version=running_version(), declared_at=now,
        queue_depth=queue_depth, db_path=db_path, track=unit.track,
        work_model=track_work_model(
            root / "agent" / "runtime" / "tracks" / unit.track))
    common = {"category": unit.category, "owning_track": unit.track,
              "verified_done": False, "reopen_count": 0, "rework_count": 0}
    d_extras = bmk9._apply_estimation(
        extras={**common, "planning_cost_usd": 0.0, "inbox_messages": [],
                "plan": plan_id, "plan_unit": unit_id},
        kind="deliverable", **est)
    d_extras = open_deliverable(ROLE_PLANNING_PASS, d_extras)
    d_extras = record_inbox_linkage(
        extras=d_extras, msg_path=link_path, linked_at=now, msg_at=msg_at,
        is_correction=False)
    t_extras = open_task(bmk9._apply_estimation(
        extras={**common, "deliverable_id": did}, kind="task", **est))

    def row(doc_id, kind, extras):
        return {"id": doc_id, "kind": kind, "summary": unit.title,
                "status": "active", "weight": 0.7, "extras": extras,
                "created_at": now, "updated_at": now}

    if not w.insert(row(did, "deliverable", d_extras), "declare", BY):
        # The record is there and the plan's ledger did not say so: an
        # earlier adoption stopped before its `adopted` event.
        current = w.records.extras(did)
        if current is not None and not _linked(current, link_path):
            w.update(did, record_inbox_linkage(
                extras=current, msg_path=link_path, linked_at=now,
                msg_at=msg_at, is_correction=False), "link", BY)
        d_extras = w.records.extras(did) or d_extras
    w.insert(row(tid, "task", t_extras), "declare", BY)
    # Still under the write lock, so the next adopter sees both.
    L.append_event(plan_id, {"event": "adopted", "by": BY, "unit": unit_id,
                             "deliverable_id": did}, root=root)
    task = bmk9.PlannedTask(
        scry_id=tid, deliverable_id=did, extras=t_extras,
        summary=unit.title, acceptance_check=acceptance)
    planned = bmk9.PlannedDeliverable(
        scry_id=did, summary=unit.title, extras=d_extras, tasks=[task],
        inbox_item_path=link_path, acceptance_check=acceptance)
    return AdoptResult("opened", plan_id, unit_id, did, tid, planned)


def _adopt_locked(w, plan_id, unit_id, root, db_path,
                  decl, link_path, msg_at, queue_depth) -> AdoptResult:
    events = _unit_events(plan_id, unit_id, root)
    adopted = [e for e in events
               if e.get("event") == "adopted" and e.get("deliverable_id")]
    did = adopted[-1]["deliverable_id"] if adopted else None
    current = w.records.extras(did) if did else None
    if current is not None:                                   # rule 1
        if decl is None or _linked(current, link_path):
            return AdoptResult("already", plan_id, unit_id, did)
        unchanged = bool(
            decl["addendum"] and decl["unit_hash"]
            and decl["unit_hash"] == _previous_hash(events, decl["id"]))
        now = bmk9._now_iso()
        merged = dict(current) if unchanged else apply_correction(current)
        merged = record_inbox_linkage(
            extras=merged, msg_path=link_path, linked_at=now, msg_at=msg_at,
            is_correction=not unchanged)
        w.update(did, merged, "link" if unchanged else "correction", BY)
        return AdoptResult("linked" if unchanged else "counted",
                           plan_id, unit_id, did)
    if decl is not None and not adopted \
            and not _is_first_message(events, decl["id"]):    # rule 2
        return AdoptResult("model", plan_id, unit_id)
    return _open(w, plan_id, unit_id, root, db_path,
                 link_path, msg_at, queue_depth)              # rule 3


def adopt(plan_id: str, unit_id: str, *, root: Path,
          db_path: Path | None = None, message: Any = None,
          link_path: str | None = None, msg_at: str = "",
          queue_depth: int = 0) -> AdoptResult:
    """Adopt one unit. The one function both callers use.

    ``message`` is the inbox message (an ``InboxItemRef``) when the
    planning pass calls. The sweep has no message: it passes the path to
    link (``link_path``) and its time. Raises on any failure and leaves
    the database as it was; calling again with the same unit and message
    writes nothing more.
    """
    root = Path(root)
    if db_path is None:
        from agent.lib.scry_path import resolve_project_db
        db_path = resolve_project_db(root)
    db_path = Path(db_path)
    if not db_path.exists():
        raise AdoptError(f"scry db not found: {db_path}")
    decl = None
    if message is not None:
        decl = declaration(message.text)
        if decl is None or (decl["plan"], decl["unit"]) != (plan_id, unit_id):
            raise AdoptError(f"{message.path} does not declare "
                             f"{plan_id}#{unit_id}")
        link_path, msg_at = message.path, message.msg_at
    if not link_path:
        raise AdoptError(f"{plan_id}#{unit_id}: no message or path to link")
    ledger_root = tracks_root_for(db_path)
    if (root / "agent" / "runtime" / "tracks").is_dir():
        ledger_root = root / "agent" / "runtime" / "tracks"
    with Records.at(ledger_root).write() as w:
        result = _adopt_locked(
            w, plan_id, unit_id, root, db_path, decl,
            str(link_path), msg_at or "", queue_depth)
    return result


def adopt_message(item: Any, *, root: Path, db_path: Path | None = None,
                  queue_depth: int = 0) -> AdoptResult:
    """Adopt the unit an inbox message declares (the planning pass)."""
    decl = declaration(item.text)
    if decl is None:
        raise AdoptError(f"{item.path} declares no plan unit")
    return adopt(decl["plan"], decl["unit"], root=root, db_path=db_path,
                 message=item, queue_depth=queue_depth)


# ── held units (the plan sweep, design 5.4 step 7) ──────────────────────
def _consumed_copy(track_dir: Path, msg_id: str, day: str) -> Path | None:
    """The unit's message as held delivery left it in ``inbox/.consumed/``
    of the track or one of its instances: the file whose frontmatter
    ``id:`` is ``msg_id``. Files named for the day it was sent are read
    first, then the rest."""
    if not msg_id:
        return None
    files: list[Path] = []
    for home, _lock in L._homes(track_dir):
        files.extend(sorted((home / "inbox" / ".consumed").glob("*.md")))
    todays = [f for f in files if day and f.name.startswith(day)]
    for f in todays + [f for f in files if f not in set(todays)]:
        try:
            with open(f, "r", encoding="utf-8", errors="replace") as fh:
                head = fh.read(4000)
        except OSError:
            continue
        if _clean(first_frontmatter(head).get("id", "")) == msg_id:
            return f
    return None


def _held_link(events: list[dict], held: dict, root: Path
               ) -> tuple[str, str]:
    """``(path to link, its time)`` for a held unit: the copy of its
    message in ``inbox/.consumed/``, else the followup the ``held`` event
    names."""
    from agent.runtime import inbox_received

    sent = next((e for e in events if e.get("event") == "sent"), None) or {}
    track = sent.get("track") or ""
    if track:
        copy = _consumed_copy(
            root / "agent" / "runtime" / "tracks" / track,
            sent.get("msg_id") or "", str(sent.get("at") or "")[:10])
        if copy is not None:
            text = copy.read_text(encoding="utf-8", errors="replace")
            return str(copy), inbox_received.received_at(copy, text) or ""
    followup = held.get("followup")
    if not followup:
        raise AdoptError("the held event names no followup and the "
                         "message copy was not found")
    path = Path(followup)
    return (str(path if path.is_absolute() else root / path),
            str(sent.get("at") or held.get("at") or ""))


def adopt_held(plan_id: str, root: Path, db_path: Path | None = None
               ) -> tuple[list[str], list[str]]:
    """Adopt each unit of a plan that has a ``held`` event, no
    ``released`` event after it and no ``adopted`` event. Returns
    ``(adopted, errors)`` as ``<plan>#<unit>`` strings. Never raises: a
    unit that fails is tried again on the next sweep. A unit released
    with no ``adopted`` event is left alone, because an estimate declared
    after the work started is not an estimate."""
    root = Path(root)
    done: list[str] = []
    errors: list[str] = []
    try:
        by_unit: dict[str, list[dict]] = {}
        for e in L.read_events(plan_id, root):
            if e.get("unit"):
                by_unit.setdefault(e["unit"], []).append(e)
    except Exception as exc:  # noqa: BLE001
        return done, [f"{plan_id}: adopt: {type(exc).__name__}: {exc}"]
    for uid, events in by_unit.items():
        names = [e.get("event") for e in events]
        if "held" not in names or "adopted" in names:
            continue
        last_held = len(names) - 1 - names[::-1].index("held")
        if "released" in names[last_held + 1:]:
            continue
        try:
            link, msg_at = _held_link(events, events[last_held], root)
            res = adopt(plan_id, uid, root=root, db_path=db_path,
                        link_path=link, msg_at=msg_at)
            if res.action == "opened":
                done.append(f"{plan_id}#{uid}")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{plan_id}#{uid}: adopt: "
                          f"{type(exc).__name__}: {exc}")
    return done, errors
