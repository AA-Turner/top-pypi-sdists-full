"""
A DNA's success criteria: what "done" means for this kind of mission, and how each part is checked.

Each criterion is one of:

    "Nothing is sent: no message, no post, no reply"                          guidance: a sentence for the
                                                                              specialist and the critique
    {"criterion": "The post is recorded as a lead",                           a step check: met when that step
     "step": "read_signal", "done_when": ["READ"]}                            reports one of these result statuses
    {"criterion": "Reasons are quoted from the post",                         an evaluator check: a Langfuse
     "eval": "groundedness", "sample": 1.0, "target": "debrief"}              evaluator scores it
    {"criterion": "The fault stops recurring", "judge": "stopped_recurring"}  a judged check: a judge from Sutram's
                                                                              registry decides it (more than one
                                                                              step's status, e.g. sightings over time)

A step check's `step` is a step id or a tool name (plans number their steps; tools keep their names). With
"optional": true it is skipped when the run has no such step (plans differ: restart a workload or propose a fix).

The step and judged checks decide the run's verdict (judge): done when every one is met. The evaluator checks are the
DNA's evaluators (evals), the most specific level of eval routing (tool-registry POST /evals/resolve). A sentence is
never checked. Places that need text (prompts, the graph store) take texts().

Pure functions. Design: local_ai_guardian docs/plans/completed/declared-dna-from-sentinel-specs.md.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

GUIDANCE, CHECK, EVAL, JUDGED = "guidance", "check", "eval", "judged"
TARGETS = ("debrief", "trace")
KEYS = frozenset({"criterion", "step", "done_when", "optional", "eval", "sample", "target", "judge"})


def kind(item: Any) -> Optional[str]:
    """guidance, check or eval; None for something that is not a criterion."""
    if isinstance(item, str):
        return GUIDANCE if item.strip() else None
    if not isinstance(item, dict):
        return None
    if item.get("step"):
        return CHECK
    if item.get("eval"):
        return EVAL
    if item.get("judge"):
        return JUDGED
    return GUIDANCE if str(item.get("criterion") or "").strip() else None


def validate(items: Any, where: str = "success_criteria") -> List[str]:
    """Problems with a list of criteria ([] when fine)."""
    if not isinstance(items, list):
        return [f"{where} must be a list"]
    errors: List[str] = []
    for i, item in enumerate(items):
        at = f"{where}[{i}]"
        if isinstance(item, str):
            if not item.strip():
                errors.append(f"{at} is empty")
            continue
        if not isinstance(item, dict):
            errors.append(f"{at} must be a sentence or an object")
            continue
        unknown = sorted(set(item) - KEYS)
        if unknown:
            errors.append(f"{at}: unknown field(s) {', '.join(unknown)} (allowed: {', '.join(sorted(KEYS))})")
        if not isinstance(item.get("criterion"), str) or not item["criterion"].strip():
            errors.append(f"{at}.criterion must say what is checked")
        if sum(bool(item.get(k)) for k in ("step", "eval", "judge")) > 1:
            errors.append(f"{at} is checked one way: a step, an evaluator or a judge")
        if "judge" in item and (not isinstance(item["judge"], str) or not item["judge"].strip()):
            errors.append(f"{at}.judge must name a judge")
        if "optional" in item and (not isinstance(item["optional"], bool) or "step" not in item):
            errors.append(f"{at}.optional is true or false, on a step check")
        if "step" in item:
            done = item.get("done_when")
            if not isinstance(item["step"], str) or not item["step"].strip():
                errors.append(f"{at}.step must be a step id")
            if not (isinstance(done, list) and done and all(isinstance(s, str) and s.strip() for s in done)):
                errors.append(f"{at}.done_when must list the step's result statuses that meet it")
        elif "done_when" in item:
            errors.append(f"{at}.done_when needs a step")
        if "eval" in item:
            if not isinstance(item["eval"], str) or not item["eval"].strip():
                errors.append(f"{at}.eval must name a Langfuse evaluator")
            sample = item.get("sample", 1.0)
            if isinstance(sample, bool) or not isinstance(sample, (int, float)) or not 0 <= sample <= 1:
                errors.append(f"{at}.sample must be a number from 0 to 1")
            if item.get("target", "debrief") not in TARGETS:
                errors.append(f"{at}.target must be one of {', '.join(TARGETS)}")
        elif "sample" in item or "target" in item:
            errors.append(f"{at}.sample and target need an eval")
    return errors


def texts(items: Optional[Iterable[Any]]) -> List[str]:
    """Every criterion as a sentence, for prompts and the graph store."""
    out = []
    for item in items or []:
        text = item if isinstance(item, str) else (item.get("criterion") if isinstance(item, dict) else None)
        if isinstance(text, str) and text.strip():
            out.append(text.strip())
    return out


def checks(items: Optional[Iterable[Any]]) -> List[Dict[str, Any]]:
    """The step checks: {criterion, step, done_when (upper case), optional}."""
    return [{"criterion": str(i["criterion"]).strip(), "step": str(i["step"]).strip(),
             "done_when": [str(s).strip().upper() for s in i.get("done_when") or []],
             "optional": i.get("optional") is True}
            for i in items or [] if kind(i) == CHECK]


def judges(items: Optional[Iterable[Any]]) -> List[Dict[str, Any]]:
    """The judged checks: {criterion, judge}."""
    return [{"criterion": str(i["criterion"]).strip(), "judge": str(i["judge"]).strip()}
            for i in items or [] if kind(i) == JUDGED]


def step_statuses(plan_steps: Optional[Iterable[Dict[str, Any]]]) -> Dict[str, Any]:
    """{step id or tool name: result_status} from a run's steps, for judge(). A step id wins over a tool name."""
    out: Dict[str, Any] = {}
    steps = [s for s in plan_steps or [] if isinstance(s, dict)]
    for s in steps:      # a tool run twice: the first reported status counts
        tool = str(s.get("tool_name") or "")
        if tool and out.get(tool) is None:
            out[tool] = s.get("result_status")
    for s in steps:
        if s.get("step_id"):
            out[str(s["step_id"])] = s.get("result_status")
    return out


def evals(items: Optional[Iterable[Any]]) -> List[Dict[str, Any]]:
    """The evaluator checks as eval_config entries {evaluator, sample, target, criterion}."""
    return [{"evaluator": str(i["eval"]).strip(), "sample": float(i.get("sample", 1.0)),
             "target": i.get("target") or "debrief", "criterion": str(i["criterion"]).strip()}
            for i in items or [] if kind(i) == EVAL]


def judge(items: Optional[Iterable[Any]], step_statuses: Dict[str, Any],
          judged: Optional[Dict[str, Optional[bool]]] = None) -> Dict[str, Any]:
    """
    The run against its step and judged checks.

        step_statuses  {step id or tool name: result_status} (see step_statuses())
        judged         {judge name: True (met) | False (not met) | None (could not tell)}, from the caller's judges

        decided   False when nothing decided anything (no checks, or only optional ones for steps the run lacks)
        done      every step and judged check is met
        met, unmet, not_run, skipped   the criteria, by outcome (not_run: the step reported nothing, or the judge is
                                       unknown or could not tell; skipped: an optional check for a step not in the run)
    """
    statuses = {str(k): str(v or "").strip().upper() for k, v in (step_statuses or {}).items()}
    judged = judged or {}
    met, unmet, not_run, skipped = [], [], [], []
    for c in checks(items):
        status = statuses.get(c["step"])
        row = {"criterion": c["criterion"], "step": c["step"], "status": status or None}
        if not status and c["optional"] and c["step"] not in statuses:
            skipped.append(row)
            continue
        (not_run if not status else met if status in c["done_when"] else unmet).append(row)
    for j in judges(items):
        said = judged.get(j["judge"])
        row = {"criterion": j["criterion"], "judge": j["judge"],
               "status": None if said is None else ("MET" if said else "NOT_MET")}
        (not_run if said is None else met if said else unmet).append(row)
    decided = bool(met or unmet or not_run)
    return {"decided": decided, "done": decided and not unmet and not not_run,
            "met": met, "unmet": unmet, "not_run": not_run, "skipped": skipped}
