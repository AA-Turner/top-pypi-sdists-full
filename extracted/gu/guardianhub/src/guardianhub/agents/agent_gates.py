"""
The gates an agent declares for its own work. Plan (guardianhub): docs/plans/active/gate-personas-2026-12-24.md, "Who
declares a gate".

    Sutram     the default gates every mission can meet before it starts: consent, the data principal, the DNA (Dhruv)
    an agent   its own, which open while it works: AIOps's CHANGE, LexGuard's filing gates, and so on

Every agent the same way: a file per gate, specs/gates/<name>.json. The SDK reads them when the agent starts
(SovereignSpecialistBase) and asks at them when a step runs (dispatch_temporal_step). An agent writes no code for it.

    {"gate": "CHANGE", "title": "A change waits for approval", "abilities": ["change_data", "run_commands"],
     "approver": "user.role == 'admin'", "node": "/admin/nodes/change-approval"}

abilities   what opens it, first way: the mission's policy decides whether a step may run, must ask, or never may. When it must ask for one of these,
            this gate opens. An agent with no gate for it gets a no: nobody else declares it on the agent's behalf.
steps       what opens it, second way: tools that always wait here, whatever the policy allows and also while the policy is
            only watched (shadow), such as filing a return. The policy can still forbid them.
approver    who decides, in the words of gate_roles. consent-management checks the signed-in user against it.
together    {action: [tools]}: when an administrator approved an action with "Apply fix", these steps of the same run on the same
            target finish it and do not ask again (a code fix, and the pull request it ends in).
node        the SDUI layout the person sees.

A declaration grants nothing: without one there is no way to ask. It travels with the step's request, so a mission that is
running keeps the gate it was asked with.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from guardianhub.agents import gate_roles

NODE = "/admin/nodes/change-approval"
# Sutram's gates and the platform's own holds. An agent cannot declare one of these, so it cannot decide who clears it.
RESERVED = frozenset({"IGNITION", "DNA_RESOLUTION", "PURPOSE", "PROPOSAL", "ENTITY", "CONSENT", "CONSENT_VALIDATION",
                      "EMPLOYEE_ONBOARDING", "DATA_PRINCIPAL", "RISK_REVIEW", "RUNTIME_BUDGET", "RUNTIME_PLAN"})
_NAME = re.compile(r"[A-Z][A-Z0-9_]{2,39}")
_DECLARED: Dict[str, Dict[str, Any]] = {}


def problem(gate: Any) -> Optional[str]:
    """Why this is no gate an agent may have (None: it is one). The mission asks this again before it opens one."""
    if not isinstance(gate, dict):
        return "it is not a gate"
    name, approver = str(gate.get("gate") or ""), gate.get("approver")
    if not _NAME.fullmatch(name):
        return f"'{name}' is not a gate's name (capital letters, digits and _)"
    if name in RESERVED:
        return f"{name} is a platform gate, not an agent's"
    if not gate_roles.readable(approver) or str(approver).strip() == gate_roles.ALWAYS:
        return f"{name}: '{approver}' does not say who approves"
    return None


def declare(gate: str, *, abilities: Iterable[str] = (), steps: Iterable[str] = (), approver: str = gate_roles.ADMIN, title: Optional[str] = None,
            node: Optional[str] = None, together: Optional[Dict[str, Iterable[str]]] = None) -> Dict[str, Any]:
    from guardianhub.agents.abilities import check_names
    found = {"gate": str(gate or "").strip().upper(), "abilities": check_names(abilities),
             "steps": [str(s) for s in steps], "approver": approver,
             "title": title or f"{str(gate).replace('_', ' ').capitalize()} waits for approval", "node": node or NODE,
             "together": {str(action): [str(t) for t in tools] for action, tools in (together or {}).items()}}
    wrong = problem(found) or (None if found["abilities"] or found["steps"] else f"{found['gate']} opens for nothing")
    taken = [g["gate"] for g in _DECLARED.values() if g["gate"] != found["gate"]
             and (set(g["abilities"]) & set(found["abilities"]) or set(g["steps"]) & set(found["steps"]))]
    if wrong or taken:
        raise ValueError(wrong or f"{found['gate']}: {taken[0]} already opens for one of these")
    _DECLARED[found["gate"]] = found
    return found


def load(folder: Any = "specs/gates") -> List[str]:
    """Declares every gate in the agent's folder. A file that is wrong stops the agent's start: a gate that is missing
    without anyone noticing would refuse every change."""
    names = []
    for path in sorted(Path(folder).glob("*.json")):
        spec = json.loads(path.read_text(encoding="utf-8"))
        try:
            names.append(declare(spec.get("gate"), **{k: v for k, v in spec.items() if k not in ("gate", "description")})["gate"])
        except (TypeError, ValueError) as e:
            raise ValueError(f"{path.name}: {e}") from e
    return names


def for_abilities(needs: Iterable[str]) -> Optional[Dict[str, Any]]:
    """The one gate of this agent that covers everything a step has to ask for."""
    needs = set(needs)
    return next((g for g in _DECLARED.values() if needs and needs <= set(g["abilities"])), None)


def for_step(tool: str) -> Optional[Dict[str, Any]]:
    """The gate this step always waits at, whatever the policy says."""
    return next((g for g in _DECLARED.values() if tool in g["steps"]), None)


def declared() -> List[Dict[str, Any]]:
    return [dict(g) for g in _DECLARED.values()]


def _reset() -> None:
    _DECLARED.clear()
