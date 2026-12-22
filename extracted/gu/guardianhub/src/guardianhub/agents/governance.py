"""
The runtime policy a mission runs under, as every check reads it. Plan:
docs/plans/active/dna-governance-and-one-trace-2026-12-20.md (guardianhub), part A; models: models/governance.py.

    policy(metadata, agent_defaults) -> {"policy": {...complete...}, "sources": {"risk.hold_at": "profile", ...},
                                         "profile": name or None, "matched_by": ... or None}

Layers, the later one winning:

    platform   DEFAULTS below
    agent      the agent's own defaults (MISSION_BUDGET_USD / _TOKENS, read by the caller: never env here)
    metadata   the legacy loose keys: risk_threshold, risk_halt_at, risk_review_hours, risk_review_mode,
               budget_usd, budget_tokens
    profile    metadata.governance.policy: the gateway profile's runtime_policy, stamped by Sutram
    dna        metadata.mission_dna.governance.overrides: tighten only (a lower budget or risk bar, a higher
               confidence bar, more step classes held, enforce over shadow, halt over review, hold over warn)

Pure and deterministic: mission_skeleton calls it inside the workflow.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, Optional, Tuple

DEFAULTS: Dict[str, Any] = {
    "mode": "shadow",
    "risk": {"hold_at": 0.7, "halt_at": 0.9, "on_halt": "review"},
    "budget": {"usd": 0.25, "tokens": 3_000_000.0, "on_over": "warn"},
    "plan": {"min_confidence": 0.0},
    "steps": {"hold": []},
    "purpose": {"required": False},
    "review": {"approver": None, "timeout_hours": 24.0},
}

# legacy metadata key -> (section, field)
LEGACY = {
    "risk_threshold": ("risk", "hold_at"),
    "risk_halt_at": ("risk", "halt_at"),
    "risk_review_hours": ("review", "timeout_hours"),
    "budget_usd": ("budget", "usd"),
    "budget_tokens": ("budget", "tokens"),
}

# For overrides: how a value is tightened
_RANK = {"mode": ("shadow", "enforce"), "on_halt": ("review", "halt"), "on_over": ("warn", "hold")}
_LOWER_IS_STRICTER = {("risk", "hold_at"), ("risk", "halt_at"), ("review", "timeout_hours")}
_LIMITS = {("budget", "usd"), ("budget", "tokens")}     # lower is stricter; 0 means no limit


def _num(value: Any) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _clean(raw: Any) -> Dict[str, Any]:
    """A partial policy with only the values a RuntimePolicy accepts (anything else is dropped, never trusted)."""
    try:
        from guardianhub.models.governance import RuntimePolicy
        return RuntimePolicy.model_validate(_dict(raw)).model_dump(exclude_none=True)
    except Exception:
        out: Dict[str, Any] = {}
        for section, fields in _dict(raw).items():
            if section == "mode" and fields in _RANK["mode"]:
                out["mode"] = fields
            elif section in DEFAULTS and isinstance(fields, dict):
                try:
                    from guardianhub.models import governance as g
                    model = {"risk": g.RiskPolicy, "budget": g.BudgetPolicy, "plan": g.PlanPolicy,
                             "steps": g.StepPolicy, "purpose": g.PurposePolicy, "review": g.ReviewPolicy}[section]
                    out[section] = model.model_validate(fields).model_dump(exclude_none=True)
                except Exception:
                    continue
        return out


def _layer(policy: Dict[str, Any], sources: Dict[str, str], partial: Dict[str, Any], source: str) -> None:
    for section, value in partial.items():
        if section == "mode":
            policy["mode"] = value
            sources["mode"] = source
            continue
        for field, v in _dict(value).items():
            policy.setdefault(section, {})[field] = copy.deepcopy(v)
            sources[f"{section}.{field}"] = source


def _tighten(policy: Dict[str, Any], sources: Dict[str, str], partial: Dict[str, Any], source: str) -> None:
    for section, value in partial.items():
        if section == "mode":
            ranks = _RANK["mode"]
            if ranks.index(value) > ranks.index(policy.get("mode", "shadow")):
                policy["mode"], sources["mode"] = value, source
            continue
        for field, v in _dict(value).items():
            cur = policy.setdefault(section, {}).get(field)
            key = (section, field)
            new = cur
            if field in _RANK:
                ranks = _RANK[field]
                new = v if cur not in ranks or ranks.index(v) > ranks.index(cur) else cur
            elif key in _LIMITS:
                a, b = _num(cur), _num(v)
                if b is not None and b > 0 and (a is None or a <= 0 or b < a):
                    new = v
            elif key in _LOWER_IS_STRICTER:
                a, b = _num(cur), _num(v)
                new = v if b is not None and (a is None or b < a) else cur
            elif key == ("plan", "min_confidence"):
                a, b = _num(cur), _num(v)
                new = v if b is not None and (a is None or b > a) else cur
            elif key == ("steps", "hold"):
                merged = list(dict.fromkeys(list(cur or []) + list(v or [])))
                new = merged if merged != list(cur or []) else cur
            elif key == ("purpose", "required"):
                new = bool(cur) or bool(v)
            elif key == ("review", "approver"):
                new = cur or v           # the DNA cannot replace the profile's approver
            if new != cur:
                policy[section][field] = new
                sources[f"{section}.{field}"] = source


def _legacy(metadata: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for key, (section, field) in LEGACY.items():
        if metadata.get(key) not in (None, ""):
            v = _num(metadata.get(key))
            if v is not None:
                out.setdefault(section, {})[field] = v
    if str(metadata.get("risk_review_mode") or "").lower() == "halt":
        out.setdefault("risk", {})["on_halt"] = "halt"
    return _clean(out)


def stamped(metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """metadata.governance as Sutram stamped it: {profile, matched_by, policy}, or {}."""
    return _dict(_dict(metadata).get("governance"))


def dna_governance(metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return _dict(_dict(_dict(metadata).get("mission_dna")).get("governance"))


def policy(metadata: Optional[Dict[str, Any]], agent_defaults: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    meta = _dict(metadata)
    pol: Dict[str, Any] = copy.deepcopy(DEFAULTS)
    sources: Dict[str, str] = {}
    _layer(pol, sources, _clean(agent_defaults), "agent")
    _layer(pol, sources, _legacy(meta), "metadata")
    stamp = stamped(meta)
    _layer(pol, sources, _clean(stamp.get("policy")), "profile")
    _tighten(pol, sources, _clean(dna_governance(meta).get("overrides")), "dna")
    if _num(pol["risk"].get("halt_at")) is not None and _num(pol["risk"].get("hold_at")) is not None:
        pol["risk"]["halt_at"] = max(float(pol["risk"]["halt_at"]), float(pol["risk"]["hold_at"]))
    return {"policy": pol, "sources": sources,
            "profile": stamp.get("profile") or dna_governance(meta).get("profile"),
            "matched_by": stamp.get("matched_by") or ("dna" if dna_governance(meta).get("profile") else None)}


def enforced(resolved: Dict[str, Any]) -> bool:
    return _dict(resolved.get("policy")).get("mode") == "enforce"


def budget_limits(resolved: Dict[str, Any]) -> Tuple[float, float]:
    b = _dict(_dict(resolved.get("policy")).get("budget"))
    return max(_num(b.get("usd")) or 0.0, 0.0), max(_num(b.get("tokens")) or 0.0, 0.0)


def for_agents(metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The part of a mission's metadata the governance reads (to pass to an activity without the rest)."""
    meta = _dict(metadata)
    out = {k: meta[k] for k in (*LEGACY, "risk_review_mode", "governance") if k in meta}
    gov = dna_governance(meta)
    if gov:
        out["mission_dna"] = {"governance": gov}
    return out


def summary(resolved: Dict[str, Any]) -> Dict[str, Any]:
    """The ledger row lifecycle.governance: the profile, the mode and each value with where it came from."""
    pol = _dict(resolved.get("policy"))
    return {"profile": resolved.get("profile"), "matched_by": resolved.get("matched_by"), "mode": pol.get("mode"),
            "policy": pol, "sources": resolved.get("sources") or {}}
