"""
What a mission was not allowed, kept on the mission itself: one ledger row for each step, lifecycle.policy.<step>.

    {"records": [{where: step | openclaw, tool, decision: refused | would_refuse | not_checked, rule, abilities, level,
                  commands, why, times}]}

`would_refuse`: the rules are only watched, so it ran. Two places write here: the check before a step (abilities.check_step)
and the yantram-tool-policy plugin in OpenClaw. The plugin keeps what it refused in a session until `collect` takes it, when
the session's task has ended: that works for an OpenClaw in the customer's own network too, whose log we cannot read.

Never the tool's input. Nothing here stops a mission: a row that cannot be written is logged, and the log has each
decision anyway.
"""
import asyncio
import json
from typing import Any, Awaitable, Callable, Dict, Iterable, List, Optional

from guardianhub import get_logger

logger = get_logger(__name__)

STEP_PREFIX = "lifecycle.policy."
REPORT = "yantram.policy.report"                # the plugin's gateway method: gives a session's records and forgets them
KEPT = ("refused", "would_refuse", "not_checked")
FIELDS = ("where", "tool", "decision", "rule", "abilities", "level", "commands", "why")
MAX_ROWS = 60
LIMIT_S = 10.0


def _times(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 1


def merged(*lists: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The same decision on the same tool is one record with a count."""
    out: Dict[str, Dict[str, Any]] = {}
    for record in (r for rows in lists for r in rows or [] if isinstance(r, dict)):
        if record.get("decision") not in KEPT:
            continue
        kept = {f: record[f] for f in FIELDS if record.get(f) not in (None, [], "")}
        key = json.dumps(kept, sort_keys=True, default=str)
        out.setdefault(key, {**kept, "times": 0})["times"] += _times(record.get("times"))
    return list(out.values())


async def keep(tenant: str, session: str, step: str, records: Iterable[Dict[str, Any]]) -> None:
    from guardianhub.agents.mission_ledger import MissionLedgerClient

    async def write() -> None:
        ledger, row = MissionLedgerClient(tenant, timeout=5.0), f"{STEP_PREFIX}{step}"[:255]
        before = ((await ledger.find_step(session, row)) or {}).get("data")
        rows = merged(before.get("records") or [] if isinstance(before, dict) else [], new)[:MAX_ROWS]
        refused = sum(r["times"] for r in rows if r["decision"] == "refused")
        watched = sum(r["times"] for r in rows if r["decision"] == "would_refuse")
        await ledger.put_step(session, row, status="COMPLETED", step_name="What the rules refused",
                              summary=f"{refused} refused, {watched} would have been refused", data={"records": rows})
    new = merged(records)
    if not new:
        return
    try:
        await asyncio.wait_for(write(), LIMIT_S)
    except Exception as e:
        logger.warning(f"⚠️ [TOOL_POLICY] {session}: what step {step} was not allowed is not on the mission: "
                       f"{type(e).__name__}: {str(e)[:160]}")


async def collect(call: Callable[..., Awaitable[Dict[str, Any]]], work: Optional[Any], session_key: str) -> None:
    """When a task ended: what the plugin refused in its session, and in the sessions it started, goes on the mission."""
    if work is None:
        return
    try:
        answer = await asyncio.wait_for(call(REPORT, {"sessionKey": session_key}), LIMIT_S) or {}
    except Exception as e:
        answer = {"error": type(e).__name__}
    if not answer.get("ok"):
        logger.warning(f"⚠️ [TOOL_POLICY] {session_key}: OpenClaw did not say what it refused: {str(answer.get('error'))[:160]}")
        return
    records = (answer.get("payload") or {}).get("records") or []
    await keep(work.tenant, work.session, str(work.step), [{**r, "where": "openclaw"} for r in records if isinstance(r, dict)])
