# <!-- @scry.entry
# id: code.thread-turns-remaining~689353c9
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:threads"
#   - "threads"
#   - "topic:turns-remaining"
#   - "turns-remaining"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The Threads progress ring's numbers: the turns a thread has used so
#   far (ended wakes plus running wakes' shares) against similar finished
#   threads, as a p25 to p75 range of where threads that ran this long
#   ended. Similar means same category and model: the model the thread
#   ran on, else the planner's work model. Fewer than 10 such
#   that ran this long widens to the same model; fewer than 3 similar at
#   all gives no range. No wake self-estimate (question 1089). Also:
#   progress ring, turns left, similar past threads, Threads card,
#   turn-budget.json, weblab threads-remaining-ring.
# rationale: >
#   Median turns remaining does not fall as a thread runs, so counting
#   down from a fixed or self-made estimate is wrong
#   (research.turn-estimate-prior-art~165bd575).
# applies: >
#   changing the Threads progress ring's numbers, changing which threads
#   count as similar, counting a running wake's turns for a thread
# seeded_questions:
#   - "Where does the Threads progress ring get its fraction?"
#   - "Which past threads count as similar?"
#   - "turns range similar threads p25 p75"
# @scry.entry.end -->
"""Turns a thread has used, set against similar finished threads.

A thread is a deliverable row. "Turns so far" is the ended wakes' turns
in ``extras.wakes`` plus the share of each running wake's turns that
attribution would give the thread if the wake ended now.

The range is where similar finished threads that ran at least this long
ended (25th to 75th percentile of their total turns). It moves up as a
thread runs; nothing counts down, and no running wake is asked how much
is left (question 1089, answer zu).
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, NamedTuple

from agent.runtime.benchmark.bmk5_attribution import (
    completed_inside, compute_shares, snapshot_open,
)
from agent.runtime.benchmark.bmk8_estimation import MIN_ANALOGS, _percentile_float
from agent.runtime.holders import running_instances

# A turn-budget.json older than the wake's lock by more than this is the
# previous wake's file.
STALE_SLACK_NS = 5_000_000_000
# The latest finished threads of one category and model that are compared.
POOL = 100
# Fewer than this many that ran this long: take the model's threads of
# every category, at most WIDE_POOL of them.
WIDEN_UNDER = 10
WIDE_POOL = 200


def instance_base(track_dir: Path, instance: int) -> Path:
    return track_dir if instance == 0 else track_dir / ".instances" / str(instance)


def _iso(ns: int) -> str:
    return datetime.fromtimestamp(ns / 1e9, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        return None
    return float(value)


def budget_turns(base: Path, started_ns: int) -> float:
    """The running wake's turn count from turn-budget.json; 0 before its first write."""
    path = base / "turn-budget.json"
    try:
        if os.stat(path).st_mtime_ns < started_ns - STALE_SLACK_NS:
            return 0.0
        return _number(json.loads(path.read_text(encoding="utf-8")).get("turns")) or 0.0
    except (OSError, ValueError, AttributeError):
        return 0.0


def held_shares(base: Path, started_ns: int, deliverables: dict[str, dict]) -> dict[str, float]:
    """{deliverable id: share of the wake} for one instance's running wake."""
    followups = base / "followup"
    held = dict(snapshot_open(followups))
    held.update(completed_inside(followups, _iso(started_ns), _iso(time.time_ns() + 1_000_000_000)))
    return compute_shares(list(held.values()), deliverables).deliverables


def live_turns(track_dir: Path, deliverables: dict[str, dict],
               override: dict[int, float] | None = None) -> dict[str, float]:
    """{deliverable id: turns of the track's running wakes}. ``override``
    gives an instance's turn count from memory in place of its file; an
    instance named there is counted even with no wake.lock."""
    override = override or {}
    running = running_instances(track_dir)
    for n in override:
        running.setdefault(n, time.time_ns())
    out: dict[str, float] = {}
    for n, started_ns in running.items():
        base = instance_base(track_dir, n)
        turns = override[n] if n in override else budget_turns(base, started_ns)
        for did, share in held_shares(base, started_ns, deliverables).items():
            out[did] = out.get(did, 0.0) + turns * share
    return out


def ledger_turns(extras: dict) -> float:
    """Turns of the ended wakes, already split by share."""
    wakes = extras.get("wakes")
    if not isinstance(wakes, list):
        return 0.0
    return sum(_number(w.get("turns")) or 0.0 for w in wakes if isinstance(w, dict))


class Past(NamedTuple):
    """One finished thread, as the range compares it."""

    closed_at: str
    category: str
    model: str
    turns: float


def ran_on(extras: dict) -> str | None:
    """The model a thread's work ran on: ``actual_model``, else the model
    of its costliest wake (the rule of ``query_analogs``)."""
    model = extras.get("actual_model")
    if model and model != "unknown":
        return str(model)
    wakes = [w for w in extras.get("wakes") or () if isinstance(w, dict) and w.get("model")]
    if not wakes:
        return None
    return str(max(wakes, key=lambda w: _number(w.get("cost_usd")) or 0.0)["model"])


def corpus(records: Iterable[dict]) -> list[Past]:
    """The finished, fully attributed threads of these extras, latest first."""
    out = []
    for ex in records:
        turns = _number(ex.get("actual_turns"))
        model = ran_on(ex)
        if (ex.get("lifecycle_status") != "accepted" or ex.get("actuals_partial")
                or not turns or not model or not ex.get("category")):
            continue
        out.append(Past(str(ex.get("closed_at") or ""), str(ex["category"]), model, turns))
    out.sort(reverse=True)
    return out


def figure(extras: dict, finished: list[Past], live: float = 0.0, *, done: bool = False) -> dict | None:
    """What the ring draws.

    ``low`` and ``high`` are the range of total turns; ``fraction`` is
    turns over ``high`` and ``range_from`` is ``low`` over ``high``.
    ``past`` says the thread has run longer than 3 in 4 similar threads.
    ``usual_low`` and ``usual_high`` are the 25th and 75th percentile of
    all similar threads, however long this one has run.
    ``source`` is ``similar``, ``none`` (under 3 similar threads) or
    ``done``. None when there are no turns and nothing to compare.
    """
    used = ledger_turns(extras) + live
    out = {"turns": int(round(used)), "source": "similar", "low": None, "high": None,
           "past": False, "fraction": 0.0, "range_from": None,
           "usual_low": None, "usual_high": None}
    if done:
        return {**out, "source": "done", "fraction": 1.0}
    category = extras.get("category")
    # The model it ran on, as the finished threads are matched; the planned
    # one only until a wake has ended (the box may have switched since).
    model = ran_on(extras) or extras.get("estimate_work_model")
    same = [p.turns for p in finished if p.category == category and p.model == model][:POOL]
    if len(same) < MIN_ANALOGS:
        return {**out, "source": "none"} if out["turns"] else None
    usual_high = _percentile_float(same, 75)
    out["past"] = used > usual_high
    out["usual_low"] = int(round(_percentile_float(same, 25)))
    out["usual_high"] = int(round(usual_high))
    longer = [t for t in same if t > used]
    if len(longer) < WIDEN_UNDER:
        wide = [p.turns for p in finished if p.model == model and p.turns > used][:WIDE_POOL]
        longer = wide if len(wide) > len(longer) else longer
    if len(longer) < MIN_ANALOGS:
        return {**out, "past": True, "fraction": 1.0}
    low, high = _percentile_float(longer, 25), _percentile_float(longer, 75)
    return {**out, "low": int(round(low)), "high": int(round(high)),
            "fraction": round(used / high, 4), "range_from": round(low / high, 4)}
