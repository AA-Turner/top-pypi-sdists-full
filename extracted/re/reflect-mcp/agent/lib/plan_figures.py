# @scry.entry
# id: code.plan-figures~e2cd0045
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:plan", "plan", "topic:benchmark", "benchmark", "plan-figures", "estimate", "eta", "kind:code", "code"]
# summary: >
#   The estimate, ETA and actual cost a plan view shows. Each unit's figures
#   are read, read-only, from the benchmark deliverable its `adopted` event
#   names; a draft plan's estimate is the engine's preview. The plan's sums
#   say how many units they cover, and its ETA is the longest chain of
#   unfinished units from the time of the view. A unit's ETA is that chain
#   ending at the unit, worked out at each view; the record's estimate_eta is
#   not shown (question 1203), and a landed unit has none. An ETA says "at
#   least" and why when anything it waits on has no known time; "reopened"
#   counts rework only. Also: plan_figures, critical path, "$41 for 14 of 19 units", at
#   least, at_least_why, past its estimate, gate is open, unanswered
#   question, unit has failed, unit is disputed, preview, landed reopened once, rework_count, deliverable
#   estimate_eta, P15, P34.
# rationale: >
#   The CLI, the Plans page and the in-document renderer print the same
#   figures; none of them computes one or reads a deliverable itself
#   (design.plan-format-and-dispatch~ca6b5fd3, section 4.4, units P15, P34).
# applies: changing a plan's estimate or ETA rule, adding a figure to a plan card, debugging a dash on a plan unit
# seeded_questions:
#   - "How is a plan's ETA computed?"
#   - "Why did a plan unit's ETA change between two views?"
#   - "Why does a plan unit show a dash for its estimate?"
#   - "What does 'for 14 of 19 units' count?"
#   - "plan estimate critical path at least"
#   - "Why does a plan's ETA say at least?"
# @scry.entry.end
"""Estimate, ETA and actual cost of a plan and its units (plan design 4.4).

Everything here is read-only. No deliverable is written, and no
``estimate_eta`` is edited or shown: the plan's ETA and each unit's are
worked out at each view.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent.lib import display_zone
from agent.lib import plan as P
from agent.lib import plan_ledger as L

# A unit in one of these states has no work left.
_DONE = ("landed", "dropped")


def adopted_ids(events: list[dict]) -> dict[str, str]:
    """Unit id -> the deliverable of its latest ``adopted`` event."""
    out: dict[str, str] = {}
    for e in events:
        if e.get("event") == "adopted" and e.get("deliverable_id"):
            out[str(e.get("unit"))] = str(e["deliverable_id"])
    return out


def read_records(root: Path, ids) -> dict[str, dict]:
    """Deliverable id -> its extras, from the benchmark ledgers. A record
    that cannot be read is left out, and the view then shows dashes."""
    from agent.runtime.benchmark.records import Records

    out = {}
    try:
        held = Records.open(Path(root))
        for did in sorted(set(ids)):
            data = held.extras(did)
            if data is not None:
                out[did] = data
    except OSError:
        return {}
    return out


def _preview(root: Path, unit: P.Unit, cache: dict) -> dict:
    """The estimate unit P14's read-only call gives a unit that has no
    deliverable yet."""
    from agent.lib.wake_model import track_work_model
    from agent.runtime.benchmark.bmk8_estimation import preview_estimate

    model = track_work_model(root / "agent" / "runtime" / "tracks"
                             / str(unit.track))
    key = (unit.category, model)
    if key not in cache:
        db = P._scry_db(root)
        try:
            cache[key] = {} if db is None else preview_estimate(
                unit.category, model, db_path=db)
        except OSError:
            cache[key] = {}
    return cache[key]


def money(value: float) -> str:
    return f"${value:,.0f}" if value >= 10 else f"${value:.2f}"


def span(minutes: float) -> str:
    m = int(round(minutes))
    if m < 60:
        return f"{m} min"
    h, m = divmod(m, 60)
    return f"{h:,} h {m} min" if m else f"{h:,} h"


def _when(iso: str) -> str:
    """The time in the reader's zone on a dashboard request
    ("Dec 24, 5:58 AM MST"), else ``2026-12-24 12:58Z``; a browser
    shows ``at`` in local time."""
    t = _parse(iso)
    return display_zone.stamp(t) if t else iso


def _parse(iso) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _join(*parts) -> str:
    return ", ".join(p for p in parts if p)


def _estimate(record: dict, preview: bool) -> dict | None:
    cost = record.get("estimate_cost_usd")
    turns = record.get("estimate_turns")
    wall = record.get("estimate_wall_clock_min")
    if cost is None and wall is None:
        return None
    text = _join(None if cost is None else money(cost),
                 None if wall is None else span(wall))
    return {"cost_usd": cost, "turns": turns, "wall_clock_min": wall,
            "preview": preview,
            "text": f"preview {text}" if preview else text}


def _actual(record: dict) -> dict | None:
    cost = record.get("actual_cost_usd")
    wall = record.get("actual_wall_clock_min")
    if cost is None and wall is None:
        return None
    return {"cost_usd": cost, "turns": record.get("actual_turns"),
            "wall_clock_min": wall,
            "text": _join(None if cost is None else money(cost),
                          None if wall is None else span(wall))}


def reopened_label(times: int) -> str:
    """``landed, reopened once`` from the deliverable's rework count."""
    word = {1: "once", 2: "twice"}.get(times, f"{times} times")
    return f"landed, reopened {word}"


def _wall(record: dict | None):
    return (record or {}).get("estimate_wall_clock_min")


def _ran(record: dict | None, state: str, now: datetime) -> float:
    """Minutes a running unit has run; 0 for any other."""
    started = _parse((record or {}).get("started_at") or "")
    if state != "running" or not started:
        return 0.0
    return (now - started).total_seconds() / 60


def _left(record: dict | None, state: str, now: datetime) -> float:
    """Minutes left of one unfinished unit of work: its estimate, less the
    time it has run when it is running, not below zero. With no estimate it
    adds nothing."""
    wall = _wall(record)
    if wall is None:
        return 0.0
    return max(float(wall) - _ran(record, state, now), 0.0)


# What has no known time, in the order the words list it.
_UNKNOWN = (
    ("no_estimate", "unit has no estimate", "units have no estimate"),
    ("overrun", "unit is past its estimate", "units are past their estimate"),
    ("gate", "gate is open", "gates are open"),
    ("question", "question is unanswered", "questions are unanswered"),
    ("failed", "unit has failed", "units have failed"),
    ("disputed", "unit is disputed", "units are disputed"))


def _why(unknown: set) -> str:
    """Why an ETA is a lower bound, with counts; "" when it is not.
    ``unknown`` holds ``(kind, which)`` pairs."""
    counts = Counter(kind for kind, _ in unknown)
    return _join(*(f"{counts[k]} {one if counts[k] == 1 else many}"
                   for k, one, many in _UNKNOWN if counts[k]))


def _chains(plan: P.Plan, records: dict, states: dict, disputed: set,
            outside: dict, qstates: dict | None, resolver, root: Path,
            now: datetime, reading: L.PlanReading):
    """``chain(uid) -> (minutes, unknown)``: the longest chain of unfinished
    units along ``blocked_by`` that ends with ``uid``, counted from ``now``,
    and everything it waits on (itself included) that has no known time: no
    estimate, an estimate it has run past, a gate a person has to land, an
    unanswered question, or a failed or ``disputed`` unit, which waits on a
    person. An outside blocker that has not landed adds its own time left."""
    theirs: dict[str, tuple[dict, dict]] = {}

    def outside_record(o: dict) -> dict | None:
        pid, uid = o["plan"], o["unit"]
        if pid not in theirs:
            try:
                # The view's own reading of that plan, not a second one.
                ids = adopted_ids(reading.of(resolver(pid)).events)
            except (P.PlanLookupError, L.LedgerError, ValueError):
                ids = {}
            theirs[pid] = (ids, read_records(root, ids.values()))
        ids, found = theirs[pid]
        return found.get(ids.get(uid))

    memo: dict[str, tuple[float, set]] = {}

    def chain(uid: str) -> tuple[float, set]:
        if uid in memo:
            return memo[uid]
        if states.get(uid) in _DONE:
            memo[uid] = (0.0, set())
            return memo[uid]
        u = plan.unit(uid)
        waited = [o for o in outside.get(uid) or [] if not o.get("landed")]
        unknown: set = set()

        def look(key, record: dict | None, state: str) -> None:
            if _wall(record) is None:
                unknown.add(("no_estimate", key))
            elif _ran(record, state, now) > float(_wall(record)):
                unknown.add(("overrun", key))

        # Nobody is building a failed or disputed unit, so its estimate,
        # there or not, does not say when it ends.
        for o in waited:
            key = (o["plan"], o["unit"])
            if o.get("unit_state") == "failed":
                unknown.add(("failed", key))
            else:
                look(key, outside_record(o), o.get("unit_state") or "")
        if not (u.is_gate and u.auto):      # an auto gate lands by itself
            if u.is_gate:
                unknown.add(("gate", uid))
            elif states.get(uid) == "failed":
                unknown.add(("failed", (plan.id, uid)))
            elif uid not in disputed:
                look((plan.id, uid), records.get(uid), states.get(uid, ""))
            # An unreadable registry shows no question as answered.
            unknown.update(("question", int(n)) for n in u.blocked_by_question
                           if (qstates or {}).get(int(n)) != "answered")
        if uid in disputed:
            unknown.add(("disputed", uid))
        before = [_left(outside_record(o), o.get("unit_state") or "", now)
                  for o in waited]
        for b in P.blockers(plan, uid):
            minutes, more = chain(b)
            before.append(minutes)
            unknown |= more
        # A gate is not work: it adds no time.
        own = 0.0 if u.is_gate \
            else _left(records.get(uid), states.get(uid, ""), now)
        memo[uid] = (max(before, default=0.0) + own, unknown)
        return memo[uid]

    return chain


def _later(now: datetime, minutes: float) -> str:
    return (now + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _unit_eta(minutes: float, unknown: set, now: datetime) -> dict | None:
    """One unit's ETA by the plan's rule, over what that unit waits on.
    None when it is a lower bound and nothing it waits on adds time."""
    why = _why(unknown)
    if why and not minutes:
        return None
    at = _later(now, minutes)
    return {"at": at, "at_least": bool(why), "at_least_why": why,
            "text": f"at least {_when(at)}" if why else _when(at)}


def _plan_eta(plan: P.Plan, states: dict, chain, now: datetime,
              preview: bool) -> dict:
    """The end of the critical path. It is a lower bound ("at least") when
    anything unfinished, on the longest chain or not, has no known time."""
    open_units = [u for u in P.live_units(plan)
                  if states.get(u.id) not in _DONE]
    ends = [chain(u.id) for u in open_units]
    minutes = max((m for m, _ in ends), default=0.0)
    why = _why(set().union(*(unknown for _, unknown in ends)))
    out = {"at": None, "minutes": None, "in_text": None,
           "at_least": bool(why), "at_least_why": why, "preview": preview,
           "text": "-"}
    suffix = f": {why}" if why else ""
    # No work left, or nothing on the path adds time: no time to say.
    if not open_units or (why and not minutes):
        out["text"] += suffix
        return out
    iso = _later(now, minutes)
    text = f"{_when(iso)} (in {span(minutes)})"
    if why:
        text = f"at least {text}"
    if preview:
        text = f"preview {text}"
    out.update(at=iso, minutes=int(round(minutes)), in_text=span(minutes),
               text=text + suffix)
    return out


def of_plan(plan: P.Plan, root: Path, reading: L.PlanReading, details: dict,
            plan_state: str, now: datetime, resolver,
            qstates: dict | None = None
            ) -> tuple[dict[str, dict], dict]:
    """``(per unit, plan totals)``. ``details`` is ``unit_detail`` of each
    unit. A unit: ``estimate``, ``eta``, ``actual_cost`` (each None where
    there is nothing to show) and ``reopened``. The plan: the same three,
    each with its ``text``."""
    draft = plan_state == "draft"
    work = [u for u in P.live_units(plan) if not u.is_gate]
    ids = adopted_ids(reading.events)
    found = read_records(root, ids.values())
    cache: dict = {}
    records: dict[str, dict] = {}
    for u in work:
        if ids.get(u.id) in found:
            records[u.id] = found[ids[u.id]]
        elif draft and u.track:
            records[u.id] = _preview(root, u, cache)

    units: dict[str, dict] = {}
    for u in plan.units:
        rec = records.get(u.id) or {}
        preview = draft and ids.get(u.id) not in found
        units[u.id] = {
            "estimate": _estimate(rec, preview), "eta": None,
            "actual_cost": _actual(rec),
            # reopen_count is a correction while it was open: not shown.
            "reopened": int(rec.get("rework_count") or 0)}

    total = len(work)
    est = [units[u.id]["estimate"] for u in work]
    est = [e for e in est if e and e["cost_usd"] is not None]
    act = [units[u.id]["actual_cost"] for u in work]
    act = [a for a in act if a and a["cost_usd"] is not None]

    def cover(n: int) -> str:
        return f"for {n} of {total} unit{'' if total == 1 else 's'}"

    estimate = {"cost_usd": None, "turns": None, "wall_clock_min": None,
                "covered": len(est), "total": total, "preview": draft,
                "text": f"- {cover(0)}"}
    if est:
        cost = sum(e["cost_usd"] for e in est)
        turns = sum(e["turns"] or 0 for e in est)
        wall = sum(e["wall_clock_min"] or 0 for e in est)
        text = (f"{money(cost)} {cover(len(est))} "
                f"({turns:,} turns, {span(wall)} of work)")
        estimate.update(cost_usd=round(cost, 6), turns=turns,
                        wall_clock_min=wall,
                        text=f"preview {text}" if draft else text)
    actual = {"cost_usd": None, "covered": len(act), "total": total,
              "text": f"- {cover(0)}"}
    if act:
        cost = sum(a["cost_usd"] for a in act)
        actual.update(cost_usd=round(cost, 6),
                      text=f"{money(cost)} {cover(len(act))}")
    states = {uid: d["state"] for uid, d in details.items()}
    outside = {uid: d.get("outside") or [] for uid, d in details.items()}
    disputed = {uid for uid, d in details.items()
                if d["state"] == "held" and d.get("reason") == "disagreement"}
    chain = _chains(plan, records, states, disputed, outside, qstates,
                    resolver, root, now, reading)
    # Worked out at each view: the estimate_eta set when the unit was sent
    # is stale once it starts late (question 1203).
    for u in work:
        if ids.get(u.id) in found and states.get(u.id) not in _DONE:
            units[u.id]["eta"] = _unit_eta(*chain(u.id), now)
    eta = _plan_eta(plan, states, chain, now, draft)
    return units, {"estimate": estimate, "eta": eta, "actual_cost": actual}
