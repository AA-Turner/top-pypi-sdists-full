"""
Runtime gates: a mission can be held for a person during execution, not only at preflight. Plan:
docs/plans/active/mission-gates-purpose-and-runtime.md (guardianhub), part 2.

Step 1, the tactical audit. Its HALT used to end the mission whatever the reason, with no one able to look and allow
it: a plan scored 0.71 against a 0.7 threshold died the same way as one scored 0.99, and so did every run while the
audit's model was rate-limited (10 Dec). Now the audit's answer falls in a band:

    proceed   risk below the hold threshold (risk_threshold, 0.7) and the audit did not say HALT
    hold      risk from the hold threshold up to the halt threshold (risk_halt_at, 0.9), the audit said HALT at a
              lower risk, or the audit could not run: a RISK_REVIEW gate is added and the workflow waits for a
              tenant admin to approve or reject it (consent-management /v1/mission/gateway/clearance), for at most
              risk_review_hours (24); no decision is a rejection
    halt      risk at or above the halt threshold: the mission ends, as before

A mission sets risk_review_mode="halt" in its metadata to keep the old behaviour (every HALT ends it).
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


def thresholds(metadata: Optional[Dict[str, Any]]) -> Dict[str, float]:
    meta = metadata or {}
    hold_at = _num(meta.get("risk_threshold"), DEFAULT_HOLD_AT)
    halt_at = max(_num(meta.get("risk_halt_at"), DEFAULT_HALT_AT), hold_at)
    hours = _num(meta.get("risk_review_hours"), DEFAULT_REVIEW_HOURS)
    return {"hold_at": hold_at, "halt_at": halt_at, "review_hours": hours if hours > 0 else DEFAULT_REVIEW_HOURS}


def audit_failed(error_message: Any) -> bool:
    return str(error_message or "").startswith("LLM_AUDIT_FAILURE")


def audit_band(decision: Any, risk_score: Any, error_message: Any, metadata: Optional[Dict[str, Any]]) -> str:
    """proceed, hold or halt for the tactical audit's answer."""
    meta = metadata or {}
    said_halt = str(decision or "").upper() == "HALT"
    if str(meta.get("risk_review_mode") or "").lower() == "halt":
        return "halt" if said_halt else "proceed"
    if audit_failed(error_message):
        return "hold"
    t = thresholds(meta)
    risk = _num(risk_score, 1.0)
    if risk >= t["halt_at"]:
        return "halt"
    if risk >= t["hold_at"] or said_halt:
        return "hold"
    return "proceed"


def risk_review_gate(decision: Any, risk_score: Any, justification: Any, error_message: Any,
                     metadata: Optional[Dict[str, Any]], approver: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The RISK_REVIEW gate item: who clears it (a staged RISK_REVIEW gateway's approver, else a tenant admin) and
    the evidence its card shows."""
    t = thresholds(metadata)
    failed = audit_failed(error_message)
    risk = _num(risk_score, 1.0)
    why = (f"the safety audit could not run ({str(error_message)[len('LLM_AUDIT_FAILURE: '):][:200]})" if failed
           else f"the safety audit scored the plan's risk {risk:.2f} (hold at {t['hold_at']:.2f}, "
                f"halt at {t['halt_at']:.2f})")
    approver = approver or {}
    return {
        "gateway": RISK_GATE,
        "status": "PENDING",
        "phase": "RUNTIME",
        "actor": approver.get("actor"),
        "actor_expression": approver.get("actor_expression") or (None if approver.get("actor") else TENANT_ADMIN),
        "insert_decision": False,
        "message": f"Held for review: {why}. Approve to run the plan, or reject to stop the mission.",
        "evidence": {
            "risk_score": None if failed else risk,
            "hold_at": t["hold_at"],
            "halt_at": t["halt_at"],
            "decision": str(decision or ""),
            "audit_failed": failed,
            "justification": str(justification or "")[:1500],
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
    title = {"PENDING": "Held for risk review",
             "APPROVED": f"Risk review approved{f' by {actor}' if actor else ''}",
             "COMPLETED": f"Risk review approved{f' by {actor}' if actor else ''}",
             "REJECTED": f"Risk review rejected{f' by {actor}' if actor else ''}"}.get(status, "Risk review")
    return {
        "kind": "card",
        "status": "info" if status == "PENDING" else ("failed" if status == "REJECTED" else "done"),
        "source": "gate",
        "title": title,
        "detail": reason or item.get("message") or "",
        "data": {"type": "risk_review", "gate": item.get("gateway") or RISK_GATE, "gate_status": status,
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
                         "mode": str((metadata or {}).get("risk_review_mode") or "review")}}


def decision_score(status: str, actor: Optional[str] = None, reason: Optional[str] = None,
                   timed_out: bool = False) -> Dict[str, Any]:
    """A reviewer's decision on a hold: APPROVED, REJECTED or TIMED_OUT."""
    value = "TIMED_OUT" if timed_out else ("APPROVED" if str(status or "").upper() in ("APPROVED", "COMPLETED")
                                          else "REJECTED")
    return {"name": DECISION_SCORE, "value": value, "data_type": "CATEGORICAL",
            "comment": (f"{value.lower().replace('_', ' ')}" + (f" by {actor}" if actor else "")
                        + (f": {reason}" if reason else ""))[:1000],
            "metadata": {"decided_by": actor, "reason": reason}}
