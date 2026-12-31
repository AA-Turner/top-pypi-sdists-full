"""A stored run's standing: where it is, worked out once (WFL1-03). No I/O.

The run page, the list of runs, the step dock, the agent's run tools, the
ambient line and ``agntspace workflow show`` all read this one result, so the
title count, the counts per phase and the next-step card cannot disagree
between them (Rule 20, Rule 25).

A figure is a code with parameters, never a sentence: the page translates it
(Rule 11), and the tool and the command render English from one table.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from agntspace.agent.supervisor import WorkflowDef, WorkflowStep
from agntspace.workflow_runs.model import (
    LIVE_RUN_STATES,
    coming_step,
    count_steps,
    counted,
    retry_target,
    way_key,
)

# arch:deterministic — the order the legend lists the states that appear in
LEGEND_ORDER = ("done", "running", "queued", "failed", "skipped", "todo", "link")


def _states(rows: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    return {str(r["step_id"]): str(r.get("state") or "todo") for r in rows}


def _numbers(wf: WorkflowDef) -> dict[str, int | None]:
    """Counted steps are numbered 1..N in the definition's order; a link has no number."""
    out: dict[str, int | None] = {}
    n = 0
    for step in wf.steps:
        if counted(step):
            n += 1
            out[step.id] = n
        else:
            out[step.id] = None
    return out


def figure(step: WorkflowStep, row: Mapping[str, Any]) -> dict[str, Any]:
    """A step's figure: what to say about it, as a code and its parameters."""
    if not counted(step):
        return {"code": "link", "params": {}}
    state = str(row.get("state") or "todo")
    turn = int(row.get("turn") or 1)
    attempts = int(row.get("attempts") or 0)
    reason = str(row.get("reason") or "")
    if state == "queued":
        return {"code": "in_line", "params": {"attempt": attempts + 1} if attempts else {}}
    if state == "running":
        return {"code": "running", "params": {"attempt": max(attempts, 1)}}
    if state == "done":
        return {"code": "done", "params": {"turn": turn} if turn > 1 else {}}
    if state == "failed":
        return {"code": "failed", "params": {"reason": reason} if reason else {}}
    if state == "skipped":
        return {"code": "skipped", "params": {}}
    if reason == "cancelled":
        return {"code": "cancelled", "params": {}}
    return {"code": "not_started", "params": {}}


def _failure(
    row: Mapping[str, Any], attempts: Sequence[Mapping[str, Any]], catalog: Any, end_note: str = "",
) -> dict[str, Any] | None:
    """A failed step's last attempt, explained through the shared catalog (Rule 26).

    A step can fail before any attempt (its agent is not installed); the
    engine then writes why only into the run's end note, so that is the detail.
    """
    if row.get("state") != "failed":
        return None
    turn = int(row.get("turn") or 1)
    mine = [a for a in attempts if int(a.get("turn") or 1) == turn]
    last = max(mine, key=lambda a: int(a.get("number") or 0)) if mine else None
    code = str((last or {}).get("cause") or row.get("reason") or "step_error")
    detail = str((last or {}).get("detail") or "") or end_note
    out: dict[str, Any] = {"reason": f"workflow:{code}", "detail": detail}
    if catalog is not None:
        from agntspace.automation.remediation import annotate_remediation

        annotate_remediation([out], catalog, signal_keys=("reason",), error_keys=("detail",))
    return out


def _phases(wf: WorkflowDef, states: Mapping[str, str]) -> list[dict[str, Any]]:
    """Each phase with its own counts and its step ids in order. A workflow
    without phases has one unnamed phase."""

    def entry(pid: str, label: str, steps: list[WorkflowStep]) -> dict[str, Any]:
        # The same count the run list's ``phases`` gives (service._summary).
        counts = count_steps(wf, states, phase=pid if wf.phases else None)
        return {
            "id": pid, "label": label, "total": counts["total"], "passed": counts["passed"],
            "steps": [s.id for s in steps],
        }

    if not wf.phases:
        return [entry("", "", list(wf.steps))]
    out = [entry(p.id, p.label, [s for s in wf.steps if s.phase == p.id]) for p in wf.phases]
    declared = {p.id for p in wf.phases}
    loose: dict[str, list[WorkflowStep]] = {}
    for step in wf.steps:
        if step.phase not in declared:
            loose.setdefault(step.phase, []).append(step)
    out.extend(entry(pid, pid, steps) for pid, steps in loose.items())
    return out


def _ways_back(wf: WorkflowDef, run: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Declared ways back with how often each was taken (the count the engine
    keeps per ``from>to``), then any way back a free workflow took."""
    taken = {str(k): int(v or 0) for k, v in dict(run.get("ways_back") or {}).items()}
    ids = [s.id for s in wf.steps]
    out = [
        {"from": w.from_step, "to": w.to_step, "label": w.label, "when": w.when,
         "taken": taken.get(way_key(w.from_step, w.to_step), 0), "declared": True}
        for w in wf.ways_back
    ]
    declared = {way_key(w.from_step, w.to_step) for w in wf.ways_back}
    extra = []
    for key, n in taken.items():
        src, _, dst = key.partition(">")
        if key in declared or n <= 0 or src not in ids or dst not in ids:
            continue
        extra.append({"from": src, "to": dst, "label": "", "when": "", "taken": n, "declared": False})
    extra.sort(key=lambda w: (ids.index(w["from"]), ids.index(w["to"])))
    return out + extra


def _next(
    wf: WorkflowDef, run: Mapping[str, Any], rows: Sequence[Mapping[str, Any]], numbers: Mapping[str, int | None],
) -> dict[str, Any] | None:
    """The next-step card: one step and one action.

    A step in progress (running before queued) is opened. A live run with no
    step in progress is choosing its next move. An ended run is retried from
    the step the engine's retry would choose; a finished run has no card.
    """
    labels = {s.id: s.label for s in wf.steps}
    states = _states(rows)

    def card(action: str, step_id: str | None) -> dict[str, Any]:
        return {"action": action, "step": step_id, "number": numbers.get(step_id) if step_id else None,
                "label": labels.get(step_id, "") if step_id else ""}

    status = str(run.get("status") or "")
    if status in LIVE_RUN_STATES:
        for wanted in ("running", "queued"):
            for step in wf.steps:
                if counted(step) and states.get(step.id) == wanted:
                    return card("open", step.id)
        coming = coming_step(wf, states)
        return card("deciding", coming.id if coming else None)
    target = retry_target(wf, rows, status)
    return card("retry", target) if target else None


def _since(run: Mapping[str, Any], rows: Sequence[Mapping[str, Any]]) -> str:
    """When the run reached where it is: the ending for an ended run, else the
    running step's start, else its last change."""
    if str(run.get("status") or "") not in LIVE_RUN_STATES:
        return str(run.get("ended_at") or run.get("updated_at") or "")
    for row in rows:
        if row.get("state") == "running" and row.get("started_at"):
            return str(row["started_at"])
    return str(run.get("updated_at") or "")


def standing(
    wf: WorkflowDef,
    run: Mapping[str, Any],
    rows: Sequence[Mapping[str, Any]],
    *,
    attempts: Sequence[Mapping[str, Any]] = (),
    cost_by_step: Mapping[str, float] | None = None,
    catalog: Any = None,
) -> dict[str, Any]:
    """The run's full standing (section 2 of tasks/plan-wfl1-03-run-page.md).

    ``rows`` are the run's step rows, ``attempts`` its attempt rows,
    ``cost_by_step`` the money spent per step (None when costs were not read,
    so a step shows no cost rather than a false zero), ``catalog`` the failure
    catalog a failed step is explained from.
    """
    states = _states(rows)
    numbers = _numbers(wf)
    by_row = {str(r["step_id"]): r for r in rows}
    steps = []
    for step in wf.steps:
        row = by_row.get(step.id, {"step_id": step.id, "state": "todo"})
        mine = [a for a in attempts if a.get("step_id") == step.id]
        steps.append({
            "id": step.id, "number": numbers[step.id], "label": step.label, "kind": step.kind,
            "phase": step.phase, "agent": step.agent_key, "optional": bool(step.optional),
            "state": states.get(step.id, "todo"), "here": states.get(step.id) in ("running", "queued"),
            "turn": int(row.get("turn") or 1), "attempts": int(row.get("attempts") or 0),
            "figure": figure(step, row), "needs": list(step.needs or []),
            "needs_steps": [
                next((s.id for s in wf.steps if s.output_name == name), name) for name in step.needs or []
            ],
            "produces": step.produces,
            "started_at": row.get("started_at"), "ended_at": row.get("ended_at"),
            "duration_ms": sum(int(a.get("duration_ms") or 0) for a in mine),
            "cost_usd": None if cost_by_step is None else float(cost_by_step.get(step.id, 0.0)),
            "failure": _failure(row, mine, catalog, str(run.get("end_note") or "") if run.get("status") == "failed" else ""),
        })
    present = {s["state"] for s, d in zip(steps, wf.steps, strict=True) if counted(d)}
    legend = [state for state in LEGEND_ORDER if state in present]
    if any(not counted(s) for s in wf.steps):
        legend.append("link")
    return {
        "counts": count_steps(wf, states),
        "phases": _phases(wf, states),
        "steps": steps,
        "next": _next(wf, run, rows, numbers),
        "ways_back": _ways_back(wf, run),
        "legend": legend,
        "since": _since(run, rows),
    }


def compact_standing(wf: WorkflowDef, run: Mapping[str, Any], rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The standing a row in the list of runs needs: the counts, one dot per
    counted step, the step it is at, the card and since when."""
    states = _states(rows)
    numbers = _numbers(wf)
    nxt = _next(wf, run, rows, numbers)
    at = None
    if nxt is not None and nxt["step"]:
        at = {"id": nxt["step"], "number": nxt["number"], "label": nxt["label"]}
    return {
        "counts": count_steps(wf, states),
        "strip": [states.get(s.id, "todo") for s in wf.steps if counted(s)],
        "at": at,
        "next": nxt,
        "since": _since(run, rows),
    }
