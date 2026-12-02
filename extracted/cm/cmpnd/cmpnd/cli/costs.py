"""Text for a run's derived cost, as the run page shows it.

Serve answers a run's cost as `derived_total_cost`: an exact decimal `amount`, or
null when an unpriced call or a member trace with no LM call withholds it. A
withheld amount comes with `resolved_amount`, the sum of the run's priced calls,
and `coverage`, which counts what is missing. `cost_attribution` groups the cost
by role, binding and model. These helpers render both the way serve's pages do.
"""

from __future__ import annotations

import decimal
from typing import Any

_NOT_PRICED = "Not priced"


def usd(value: Any) -> str | None:
    """An exact decimal string as dollars, with serve's rounding: four places under a
    dollar, two above, and "<$0.0001" for a positive cost below that."""
    if not isinstance(value, str):
        return None
    try:
        cost = decimal.Decimal(value)
    except decimal.InvalidOperation:
        return None
    if not cost.is_finite() or cost < 0:
        return None
    if cost == 0:
        return "$0.0000"
    if cost < decimal.Decimal("0.0001"):
        return "<$0.0001"
    places = decimal.Decimal("0.0001") if cost < 1 else decimal.Decimal("0.01")
    return "$" + str(cost.quantize(places, rounding=decimal.ROUND_HALF_UP))


def _count(n: int, one: str, many: str) -> str:
    return f"{n:,} {one if n == 1 else many}"


def missing(cost: dict[str, Any]) -> str:
    """What keeps a withheld cost from being the total, such as "12 calls unpriced"."""
    coverage = cost.get("coverage")
    if not isinstance(coverage, dict):
        return ""
    parts = []
    unpriced = coverage.get("unpriced_calls")
    if isinstance(unpriced, int) and unpriced > 0:
        parts.append(_count(unpriced, "call unpriced", "calls unpriced"))
    empty = coverage.get("traces_without_calls")
    if isinstance(empty, int) and empty > 0:
        parts.append(_count(empty, "trace made no model call", "traces made no model call"))
    return ", ".join(parts)


def describe(cost: Any) -> str:
    """A run's cost: "$8.95", "at least $289.74 (12 calls unpriced)" or "Not priced"."""
    if not isinstance(cost, dict):
        return _NOT_PRICED
    amount = usd(cost.get("amount"))
    if amount is not None and cost.get("availability") in (None, "", "available"):
        return amount
    floor = usd(cost.get("resolved_amount"))
    if floor is None or cost.get("availability") == "pending":
        return _NOT_PRICED
    detail = missing(cost)
    return f"at least {floor} ({detail})" if detail else f"at least {floor}"


def _role(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        return "Unattributed"
    role = value.strip().lower()
    if role in ("student", "rollout"):
        return "Rollout"
    if role == "reflection":
        return "Reflection"
    return value


def breakdown(groups: Any) -> list[tuple[str, str, str]]:
    """Each cost group as (name, calls, cost), where the name joins its role, binding
    and model, such as "Rollout · judge · typesafe/jev-latest"."""
    rows = []
    for group in groups if isinstance(groups, list) else []:
        if not isinstance(group, dict):
            continue
        names = [_role(group.get("execution_role"))]
        names += [str(group[key]) for key in ("binding", "model") if group.get(key)]
        raw_cost = group.get("cost")
        cost: dict[str, Any] = raw_cost if isinstance(raw_cost, dict) else {}
        raw_coverage = cost.get("coverage")
        coverage: dict[str, Any] = raw_coverage if isinstance(raw_coverage, dict) else {}
        calls = ""
        canonical = coverage.get("canonical_calls")
        if isinstance(canonical, int):
            calls = _count(canonical, "call", "calls")
            unpriced = coverage.get("unpriced_calls")
            if isinstance(unpriced, int) and unpriced > 0:
                calls += f", {unpriced:,} unpriced"
        shown = describe(cost)
        if shown.startswith("at least ") and " (" in shown:
            shown = shown.split(" (", 1)[0]
        rows.append((" · ".join(names), calls, shown))
    return rows
