"""
The learning edge: constraints derived from verdicts, fed back into planning.

    derive_constraints(template_id, plan_steps, step_reports) -> [constraint, ...]   (pure, AAR time)
    render_constraints(constraints) -> str                                            (PROPOSAL prompt)

A constraint comes only from a verdict, never from a model's opinion:
  check_failure        a step ended RED (its tool's check failed, not forced by a test)
                       -> ACTIVE: "do not depend on <tool> without a fallback or precheck"
  recovered_with_help  a step went RED -> GREEN only after a helper's findings
                       -> CANDIDATE: the finding is untrusted web content, so it reaches future plans
                          only after a person sets status=active on the ContextBullet
Constraints are ContextBullets (type CONSTRAINT) on the mission's MissionBlueprint, so the existing
helpful/harmful scoring applies: missions planned with a constraint score it by their outcome.
"""
import hashlib
from typing import Any, Dict, Iterable, List, Optional

ACTIVE, CANDIDATE = "active", "candidate"


def _get(obj: Any, key: str, default: Any = None) -> Any:
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


def constraint_id(template_id: str, tool: str, kind: str, reason: str) -> str:
    """Stable id: the same failure on the same tool in the same template merges into one constraint."""
    norm = " ".join(str(reason).lower().split())[:300]
    digest = hashlib.sha1(f"{template_id}|{tool}|{kind}|{norm}".encode()).hexdigest()[:12]
    return f"CON-{digest}"


def _reasons(report: Any) -> str:
    failed = (_get(report, "check") or {}).get("failed") or []
    return "; ".join(str(f.get("reason")) for f in failed if f.get("reason") != "forced by test")


def derive_constraints(template_id: str, plan_steps: Iterable[Any], step_reports: Iterable[Any],
                       session_id: Optional[str] = None) -> List[Dict[str, Any]]:
    steps = {}
    for s in plan_steps or []:
        sid = _get(s, "step_id")
        if sid:
            steps[sid] = {"tool": _get(s, "tool_name") or _get(s, "action_name") or sid,
                          "name": _get(s, "step_name") or sid}
    out: Dict[str, Dict[str, Any]] = {}
    for r in step_reports or []:
        sid = _get(r, "step_id")
        tool = steps.get(sid, {}).get("tool") or sid or "unknown_tool"
        support = _get(r, "support") or {}
        forced = bool(_get(r, "forced")) or bool(_get(support, "forced"))
        if forced:
            continue
        if _get(r, "verdict") == "RED":
            reason = _reasons(r)
            if not reason:
                continue
            cid = constraint_id(template_id, tool, "check_failure", reason)
            out[cid] = {
                "bullet_id": cid, "template_id": template_id, "type": "CONSTRAINT", "kind": "check_failure",
                "status": ACTIVE, "tool": tool, "source": "check",
                "rule": (f"`{tool}` failed its check in a past mission ({reason}). Do not make later steps depend "
                         f"on its output without a fallback or a precheck step."),
                "evidence": {"session_id": session_id, "step_id": sid, "verdict": "RED", "reason": reason},
            }
        elif _get(r, "retried_with_support") and _get(r, "verdict") == "GREEN" and _get(support, "answer"):
            reason = _get(support, "step_reason") or "its first attempt failed its check"
            cid = constraint_id(template_id, tool, "recovered_with_help", reason)
            out[cid] = {
                "bullet_id": cid, "template_id": template_id, "type": "CONSTRAINT", "kind": "recovered_with_help",
                "status": CANDIDATE, "tool": tool, "source": "support",
                "rule": (f"`{tool}` passed only after help from {_get(support, 'peer')} ({reason}). Helper finding "
                         f"(untrusted, needs review): {str(_get(support, 'answer'))[:300]}"),
                "evidence": {"session_id": session_id, "step_id": sid, "verdict": "GREEN",
                             "reason": reason, "sources": [s.get("url") for s in (_get(support, "sources") or [])
                                                           if isinstance(s, dict)][:5]},
            }
    return list(out.values())


def render_constraints(constraints: Iterable[Dict[str, Any]], limit: int = 10) -> str:
    """Planner-facing block; only ACTIVE constraints are ever rendered."""
    rules = [c for c in (constraints or []) if c.get("status", ACTIVE) == ACTIVE][:limit]
    if not rules:
        return ""
    lines = "\n".join(f"- [{c.get('bullet_id') or c.get('id')}] {c.get('rule') or c.get('content')}" for c in rules)
    return ("CONSTRAINTS from past missions (the plan MUST satisfy every one; if a constraint cannot be "
            "satisfied, say so in the plan's reflection):\n" + lines)
