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
    lineage    metadata.governance.tighter: what the tenant set for this lineage or DNA; tighten only, like the next
    dna        metadata.mission_dna.governance.overrides: tighten only (a lower budget or risk bar, a higher
               confidence bar, more step classes held, enforce over shadow, halt over review, hold over warn)

Pure and deterministic: mission_skeleton calls it inside the workflow.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, Optional, Tuple

from guardianhub.agents.setting_rules import describe, tighten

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

# The settings every agent has, and how each may be made stricter (setting_rules). A person sets them on the gateway
# profile and, for one kind of work, on the lineage or the DNA.
def _setting(section: str, field: str, kind: str, way: str, say: str, **more: Any) -> Dict[str, Any]:
    return {"type": kind, "x-tighten": way, "description": say, "default": DEFAULTS[section][field], **more}


COMMON: Dict[str, Any] = {"type": "object", "properties": {
    "mode": {"type": "string", "enum": ["shadow", "enforce"], "x-tighten": "higher", "default": DEFAULTS["mode"],
             "description": "Watch and record only, or really stop the work"},
    "risk": {"type": "object", "properties": {
        "hold_at": _setting("risk", "hold_at", "number", "lower", "The risk from which a person reviews the plan", minimum=0, maximum=1),
        "halt_at": _setting("risk", "halt_at", "number", "lower", "The risk from which the work ends", minimum=0, maximum=1),
        "on_halt": _setting("risk", "on_halt", "string", "higher", "Hold a stopped plan for a person, or end the work", enum=["review", "halt"])}},
    "budget": {"type": "object", "properties": {
        "usd": _setting("budget", "usd", "number", "lower", "Limit on AI cost per run, in dollars (0: none)", minimum=0, **{"x-zero-is-none": True}),
        "tokens": _setting("budget", "tokens", "number", "lower", "Limit on AI tokens per run (0: none)", minimum=0, **{"x-zero-is-none": True}),
        "on_over": _setting("budget", "on_over", "string", "higher", "Past the limit: warn, or wait for a person", enum=["warn", "hold"])}},
    "plan": {"type": "object", "properties": {
        "min_confidence": _setting("plan", "min_confidence", "number", "higher", "Hold a plan the agent is less sure of than this", minimum=0, maximum=1)}},
    "steps": {"type": "object", "properties": {
        "hold": _setting("steps", "hold", "array", "more", "Kinds of steps that wait for a person", items={"enum": ["write", "destructive", "external_send"]})}},
    "purpose": {"type": "object", "properties": {
        "required": _setting("purpose", "required", "boolean", "on", "Hold the work until it has a purpose")}},
    "review": {"type": "object", "properties": {
        "approver": _setting("review", "approver", "string", "fixed", "Who clears a hold"),
        "timeout_hours": _setting("review", "timeout_hours", "number", "lower", "Hours without a decision that count as no")}}}}
_WAYS = describe(COMMON)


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
            if section == "mode" and fields in ("shadow", "enforce"):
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
        for path, v in {"mode": value}.items() if section == "mode" else {f"{section}.{f}": x for f, x in _dict(value).items()}.items():
            holder, field = (policy, "mode") if path == "mode" else (policy.setdefault(section, {}), path.split(".", 1)[1])
            cur = holder.get(field)
            # An approver may be named where none is; a named one is never replaced
            new = (cur or v) if path == "review.approver" else tighten(_WAYS[path], cur, copy.deepcopy(v))[0]
            if new != cur:
                holder[field], sources[path] = new, source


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
    # What the tenant made stricter for this lineage and DNA (agent_settings), stamped by Sutram: [{level, policy}]
    for level in stamp.get("tighter") or []:
        if isinstance(level, dict):
            _tighten(pol, sources, _clean(level.get("policy")), str(level.get("level") or "lineage"))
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
