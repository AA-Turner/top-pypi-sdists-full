"""
Runtime gates: a mission can be held for a person during execution, not only at preflight. Plan:
docs/plans/completed/mission-gates-purpose-and-runtime.md (guardianhub), part 2.

Step 1, the tactical audit. Its HALT used to end the mission whatever the reason, with no one able to look and allow
it: a plan scored 0.71 against a 0.7 threshold died the same way as one scored 0.99, and so did every run while the
audit's model was rate-limited (10 Dec). Now the audit's answer falls in a band:

    proceed   risk below the hold threshold (risk_threshold, 0.7) and the audit did not say HALT
    hold      risk from the hold threshold up to the halt threshold (risk_halt_at, 0.9), the audit said HALT at a
              lower risk, or the audit could not run: a RISK_REVIEW gate is added and the workflow waits for a
              tenant admin to approve or reject it (consent-management /v1/mission/gateway/clearance), for at most
              risk_review_hours (24); no decision is a rejection
    halt      risk at or above the halt threshold: the mission ends, as before

An audit that could not reach its model is first asked again (audit_retry_minutes), for up to 12 hours: an outage is
not a question for a person (22 Dec: 33 missions were held while the model server was down). The plan never runs
unaudited meanwhile, and a mission still without an answer after that is held as above.

The thresholds, the approver and the review time come from the mission's runtime policy (agents/governance.py: its
gateway profile, tightened by its DNA, else the legacy metadata keys risk_threshold / risk_halt_at /
risk_review_hours, else these defaults); risk.on_halt="halt" (or risk_review_mode="halt") keeps the old behaviour
(every HALT ends it). The risk review holds in either mode: it did before the policy existed.
Pure functions: the workflow (mission_skeleton) is deterministic and these are unit-tested.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

RISK_GATE = "RISK_REVIEW"
DEFAULT_HOLD_AT = 0.7
DEFAULT_HALT_AT = 0.9
DEFAULT_REVIEW_HOURS = 24.0
TENANT_ADMIN = "user.role == 'tenantadmin'"
DECIDED = ("APPROVED", "COMPLETED", "REJECTED")


def _num(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def thresholds(metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    from guardianhub.agents import governance
    pol = governance.policy(metadata)["policy"]
    risk, review = pol.get("risk") or {}, pol.get("review") or {}
    hold_at = _num(risk.get("hold_at"), DEFAULT_HOLD_AT)
    halt_at = max(_num(risk.get("halt_at"), DEFAULT_HALT_AT), hold_at)
    hours = _num(review.get("timeout_hours"), DEFAULT_REVIEW_HOURS)
    return {"hold_at": hold_at, "halt_at": halt_at, "review_hours": hours if hours > 0 else DEFAULT_REVIEW_HOURS,
            "on_halt": risk.get("on_halt") or "review", "approver": review.get("approver")}


def audit_failed(error_message: Any) -> bool:
    return str(error_message or "").startswith("LLM_AUDIT_FAILURE")


# Waits between audits while the model is unreachable, in minutes; the last one repeats. Each is spread by
# RETRY_SPREAD, so missions stopped by one outage do not all ask again at the same moment.
RETRY_MINUTES = (5.0, 10.0, 20.0, 30.0)
RETRY_SPREAD = 0.3
MAX_RETRY_HOURS = 12.0


def audit_unavailable(report: Any) -> bool:
    """The audit could not reach its model (specialist_base sets telemetry.model_unavailable). A bad answer or a
    refused request is not that, and neither is a report from an agent on an older SDK."""
    get = report.get if isinstance(report, dict) else lambda k: getattr(report, k, None)
    telemetry = get("telemetry")
    return (audit_failed(get("error_message")) and isinstance(telemetry, dict)
            and telemetry.get("model_unavailable") is True)


def audit_retry_minutes(retries: int, waited_minutes: float, metadata: Optional[Dict[str, Any]],
                        spread: float = 0.5) -> Optional[float]:
    """Minutes to wait before audit retry number `retries` + 1; None when the time is up (MAX_RETRY_HOURS, or the
    policy's review time when that is shorter). `spread` is a random number from 0 to 1."""
    limit = min(MAX_RETRY_HOURS, thresholds(metadata)["review_hours"]) * 60
    if waited_minutes >= limit:
        return None
    base = RETRY_MINUTES[min(retries, len(RETRY_MINUTES) - 1)]
    return min(base * (1 + RETRY_SPREAD * (2 * spread - 1)), limit - waited_minutes)


def audit_wait_event(retries: int, waited_minutes: float, state: str) -> Dict[str, Any]:
    """The timeline card for that wait: `waiting` when it starts, then `answered` or `gave_up`."""
    waited = f"{waited_minutes / 60:.1f} h" if waited_minutes >= 60 else f"{waited_minutes:.0f} min"
    title, detail, status = {
        "waiting": ("Risk check waiting for the model",
                    "The model that checks the plan is not answering. The check is tried again by itself; the plan "
                    "does not run until it has passed.", "info"),
        "answered": ("Risk check ran", f"The model answered after {waited}.", "done"),
        "gave_up": ("Risk check could not run", f"The model did not answer for {waited}.", "failed"),
    }[state]
    return {"kind": "card", "status": status, "source": "gate", "title": title, "detail": detail,
            "data": {"type": "risk_check_wait", "state": state, "retries": retries,
                     "waited_minutes": round(waited_minutes, 1)}}


def audit_band(decision: Any, risk_score: Any, error_message: Any, metadata: Optional[Dict[str, Any]]) -> str:
    """proceed, hold or halt for the tactical audit's answer."""
    said_halt = str(decision or "").upper() == "HALT"
    t = thresholds(metadata)
    if t["on_halt"] == "halt":
        return "halt" if said_halt else "proceed"
    if audit_failed(error_message):
        return "hold"
    risk = _num(risk_score, 1.0)
    if risk >= t["halt_at"]:
        return "halt"
    if risk >= t["hold_at"] or said_halt:
        return "hold"
    return "proceed"


def risk_review_gate(decision: Any, risk_score: Any, justification: Any, error_message: Any,
                     metadata: Optional[Dict[str, Any]], approver: Optional[Dict[str, Any]] = None,
                     rules: str = "") -> Dict[str, Any]:
    """The RISK_REVIEW gate item: who clears it (a staged RISK_REVIEW gateway's approver, else a tenant admin) and
    the evidence its card shows. `rules`: the fixed rules the plan met (plan_risk.describe)."""
    t = thresholds(metadata)
    failed = audit_failed(error_message)
    risk = _num(risk_score, 1.0)
    why = (f"the safety audit could not run ({str(error_message)[len('LLM_AUDIT_FAILURE: '):][:200]})" if failed
           else f"the safety audit scored the plan's risk {risk:.2f} (hold at {t['hold_at']:.2f}, "
                f"halt at {t['halt_at']:.2f})")
    if rules:
        why = f"a person must approve this kind of step ({rules})"
    approver = approver or {}
    return {
        "gateway": RISK_GATE,
        "status": "PENDING",
        "phase": "RUNTIME",
        "actor": approver.get("actor"),
        "actor_expression": approver.get("actor_expression") or (
            None if approver.get("actor") else (t.get("approver") or TENANT_ADMIN)),
        "insert_decision": False,
        "message": f"Held for review: {why}. Approve to run the plan, or reject to stop the mission.",
        "evidence": {
            "risk_score": None if failed else risk,
            "hold_at": t["hold_at"],
            "halt_at": t["halt_at"],
            "decision": str(decision or ""),
            "audit_failed": failed,
            "justification": str(justification or "")[:1500],
            **({"rules": rules} if rules else {}),
            "review_hours": t["review_hours"],
        },
    }


def staged_approver(gate_statuses: Any) -> Dict[str, Any]:
    """A RISK_REVIEW gateway Sutram staged from the tenant's gateway config (its approver), if any."""
    for g in gate_statuses or []:
        if isinstance(g, dict) and str(g.get("gateway") or "").upper() == RISK_GATE:
            return {"actor": g.get("actor"), "actor_expression": g.get("actor_expression")}
    return {}


def timeline_event(item: Dict[str, Any], status: str, actor: Optional[str] = None,
                   reason: Optional[str] = None) -> Dict[str, Any]:
    """The mission timeline card for the gate (Sutram POST /api/v1/mission/{id}/events): Studio draws a review card
    with approve and reject while it is pending, then who decided."""
    status = str(status or "PENDING").upper()
    ev = item.get("evidence") or {}
    name = str(item.get("gateway") or RISK_GATE).upper()
    what = name.replace("_", " ").lower() if item.get("approval_id") else _TITLES.get(name, "review")
    title = {"PENDING": (item.get("title") or f"{what.capitalize()} waits for approval") if item.get("approval_id") else f"Held for {what}",
             "APPROVED": f"{what.capitalize()} approved{f' by {actor}' if actor else ''}",
             "COMPLETED": f"{what.capitalize()} approved{f' by {actor}' if actor else ''}",
             "REJECTED": f"{what.capitalize()} rejected{f' by {actor}' if actor else ''}"}.get(status, what.capitalize())
    return {
        "kind": "card",
        "status": "info" if status == "PENDING" else ("failed" if status == "REJECTED" else "done"),
        "source": "gate",
        "title": title,
        "detail": reason or item.get("message") or "",
        "data": {"type": "change_approval" if item.get("approval_id") else "risk_review",
                 **({"node": item["node"]} if item.get("node") else {}), "gate": item.get("gateway") or RISK_GATE, "gate_status": status,
                 "decided_by": actor, "reason": reason, **ev},
    }


# ---------------------------------------------------------------- Langfuse scores
# Every gate decision is a score on the mission trace, so the thresholds can be tuned against what happened later
# (evaluator scores, RED step checks, reviewers' decisions): holds nearly always approved mean a threshold is too
# tight; missions that went through and then scored badly mean it is too loose.
RISK_SCORE = "gate.risk_review"
DECISION_SCORE = "gate.risk_review.decision"


def audit_score(decision: Any, risk_score: Any, error_message: Any, metadata: Optional[Dict[str, Any]],
                band: str) -> Dict[str, Any]:
    """The audit's risk as a NUMERIC score, with the band it fell in (CATEGORICAL scores cannot carry the number)."""
    t = thresholds(metadata)
    failed = audit_failed(error_message)
    risk = None if failed else _num(risk_score, None)
    return {"name": RISK_SCORE, "value": risk if risk is not None else 1.0, "data_type": "NUMERIC",
            "comment": (f"{band}: " + ("the audit could not run" if failed else f"risk {risk}")
                        + f" (hold at {t['hold_at']:g}, halt at {t['halt_at']:g})"),
            "metadata": {"band": band, "audit_decision": str(decision or ""), "audit_failed": failed,
                         "hold_at": t["hold_at"], "halt_at": t["halt_at"],
                         "mode": t["on_halt"]}}


def decision_score(status: str, actor: Optional[str] = None, reason: Optional[str] = None,
                   timed_out: bool = False) -> Dict[str, Any]:
    """A reviewer's decision on a hold: APPROVED, REJECTED or TIMED_OUT."""
    value = "TIMED_OUT" if timed_out else ("APPROVED" if str(status or "").upper() in ("APPROVED", "COMPLETED")
                                          else "REJECTED")
    return {"name": DECISION_SCORE, "value": value, "data_type": "CATEGORICAL",
            "comment": (f"{value.lower().replace('_', ' ')}" + (f" by {actor}" if actor else "")
                        + (f": {reason}" if reason else ""))[:1000],
            "metadata": {"decided_by": actor, "reason": reason}}


# ---------------------------------------------------------------- other runtime holds (budget, plan)
# The same mechanism as RISK_REVIEW: a gate item in the workflow, cleared by gate_update_signal through
# consent-management's clearance, a timeline card per state, a rejection when nobody decides in time.
BUDGET_GATE = "RUNTIME_BUDGET"
PLAN_GATE = "RUNTIME_PLAN"
RUNTIME_GATES = (RISK_GATE, BUDGET_GATE, PLAN_GATE)      # the platform's; an agent's own gates: agents/agent_gates.py
_TITLES = {RISK_GATE: "risk review", BUDGET_GATE: "budget review", PLAN_GATE: "plan review"}


def is_runtime_gate(gate: Any) -> bool:
    return str(gate or "").upper() in RUNTIME_GATES


def runtime_hold_gate(gateway: str, message: str, evidence: Dict[str, Any], metadata: Optional[Dict[str, Any]],
                      approver: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    t = thresholds(metadata)
    approver = approver or {}
    return {
        "gateway": gateway,
        "status": "PENDING",
        "phase": "RUNTIME",
        "actor": approver.get("actor"),
        "actor_expression": approver.get("actor_expression") or (
            None if approver.get("actor") else (t.get("approver") or TENANT_ADMIN)),
        "insert_decision": False,
        "message": message,
        "evidence": {**evidence, "review_hours": t["review_hours"]},
    }


def plan_band(confidence: Any, metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The plan's confidence against the policy's plan.min_confidence: proceed, or hold (shadow: 'would hold')."""
    from guardianhub.agents import governance
    resolved = governance.policy(metadata)
    floor = _num((resolved["policy"].get("plan") or {}).get("min_confidence"), 0.0)
    conf = _num(confidence, None)
    low = conf is not None and floor > 0 and conf < floor
    return {"band": "hold" if low else "proceed", "confidence": conf, "min_confidence": floor,
            "enforce": governance.enforced(resolved)}
