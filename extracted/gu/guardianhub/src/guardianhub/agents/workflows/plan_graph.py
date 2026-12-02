"""
Plan edge validation: make a mission plan's dependency graph match what its steps actually read.

    from guardianhub.agents.workflows.plan_graph import validate_plan_edges

    plan_dict, report = validate_plan_edges(plan_dict, prune_unproven=False)

A step reads an earlier step's output when its tool_args name that step: a value equal to the step
id (the usual source_anchor), or a "{{step_id...}}" placeholder. That is the evidence for an edge.

Always applied (safe in every mode):
  - remove a dependency on itself or on a step that is not in the plan
  - ADD a missing dependency when tool_args reference another step (otherwise the two race)
  - detect cycles: PlanGraphError names them, so the plan fails at proposal, not mid-mission
Only with prune_unproven=True:
  - remove a dependency the step's tool_args never reference ("and then" edges)
  Off by default because some tools read hard-coded board keys the validator cannot see; run in
  report mode first and switch a template on once its report looks right.

Pure code (no I/O, no model): safe to call inside a Temporal workflow.
"""
import re
from typing import Any, Dict, Iterable, List, Set, Tuple

_PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z0-9_\-:.]+?)(?:[.\[\s][^}]*)?\}\}")


class PlanGraphError(ValueError):
    pass


def _strings(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _strings(v)


def referenced_steps(step: Dict[str, Any], step_ids: Set[str]) -> Set[str]:
    """Step ids this step's tool_args name (exact value or {{placeholder}}), excluding itself."""
    args = step.get("tool_args") or step.get("action_input") or {}
    found: Set[str] = set()
    for text in _strings(args):
        if text in step_ids:
            found.add(text)
        for m in _PLACEHOLDER.finditer(text):
            if m.group(1) in step_ids:
                found.add(m.group(1))
    found.discard(step.get("step_id"))
    return found


def _find_cycle(deps: Dict[str, Set[str]]) -> List[str]:
    WHITE, GREY, BLACK = 0, 1, 2
    color = {n: WHITE for n in deps}
    stack: List[str] = []

    def visit(n: str) -> List[str]:
        color[n] = GREY
        stack.append(n)
        for d in sorted(deps.get(n, ())):
            if color.get(d) == GREY:
                return stack[stack.index(d):] + [d]
            if color.get(d) == WHITE:
                cyc = visit(d)
                if cyc:
                    return cyc
        stack.pop()
        color[n] = BLACK
        return []

    for n in sorted(deps):
        if color[n] == WHITE:
            cyc = visit(n)
            if cyc:
                return cyc
    return []


def validate_plan_edges(plan: Dict[str, Any], prune_unproven: bool = False) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Return (plan with corrected dependencies, report). Raises PlanGraphError on a cycle."""
    steps = [dict(s) for s in (plan.get("steps") or [])]
    ids = [s.get("step_id") for s in steps]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        raise PlanGraphError(f"duplicate step ids: {duplicates}")
    id_set = set(ids)
    report: Dict[str, List[Dict[str, Any]]] = {"removed_self": [], "removed_dangling": [], "added_missing": [],
                                               "unproven": [], "pruned_unproven": []}
    for s in steps:
        sid = s.get("step_id")
        declared = list(dict.fromkeys(s.get("dependencies") or []))
        reads = referenced_steps(s, id_set)
        kept: List[str] = []
        for d in declared:
            if d == sid:
                report["removed_self"].append({"step": sid})
            elif d not in id_set:
                report["removed_dangling"].append({"step": sid, "dependency": d})
            elif d in reads:
                kept.append(d)
            else:
                report["unproven"].append({"step": sid, "dependency": d})
                if prune_unproven:
                    report["pruned_unproven"].append({"step": sid, "dependency": d})
                else:
                    kept.append(d)
        for r in sorted(reads - set(kept)):
            report["added_missing"].append({"step": sid, "dependency": r})
            kept.append(r)
        s["dependencies"] = kept
    cycle = _find_cycle({s["step_id"]: set(s["dependencies"]) for s in steps})
    if cycle:
        raise PlanGraphError(f"dependency cycle: {' -> '.join(cycle)}")
    report_out = {k: v for k, v in report.items() if v}
    report_out["changed"] = any(report[k] for k in ("removed_self", "removed_dangling", "added_missing", "pruned_unproven"))
    report_out["mode"] = "prune" if prune_unproven else "report"
    return {**plan, "steps": steps}, report_out
