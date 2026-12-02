"""
Step outcome: the small, domain-free contract between an agent's steps and everything generic that reads them
(lessons in guardianhub.agents.lessons, Sutram's mission verdict, the mission ledger, the studio).

An agent keeps its own statuses and detail in a step's `data` (aiops: STILL_LOGGED, FOUND, ...; an email agent:
MISROUTED, ...) and adds ONE normalized `data["outcome"]` saying what the step established:

    check    is the problem there right now?      present: True | False | None (None = could not answer)
    finding  what is wrong, and where              found, cause, location, component, anchor, still_present,
                                                   verified (False = contradicted by the entity graph), next_step
    change   was something changed?                applied, action

    data["outcome"] = outcome.check(present=True, reason="raised 2x by tenant in 120 min")
    data["outcome"] = outcome.finding(True, cause="...", location="config", anchor="ns/svc#KEY", still_present=True)
    data["outcome"] = outcome.change(applied=True, action="restart_workload")

Generic code reads only `outcome`, never an agent's statuses, so a new domain (mail, documents, CMDB) gets lessons,
anchors, the Context Center and verdicts by mapping its own results onto these three roles. Steps without an
outcome (planning, notifications) are ignored by those readers.
"""
from typing import Any, Dict, Iterable, List, Optional

CHECK, FINDING, CHANGE = "check", "finding", "change"
ROLES = (CHECK, FINDING, CHANGE)


def _clean(d: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in d.items() if v is not None}


def check(present: Optional[bool], reason: Optional[str] = None, **extra: Any) -> Dict[str, Any]:
    """The problem is (True) / is not (False) there now; None when the check could not answer (say why)."""
    return _clean({"role": CHECK, "present": present, "reason": reason, **extra}) | {"present": present}


def finding(found: bool, cause: Optional[str] = None, location: Optional[str] = None,
            component: Optional[str] = None, anchor: Optional[str] = None, still_present: Optional[bool] = None,
            verified: Optional[bool] = None, next_step: Optional[str] = None, **extra: Any) -> Dict[str, Any]:
    """A located cause (found=True) or none (found=False). anchor: the graph entity it is about; still_present: the
    cause is still deployed/in effect even if the symptom is quiet; verified=False: the entity graph contradicts it."""
    return _clean({"role": FINDING, "found": bool(found), "cause": cause, "location": location,
                   "component": component, "anchor": anchor, "still_present": still_present,
                   "verified": verified, "next_step": next_step, **extra})


def change(applied: bool, action: Optional[str] = None, **extra: Any) -> Dict[str, Any]:
    """Something was (applied=True) or was not changed."""
    return _clean({"role": CHANGE, "applied": bool(applied), "action": action, **extra})


def _get(obj: Any, key: str, default: Any = None) -> Any:
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


def outcome_of(report: Any) -> Optional[Dict[str, Any]]:
    """The normalized outcome of a step report (or of a compact step summary carrying `outcome`), or None."""
    o = _get(report, "outcome")
    if not isinstance(o, dict):
        data = _get(report, "data")
        o = data.get("outcome") if isinstance(data, dict) else None
    return o if isinstance(o, dict) and o.get("role") in ROLES else None


def step_outcomes(step_reports: Iterable[Any]) -> List[Dict[str, Any]]:
    """Compact per-step summary for the orchestrator (completion callback `intelligence_package.steps`)."""
    out = []
    for r in step_reports or []:
        data = _get(r, "data") or {}
        data = data if isinstance(data, dict) else {}
        not_run = data.get("status") == "NOT_IMPLEMENTED" or data.get("performed") is False
        attained = _get(r, "attained") is True
        out.append({"step_id": _get(r, "step_id"), "tool_name": _get(r, "tool_name"),
                    "status": "not_performed" if not_run else ("completed" if attained else "failed"),
                    "attained": attained, "result_status": data.get("status"), "reason": data.get("reason"),
                    "outcome": outcome_of(r)})
    return out


def checks_state(outcomes: Iterable[Optional[Dict[str, Any]]]) -> Optional[str]:
    """Across the run's checks: 'present' (any found the problem), 'unknown' (none did, but one could not answer),
    'absent' (all answered no), None (no checks ran)."""
    checks = [o for o in outcomes if o and o.get("role") == CHECK]
    if not checks:
        return None
    if any(o.get("present") is True for o in checks):
        return "present"
    if any(o.get("present") is None for o in checks):
        return "unknown"
    return "absent"
