"""
Mission budgets, step 1 (shadow). Plan: docs/plans/completed/mission-gates-purpose-and-runtime.md (guardianhub), part 2
step 5.

Every LLM call made inside a mission phase or step is counted per mission (agents/mission_usage.py): its cost (LiteLLM's
x-litellm-response-cost, from the notional per-token prices on each LiteLLM deployment), its tokens and the call. At
checkpoints the workflow compares the count with the mission's budget:

    ok      below 80% of both limits
    warn    80% of either limit or more
    over    100% of either limit or more

Shadow unless the runtime policy enforces it (agents/governance.py: mode "enforce" with budget.on_over "hold"):
then "over" holds the mission for a person (a RUNTIME_BUDGET gate, mission_skeleton._enforce_budget). A band reached for the first time is a timeline card ("would hold" when over),
and the totals at the end are the ledger row lifecycle.usage and the score budget.used on the mission's trace, so the
limits can be set from what missions actually use before a hold is switched on.

Limits: the runtime policy's budget (the gateway profile's runtime_policy, tightened by the DNA), else the legacy
metadata keys budget_usd / budget_tokens, else the agent's MISSION_BUDGET_USD / MISSION_BUDGET_TOKENS (read in the
activity, never in the workflow). A limit of 0 is no limit.
Pure functions: the workflow (mission_skeleton) is deterministic and these are unit-tested.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

# From the OpenClaw turns of 120 aiops missions, 20-22 Dec 2026 (most of a mission's tokens): median 0.5M and $0.035,
# one in ten above 1.0M (the first placeholder), highest 3.4M and $0.24
DEFAULT_BUDGET_USD = 0.25
DEFAULT_BUDGET_TOKENS = 3_000_000
WARN_AT = 0.8
BANDS = ("ok", "warn", "over")
SCORE = "budget.used"


def _num(value: Any, default: Optional[float]) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def limits(metadata: Optional[Dict[str, Any]], default_usd: Any = DEFAULT_BUDGET_USD,
           default_tokens: Any = DEFAULT_BUDGET_TOKENS) -> Dict[str, float]:
    """The mission's limits: metadata budget_usd / budget_tokens, else the given defaults. 0 means no limit."""
    meta = metadata or {}
    usd = _num(meta.get("budget_usd"), None)
    tokens = _num(meta.get("budget_tokens"), None)
    usd = _num(default_usd, DEFAULT_BUDGET_USD) if usd is None else usd
    tokens = _num(default_tokens, DEFAULT_BUDGET_TOKENS) if tokens is None else tokens
    return {"usd": max(usd, 0.0), "tokens": max(tokens, 0.0)}


def band(usage: Optional[Dict[str, Any]], lim: Dict[str, float]) -> Dict[str, Any]:
    """Where the usage stands against the limits: the band and the larger of the two ratios."""
    usage = usage or {}
    cost = _num(usage.get("cost"), 0.0) or 0.0
    tokens = _num(usage.get("tokens"), 0.0) or 0.0
    cost_ratio = cost / lim["usd"] if lim.get("usd") else 0.0
    token_ratio = tokens / lim["tokens"] if lim.get("tokens") else 0.0
    ratio = max(cost_ratio, token_ratio)
    name = "over" if ratio >= 1.0 else ("warn" if ratio >= WARN_AT else "ok")
    return {"band": name, "ratio": round(ratio, 4), "cost_ratio": round(cost_ratio, 4),
            "token_ratio": round(token_ratio, 4)}


def worse(new: Optional[str], old: Optional[str]) -> bool:
    """True when band `new` is past band `old` (a card is posted once per band, not at every checkpoint)."""
    rank = {b: i for i, b in enumerate(BANDS)}
    return rank.get(str(new), 0) > rank.get(str(old), 0)


def summary(check: Dict[str, Any]) -> str:
    """One line: cost, tokens, calls and the budget used. Cost is notional (no deployment is billed)."""
    usage = check.get("usage") or {}
    lim = check.get("limits") or {}
    parts = [f"${_num(usage.get('cost'), 0.0):.4f} (notional)", f"{int(_num(usage.get('tokens'), 0) or 0):,} tokens",
             f"{int(_num(usage.get('calls'), 0) or 0)} LLM call(s)"]
    of = []
    if lim.get("usd"):
        of.append(f"${lim['usd']:g}")
    if lim.get("tokens"):
        of.append(f"{int(lim['tokens']):,} tokens")
    used = f"; {round(100 * (check.get('ratio') or 0))}% of the budget ({' / '.join(of)})" if of else "; no budget"
    return ", ".join(parts) + used + " (shadow: not enforced)"


def timeline_event(check: Dict[str, Any], checkpoint: str) -> Dict[str, Any]:
    """The mission timeline card when a band is reached for the first time."""
    name = check.get("band")
    shadow = check.get("shadow", True)
    title = {"warn": "Budget nearly used",
             "over": "Over budget: would hold (not enforced)" if shadow else "Over budget"}.get(name, "Budget")
    return {
        "kind": "card",
        "status": "info",
        "source": "gate",
        "title": title,
        "detail": f"At {checkpoint}: {summary(check)}",
        "data": {"type": "budget", "band": name, "checkpoint": checkpoint, "shadow": shadow,
                 "profile": check.get("profile"),
                 "ratio": check.get("ratio"), "usage": check.get("usage"), "limits": check.get("limits")},
    }


def budget_score(check: Dict[str, Any]) -> Dict[str, Any]:
    """The share of the budget used as a NUMERIC score on the mission trace, with the band and totals."""
    usage = check.get("usage") or {}
    return {"name": SCORE, "value": float(check.get("ratio") or 0.0), "data_type": "NUMERIC",
            "comment": f"{check.get('band')}: {summary(check)}"[:1000],
            "metadata": {"band": check.get("band"), "cost": usage.get("cost"), "tokens": usage.get("tokens"),
                         "calls": usage.get("calls"), "limits": check.get("limits"), "shadow": True}}
