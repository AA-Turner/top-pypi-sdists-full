"""
One step waits for a person at a gate its agent declared (agent_gates.py: AIOps's CHANGE). A step whose ability the mission's policy sets to `ask` opens it. One approval, for one action
on one target, used once. Plan (guardianhub): docs/plans/active/purpose-policy-and-tool-enforcement-2026-12-26.md, 5.

    the step's activity   abilities.check_step finds no approval on record: the step answers NEEDS_APPROVAL, nothing ran
    the step dispatcher   (workflows/change_request.py) asks the mission, waits, and runs the step again with the approval
    the mission           (mission_skeleton) opens the agent's gate, waits for the person, writes the decision to the ledger
    the step's activity   reads the decision from the ledger, marks it used, and only then runs

What the step carries is never believed: the ledger's record is. It names the run, the step and a fingerprint of the tool and
its arguments, so an approval fits nothing else and no later run. No gate declared by the agent, no answer
in time, a record that cannot be read or written: each is a no. This module is pure; the workflow may call it.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Iterable, Optional

from guardianhub.agents import agent_gates
from guardianhub.agents.step_events import safe_args

NEEDS_APPROVAL = "NEEDS_APPROVAL"
RECORD = "change_"                          # + step id: the ledger row of the decision on that step
APPROVED_STEP = "approved_change"           # the run's latest approval, read by agents that check it themselves
APPROVED, REJECTED = "APPROVED", "REJECTED"
# How a step is run, not what it does: another timeout is still the same change
RUN_ARGS = frozenset({"approval", "timeout_seconds", "retry_attempts", "task_queue", "remote_task_queue", "rerun_on_restart",
                      "step_support"})
_SECRET = ("password", "secret", "token", "api_key", "apikey", "credential")


def _dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _args(step: Dict[str, Any]) -> Dict[str, Any]:
    args = _dict(step.get("tool_args") or step.get("action_input"))
    return {k: v for k, v in args.items() if k not in RUN_ARGS}


def fingerprint(tool: str, step: Dict[str, Any]) -> str:
    """What was approved: the tool and every argument that decides what it does."""
    text = json.dumps([tool, _args(step)], sort_keys=True, default=str, ensure_ascii=True)
    return hashlib.sha256(text.encode()).hexdigest()


def target_of(step: Dict[str, Any]) -> Dict[str, Any]:
    """{shown, hidden}: the arguments a person decides on, and the names of those the card may not show."""
    args = _args(step)
    shown = {k: v for k, v in safe_args(args).items() if not any(s in k.lower() for s in _SECRET)}
    return {"shown": shown, "hidden": sorted(str(k) for k in args if k not in shown)}


# ---------------------------------------------------------------- the step's side

def request_of(tool: str, step: Dict[str, Any], abilities: Iterable[str], level: Optional[str] = None,
               meta: Optional[Dict[str, Any]] = None, used_before: bool = False,
               gate: Optional[Dict[str, Any]] = None, what: Optional[str] = None) -> Dict[str, Any]:
    meta, target = _dict(meta), target_of(step)
    return {"step_id": str(step.get("step_id")), "tool": tool, "fingerprint": fingerprint(tool, step),
            "action": what[:400] if what else str(step.get("step_name") or meta.get("action_directive") or tool).replace("_", " ")[:160],
            "abilities": list(abilities), "set_by": level, "target": target["shown"], "not_shown": target["hidden"],
            "undo": meta.get("undo"), "used_before": used_before, "gate": gate}


def standing(record: Any, session_id: str, tool: str, step: Dict[str, Any]) -> str:
    """What the ledger's record says about this step as it is now: approved | used | rejected | none."""
    record = _dict(record)
    if (record.get("session_id") != session_id or record.get("step_id") != str(step.get("step_id"))
            or record.get("fingerprint") != fingerprint(tool, step)):
        return "none"
    if record.get("decision") == REJECTED:
        return "rejected"
    if record.get("decision") != APPROVED or not record.get("approved_by") or not record.get("approval_id"):
        return "none"
    return "used" if record.get("claimed_at") else "approved"


def given_before(record: Any, session_id: str, tool: str, step: Dict[str, Any], together: Any = None) -> bool:
    """Whether an administrator's "Apply fix" (Sutram, security/approvals.py) started this run for this very change, so nobody
    has to be asked again. It names the run, one action and one target. A decision at a gate is no such approval: it names
    the step it was for. `together`: {action: [tools]}, the steps that finish the approved action (agent_gates)."""
    record, args = _dict(record), _args(step)
    action, target = record.get("action"), _dict(record.get("target"))
    if (not record.get("approval_id") or not record.get("approved_by") or record.get("session_id") != session_id
            or record.get("step_id") or record.get("fingerprint") or not target):
        return False
    if not (tool == action and not record.get("used_at")) and tool not in (_dict(together).get(action) or ()):
        return False
    named = {**args, "namespace": args.get("namespace") or args.get("target_ci")}
    return all(value and named.get(key) == value for key, value in target.items())


def record_given(given: Dict[str, Any], session_id: str, tool: str, step: Dict[str, Any]) -> Dict[str, Any]:
    """The step's own record of such an approval, so that it is used once like any other."""
    return {"approval_id": given["approval_id"], "session_id": session_id, "step_id": str(step.get("step_id")), "decision": APPROVED,
            "action": tool, "target": target_of(step)["shown"], "fingerprint": fingerprint(tool, step),
            "approved_by": given["approved_by"], "reason": given.get("note"), "decided_at": given.get("approved_at"),
            "given_with": "apply_fix"}


def waiting(result: Any) -> Optional[Dict[str, Any]]:
    """The request in a step's answer, when the step waits for an approval."""
    data = _dict(_dict(result).get("data"))
    asked = _dict(data.get("request"))
    return asked if data.get("status") == NEEDS_APPROVAL and asked.get("fingerprint") else None


def refused(result: Dict[str, Any], why: str) -> Dict[str, Any]:
    """The step's answer once nobody approved: the mission goes on without it and says so."""
    data = {k: v for k, v in _dict(result.get("data")).items() if k != "request"}
    return {**result, "attained": False, "status": "NOT_ALLOWED", "error": f"Not allowed: {why}",
            "data": {**data, "status": "NOT_ALLOWED", "reason": why}}


# ---------------------------------------------------------------- the mission's side

def gate_of(asked: Dict[str, Any]) -> tuple:
    """(the gate the agent declared for this request, None), or (None, why it cannot be opened)."""
    declared = asked.get("gate")
    wrong = "this agent has no gate for it" if not declared else agent_gates.problem(declared)
    if wrong:
        return None, wrong
    return {"gateway": declared["gate"], "actor": None, "actor_expression": declared["approver"], "title": declared.get("title"),
            "node": declared.get("node") or agent_gates.NODE}, None


def is_agent_gate(gates: Any, name: Any) -> bool:
    """Whether `name` is a gate one step waits at: only _decide_change may move it."""
    return any(isinstance(g, dict) and g.get("approval_id") and g.get("gateway") == str(name or "").strip().upper()
               for g in gates or [])


def gate_item(gate: Dict[str, Any], asked: Dict[str, Any], approval_id: str, hours: float) -> Dict[str, Any]:
    """The pending gate a person decides on. `approval_id` names this one request: a decision must carry it."""
    again = " It was approved before, but that attempt was cut off and nobody knows how far it came." if asked.get("used_before") else ""
    return {**gate, "status": "PENDING", "phase": "RUNTIME", "insert_decision": False, "approval_id": approval_id,
            "message": f"The agent wants to: {asked.get('action')}. Approve this one change, or reject it.{again}",
            "evidence": {**{k: asked.get(k) for k in ("step_id", "tool", "action", "abilities", "set_by", "target", "not_shown",
                                                      "undo", "used_before")}, "approval_id": approval_id, "review_hours": hours}}


def decision_problem(item: Optional[Dict[str, Any]], payload: Dict[str, Any]) -> Optional[str]:
    """Why a gate signal does not decide this change (None: it does)."""
    if not item or item.get("status") != "PENDING":
        return "no change is waiting for a decision"
    if payload.get("approval_checked") is not True or not payload.get("actor"):
        return "a change is decided by a signed-in person, checked by consent-management"
    if payload.get("approval_id") != item.get("approval_id"):
        return "the decision does not name the change that is waiting"
    if payload.get("status") not in (APPROVED, REJECTED):
        return f"'{payload.get('status')}' is not a decision"
    return None


def record_of(item: Dict[str, Any], asked: Dict[str, Any], session_id: str, at: str) -> Dict[str, Any]:
    """The ledger's record. The same fields an administrator's approval in Sutram leaves, so agents check either alike."""
    return {"approval_id": item.get("approval_id"), "session_id": session_id, "step_id": asked.get("step_id"),
            "decision": item.get("status"), "action": asked.get("tool"), "target": asked.get("target") or {},
            "fingerprint": asked.get("fingerprint"), "approved_by" if item.get("status") == APPROVED else "rejected_by": item.get("decided_by"),
            "reason": item.get("reason"), "decided_at": at}


def answer_of(item: Dict[str, Any], recorded: bool) -> Dict[str, Any]:
    """What the waiting step is told: {approved, approval_id, by, why}."""
    if item.get("status") == APPROVED:
        return {"approved": recorded, "approval_id": item.get("approval_id"), "by": item.get("decided_by"),
                "why": None if recorded else "the approval could not be recorded, so nothing was changed"}
    by, reason = item.get("decided_by"), item.get("reason")
    return {"approved": False, "approval_id": item.get("approval_id"), "by": by,
            "why": f"rejected by {by}{f': {reason}' if reason else ''}" if by else (reason or "nobody approved it")}
