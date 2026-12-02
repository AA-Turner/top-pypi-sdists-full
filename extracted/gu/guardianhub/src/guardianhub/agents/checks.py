"""
Step checks: a condition a program can evaluate, declared next to the tool that must meet it.

    from guardianhub.agents.checks import step_check
    from guardianhub.mcp.annotations import READ_ONLY

    @temporal_activity.defn(name="research")
    @ledger_activity                      # outermost: stores the checked report, returns a reference
    @step_check([{"path": "data.sources", "op": "min_len", "value": 1},
                 {"path": "data.error", "op": "absent"}], tier=READ_ONLY)
    async def research(self, payload): ...

Order matters: @step_check sits *inside* @ledger_activity so it sees the real data (the ledger
swaps data for a small reference on the way out) and the ledger records the RED verdict.

The decorator evaluates the rules against the step report the activity returns
({attained, data, step_id}) and adds:
    verdict   GREEN | RED | UNCHECKED
    check     {"failed": [{rule, reason, evidence}], "rules": n}
    tier      the tool's governance tier (blast radius), for the workflow's retry lanes
A RED verdict also sets attained = False. Evaluation is pure code: no eval(), no model, no I/O,
so the same rules give the same verdict in an activity, over MCP and in a test.

Ops: exists, absent, non_empty, min_len, eq, in, gt, gte, lt, lte, matches, fields_filled.
`path` is dotted from the report root (data.rows, data.sources.0.url); list indexes are allowed.
"""
import functools
import json
import re
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple

GREEN, RED, UNCHECKED = "GREEN", "RED", "UNCHECKED"

READ_ONLY = "RULE_GOVERNED_PRIMITIVE"
AUTONOMOUS = "AUTONOMOUS_INFRASTRUCTURE_NODE"
HUMAN_GATED = "GOVERNED_HUMAN_APPROVAL"

_MISSING = object()
_OPS = {"exists", "absent", "non_empty", "min_len", "eq", "in", "gt", "gte", "lt", "lte", "matches", "fields_filled"}


def _resolve(obj: Any, path: str) -> Any:
    current = obj
    for part in str(path).split("."):
        if isinstance(current, dict):
            current = current.get(part, _MISSING) if part in current else _MISSING
        elif isinstance(current, (list, tuple)) and part.lstrip("-").isdigit():
            idx = int(part)
            current = current[idx] if -len(current) <= idx < len(current) else _MISSING
        elif hasattr(current, part) and not isinstance(current, (str, bytes)):
            current = getattr(current, part)
        else:
            current = _MISSING
        if current is _MISSING:
            return _MISSING
    return current


def _evidence(value: Any, limit: int = 200) -> str:
    if value is _MISSING:
        return "<missing>"
    try:
        text = json.dumps(value, default=str)
    except (TypeError, ValueError):
        text = repr(value)
    return text if len(text) <= limit else text[:limit] + "..."


def _number(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def evaluate_rule(report: Any, rule: Dict[str, Any]) -> Tuple[bool, str]:
    """(passed, reason) for one rule. Unknown ops fail loudly instead of passing silently."""
    path, op, expected = rule.get("path", ""), rule.get("op", ""), rule.get("value")
    if op not in _OPS:
        return False, f"unknown op '{op}'"
    value = _resolve(report, path)
    present = value is not _MISSING and value is not None
    if op == "exists":
        return present, f"{path} is missing"
    if op == "absent":
        return not present, f"{path} is present"
    if op == "non_empty":
        return present and value not in ("", [], {}, ()), f"{path} is empty"
    if op == "min_len":
        ok = present and hasattr(value, "__len__") and len(value) >= int(expected)
        return ok, f"{path}: length below {expected}"
    if op == "eq":
        return present and value == expected, f"{path} != {expected!r}"
    if op == "in":
        return present and value in (expected or []), f"{path} not in {expected!r}"
    if op in ("gt", "gte", "lt", "lte"):
        left, right = _number(value) if present else None, _number(expected)
        if left is None or right is None:
            return False, f"{path} is not a number"
        ok = {"gt": left > right, "gte": left >= right, "lt": left < right, "lte": left <= right}[op]
        return ok, f"{path}: not {op} {expected}"
    if op == "matches":
        return (present and isinstance(value, str) and re.search(str(expected), value) is not None,
                f"{path} does not match /{expected}/")
    if op == "fields_filled":
        if not (present and isinstance(value, dict)):
            return False, f"{path} is not an object"
        empty = [k for k in (expected or []) if value.get(k) in (None, "", [], {})]
        return not empty, f"{path}: empty fields {empty}"
    return False, f"unhandled op '{op}'"


def evaluate_check(report: Any, rules: Optional[List[Dict[str, Any]]]) -> Dict[str, Any]:
    """{"verdict", "failed", "rules"} for a report against a rule list (UNCHECKED when no rules)."""
    if not rules:
        return {"verdict": UNCHECKED, "failed": [], "rules": 0}
    failed = []
    for rule in rules:
        ok, reason = evaluate_rule(report, rule)
        if not ok:
            failed.append({"rule": rule, "reason": reason, "evidence": _evidence(_resolve(report, rule.get("path", "")))})
    return {"verdict": RED if failed else GREEN, "failed": failed, "rules": len(rules)}


def validate_rules(rules: List[Dict[str, Any]]) -> None:
    """Fail at import time, not mid-mission, on a malformed rule."""
    for rule in rules or []:
        if not isinstance(rule, dict) or not rule.get("path") or rule.get("op") not in _OPS:
            raise ValueError(f"invalid step check rule: {rule!r} (ops: {sorted(_OPS)})")
        if rule["op"] in ("min_len", "eq", "in", "gt", "gte", "lt", "lte", "matches", "fields_filled") and "value" not in rule:
            raise ValueError(f"step check rule needs a value: {rule!r}")


def apply_check(report: Any, rules: Optional[List[Dict[str, Any]]], tier: Optional[str] = None) -> Any:
    """Annotate a step report dict with verdict / check / tier (non-dict reports pass through)."""
    if not isinstance(report, dict):
        return report
    result = evaluate_check(report, rules)
    annotated = {**report, "verdict": result["verdict"],
                 "check": {"failed": result["failed"], "rules": result["rules"]}}
    if tier:
        annotated["tier"] = tier
    if result["verdict"] == RED:
        annotated["attained"] = False
    return annotated


def step_check(rules: Optional[List[Dict[str, Any]]] = None, tier: Optional[str] = None):
    """Decorate an activity that returns a step report; see the module docstring."""
    rules = list(rules or [])
    validate_rules(rules)

    def decorator(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            return apply_check(await fn(*args, **kwargs), rules, tier)

        wrapper._step_check = {"rules": rules, "tier": tier}  # published by the annotated-tools registry
        return wrapper

    return decorator
