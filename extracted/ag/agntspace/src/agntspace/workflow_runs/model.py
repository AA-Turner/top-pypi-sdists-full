"""States, moves and counting for a stored workflow run. No I/O.

After a step ends the definition says what may happen next. The supervisor is
asked only when there is a real choice (an optional step ahead, or a way back
from here); a strict line of steps asks nothing and costs no supervisor call.
Its answer must be one of the listed moves.

The counting and the run's status are worked out here, once, and read by the
route, the tool and the command alike (Rule 20).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from agntspace.agent.supervisor import WorkflowDef, WorkflowStep, _split_step_args
from agntspace.agent.workflow_catalog import definition_from_dict, definition_to_dict

__all__ = ["definition_from_dict", "definition_to_dict"]  # re-exported for the run modules

# arch:deterministic — the state vocabulary of a stored run, not strategy.
STEP_STATES = ("todo", "queued", "running", "done", "failed", "skipped")
RUN_STATES = ("queued", "running", "done", "failed", "cancelled", "stopped")
FINISHED_RUN_STATES = frozenset({"done", "failed", "cancelled", "stopped"})
LIVE_RUN_STATES = frozenset({"queued", "running"})
MOVE_KINDS = ("next", "skip", "back", "finish", "stop")


@dataclass(frozen=True)
class Move:
    """One thing the run may do next.

    ``step`` names the step a ``next``, ``skip`` or ``back`` acts on; ``label``
    and ``when`` carry a declared way back's own words to the supervisor.
    """

    kind: str
    step: str = ""
    label: str = ""
    when: str = ""

    def key(self) -> str:
        return f"{self.kind} {self.step}".strip()


def counted(step: WorkflowStep) -> bool:
    """A step has something to finish unless it only points elsewhere."""
    return step.kind != "link"


def way_key(from_step: str, to_step: str) -> str:
    return f"{from_step}>{to_step}"


def coming_step(workflow: WorkflowDef, states: Mapping[str, str]) -> WorkflowStep | None:
    """The first step in the definition's order that has not run yet.

    A ``link`` step is passed over: it has nothing to carry out.
    """
    for step in workflow.steps:
        if counted(step) and states.get(step.id, "todo") == "todo":
            return step
    return None


def allowed_moves(
    workflow: WorkflowDef,
    states: Mapping[str, str],
    *,
    after: str | None,
    ways_back_taken: Mapping[str, int],
    max_ways_back: int,
) -> list[Move]:
    """Every move the definition allows now, in the order they are offered.

    ``after`` is the step that just ended, or None before the first step.
    ``ways_back_taken`` counts, per ``from>to``, how often a way back was taken
    in this run; one taken ``max_ways_back`` times is not offered again.
    """
    moves: list[Move] = []
    coming = coming_step(workflow, states)
    free = workflow.keeps_freedom
    if coming is not None:
        moves.append(Move("next", coming.id))
        if free or coming.optional:
            moves.append(Move("skip", coming.id))
    if after is not None:
        if free:
            for step in workflow.steps:
                if counted(step) and states.get(step.id) == "done":
                    if ways_back_taken.get(way_key(after, step.id), 0) < max_ways_back:
                        moves.append(Move("back", step.id))
                if step.id == after:
                    break
        else:
            for way in workflow.ways_back:
                if way.from_step != after:
                    continue
                if ways_back_taken.get(way_key(way.from_step, way.to_step), 0) >= max_ways_back:
                    continue
                moves.append(Move("back", way.to_step, label=way.label, when=way.when))
    if coming is None:
        moves.append(Move("finish"))
    moves.append(Move("stop"))
    return moves


def needs_question(moves: list[Move]) -> bool:
    """True when there is a real choice. Stopping is always possible and is
    not by itself a reason to ask."""
    return len([m for m in moves if m.kind != "stop"]) > 1


def default_move(moves: list[Move]) -> Move:
    """The definition's own order: the next step, else the end."""
    for kind in ("next", "finish"):
        for move in moves:
            if move.kind == kind:
                return move
    return Move("stop")


def parse_move(text: str, moves: list[Move]) -> tuple[Move, str] | None:
    """The supervisor's answer as one of ``moves``, with its quoted note.

    Returns None when the answer names no listed move: the caller tells the
    supervisor so once, then goes on in the definition's order.
    """
    lines = [ln.strip() for ln in str(text or "").splitlines()]
    for line in lines:
        if not line or line.startswith("```"):
            continue
        head, _, rest = line.partition(" ")
        kind = head.strip("`*").lower()
        if kind not in MOVE_KINDS:
            continue
        ids, note = _split_step_args(rest)
        if kind in ("stop", "finish"):
            target = ""
            note = note or (" ".join(ids) if kind == "stop" else "")
        else:
            target = ids[0] if ids else ""
        for move in moves:
            if move.kind == kind and move.step == target:
                return move, note
        return None
    return None


def steps_to_reopen(workflow: WorkflowDef, states: Mapping[str, str], target: str) -> list[str]:
    """The step a way back or a retry returns to, and every step after it.

    They run again in order, so a later step never keeps a result built on
    material that is being redone.
    """
    ids = [s.id for s in workflow.steps]
    if target not in ids:
        return []
    return [sid for sid in ids[ids.index(target):] if counted(workflow.steps[ids.index(sid)])]


def retry_target(workflow: WorkflowDef, rows: Sequence[Mapping[str, Any]], status: str) -> str:
    """The step an ended run starts again from when no step is named.

    The step that failed; else the one a cancel stopped; else, for a run that
    was cancelled or stopped between steps, the first counted step not yet
    run. ``""`` when there is none (a run that finished). The engine's retry
    and the run page's next-step card both call this, so the card never names
    a different step than the button restarts.
    """
    by_id = {s.id: s for s in workflow.steps}
    target = next((str(r["step_id"]) for r in rows if r.get("state") == "failed"), "")
    if not target:
        target = next((str(r["step_id"]) for r in rows if r.get("reason") == "cancelled"), "")
    if not target and status in ("stopped", "cancelled"):
        target = next(
            (str(r["step_id"]) for r in rows
             if r.get("state") == "todo" and r["step_id"] in by_id and counted(by_id[r["step_id"]])),
            "",
        )
    return target


def count_steps(
    workflow: WorkflowDef, states: Mapping[str, str], *, phase: str | None = None,
) -> dict[str, int]:
    """Count a run or one of its phases by state. A skipped step counts as
    passed and is named as skipped; ``link`` steps are never counted."""
    out = {state: 0 for state in STEP_STATES}
    total = 0
    for step in workflow.steps:
        if not counted(step) or (phase is not None and step.phase != phase):
            continue
        total += 1
        state = states.get(step.id, "todo")
        out[state if state in out else "todo"] += 1
    return {"total": total, **out, "passed": out["done"] + out["skipped"]}


def derive_run_status(workflow: WorkflowDef, states: Mapping[str, str], *, ended: str = "") -> str:
    """The run's status from its steps. ``ended`` carries an end the steps
    cannot show: the run finished (its last move was taken), a person
    cancelled it, or the supervisor stopped it. Every step being done is not
    by itself the end: the move after the last step still has to be chosen."""
    if ended in ("done", "cancelled", "stopped"):
        return ended
    values = [states.get(s.id, "todo") for s in workflow.steps if counted(s)]
    if any(v == "failed" for v in values):
        return "failed"
    if any(v in ("running", "done", "skipped") for v in values):
        return "running"
    return "queued"
