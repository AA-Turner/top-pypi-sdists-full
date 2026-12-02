"""The unattended refresh. Same fetch, one extra question asked first.

A cron tick is the agent acting while nobody is watching, which changes exactly
one thing about a market refresh — and it is the thing worth writing a module
for:

**The contract has to be checked HERE.** Every user-initiated refresh goes
through `ContractMiddleware`, which asks `fetch_market_data` before the route
body ever runs. A cron tick has no middleware in front of it. Without an
explicit check, scheduling would become a way to perform an action the user
never granted — the exact "no alternate endpoints, no routing around the
contract" failure Rule 3 names, arriving through the back door of a timer. So
the handler asks, and when the answer is no it REPORTS that and fetches
nothing. `fetch_market_data` default-denies until adopted, so on most vaults
that refusal is what this does, and saying so plainly is the whole point.

**A scheduled run that quietly does nothing is worse than no schedule.** The
user set it up precisely so they would stop thinking about it, which means the
absence of output is indistinguishable from success. Every terminal state
therefore produces a sentence: refused by contract, nothing connected, nothing
to fetch, or a real count of what landed and what failed.

The refresh itself is unchanged — `MarketDataService.refresh()` is the same
code the button and the tool call, so a scheduled run and a clicked one cannot
report different things (Rule 25 shared path).
"""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)

__all__ = ["CONTRACT_ACTION", "run_scheduled_refresh"]

CONTRACT_ACTION = "fetch_market_data"


def _summarise(leg: dict | None, label: str) -> str:
    """One leg's outcome, with counts that are real (Rule 20)."""
    if not leg:
        return ""
    bits = [f"{label} {leg.get('written', 0)}/{leg.get('requested', 0)}"]
    if leg.get("skipped_present"):
        bits.append(f"{leg['skipped_present']} already held")
    # A ceiling that drops work says so; a truncated run must never read as
    # complete just because nothing errored.
    if leg.get("capped"):
        bits.append(f"{leg.get('capped_out', 0)} NOT reached (capped)")
    if leg.get("failed"):
        bits.append(f"{leg['failed']} failed")
    if leg.get("stale"):
        bits.append(f"{len(leg['stale'])} stale")
    return ", ".join(bits)


async def run_scheduled_refresh(
    market: Any,
    *,
    contract: Any = None,
    activity: Any = None,
) -> str:
    """Run one unattended refresh. Returns the line cron delivers.

    Never raises: a cron handler that throws turns into a stack trace in the
    job history, where the reason is far less legible than a sentence. Failures
    that matter are already inside the report.
    """
    if market is None:
        return "market refresh: the market-data layer is not wired on this server"

    # THE gate. Asked before anything reaches the network, and the refusal is
    # reported rather than logged and swallowed — a schedule that silently does
    # nothing looks identical to one that is working.
    if contract is not None and hasattr(contract, "check"):
        result = contract.check(CONTRACT_ACTION)
        if not result.allowed:
            message = (
                f"market refresh SKIPPED — the contract does not permit "
                f"`{CONTRACT_ACTION}` ({result.reason}). Adopt it at /proposals "
                f"to let scheduled refreshes run. Nothing was fetched."
            )
            log.info(message)
            _record(activity, "investor_market_refresh_blocked", message, "medium")
            return message

    try:
        report = await market.refresh()
    except Exception as exc:  # noqa: BLE001 — reported, never a bare traceback
        log.exception("scheduled market refresh failed")
        message = f"market refresh FAILED: {type(exc).__name__}: {exc}"
        _record(activity, "investor_market_refresh_failed", message, "high")
        return message

    if not report.get("ran"):
        # Distinct from "refreshed nothing": nothing is connected at all.
        message = f"market refresh did not run — {report.get('reason', '')}"
        _record(activity, "investor_market_refresh_idle", message, "low")
        return message

    parts = [
        _summarise(report.get("fx"), "rates"),
        _summarise(report.get("prices"), "prices"),
    ]
    body = "; ".join(p for p in parts if p) or "nothing to fetch"
    written = report.get("written", 0)
    message = f"market refresh: {body}"
    _record(
        activity,
        "investor_market_refreshed",
        message,
        # Worth surfacing when it actually changed the numbers a portfolio is
        # built on; routine when it stored nothing.
        "medium" if written else "low",
    )
    return message


def _record(activity: Any, action: str, summary: str, importance: str) -> None:
    """Emit the Rule-13 event. Observability must never break the operation.

    `ActivityLogger.log` is SYNCHRONOUS and there is no `record`. Writing this
    as `await activity.record(...)` — which is what the name in every other
    subsystem's prose suggests — raises AttributeError straight into the broad
    except below, and the event silently never happens. Caught before shipping
    only because the signature was read rather than assumed.
    """
    if activity is None or not hasattr(activity, "log"):
        return
    try:
        activity.log(
            category="agent",
            action=action,
            summary=summary,
            details={"source": "cron"},
            importance=importance,
        )
    except Exception:  # noqa: BLE001
        log.debug("activity log failed for %s", action, exc_info=True)
