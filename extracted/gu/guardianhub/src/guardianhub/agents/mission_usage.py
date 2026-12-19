"""
What each mission's LLM calls used: cost, tokens and calls, per mission, model group and agent.

LLMService.chat_completion counts every call made inside a mission phase or step (obs.MISSION, set by ledger_phase and
ledger_activity) into a Redis hash:

    mission_usage:<tenant>:<session>    cost, tokens_in, tokens_out, calls,
                                        model:<group>:cost|tokens|calls, agent:<agent>:cost|calls   (30 days)

Cost is LiteLLM's x-litellm-response-cost: the notional per-token prices on the LiteLLM deployments (nothing is billed).
Calls outside a mission context are not counted here: Sutram's own graph calls, OpenClaw runs (OpenClaw calls LiteLLM
itself) and mission chat (metered by Sutram per tenant and user).

Counting is best effort: it never fails a call and gives up after COUNT_TIMEOUT_S. MISSION_USAGE=off turns it off.
The budget check (workflows/budget_gate.py) reads the hash through the check_mission_budget activity.
"""
from __future__ import annotations

import asyncio
import os
from typing import Any, Dict, Optional

from guardianhub import get_logger

logger = get_logger(__name__)

TTL_S = 30 * 24 * 3600
COUNT_TIMEOUT_S = 1.0
_client = None


def enabled() -> bool:
    return os.getenv("MISSION_USAGE", "on").strip().lower() not in ("off", "false", "0")


def usage_key(tenant_id: str, session_id: str) -> str:
    return f"mission_usage:{tenant_id}:{session_id}"


def _field(name: Any) -> str:
    return str(name or "unknown").replace(":", "_")[:80]


def tokens_of(response: Any) -> Dict[str, int]:
    """prompt / completion tokens from an OpenAI-style response (0 when it has no usage)."""
    usage = (response or {}).get("usage") if isinstance(response, dict) else None
    usage = usage if isinstance(usage, dict) else {}

    def n(key):
        try:
            return max(int(usage.get(key) or 0), 0)
        except (TypeError, ValueError):
            return 0
    return {"in": n("prompt_tokens"), "out": n("completion_tokens")}


async def _redis():
    global _client
    if _client is None:
        from guardianhub.clients.redis_client import SovereignRedisClient
        _client = SovereignRedisClient()
    await _client.connect()
    return _client.r


async def _count(key: str, model_group: str, agent: str, tokens: Dict[str, int], cost: float) -> None:
    r = await _redis()
    total = tokens["in"] + tokens["out"]
    pipe = r.pipeline(transaction=False)
    pipe.hincrbyfloat(key, "cost", cost)
    pipe.hincrby(key, "tokens_in", tokens["in"])
    pipe.hincrby(key, "tokens_out", tokens["out"])
    pipe.hincrby(key, "calls", 1)
    pipe.hincrbyfloat(key, f"model:{model_group}:cost", cost)
    pipe.hincrby(key, f"model:{model_group}:tokens", total)
    pipe.hincrby(key, f"model:{model_group}:calls", 1)
    pipe.hincrbyfloat(key, f"agent:{agent}:cost", cost)
    pipe.hincrby(key, f"agent:{agent}:calls", 1)
    pipe.expire(key, TTL_S)
    await pipe.execute()


async def count_call(mission: Optional[Dict[str, Any]], model_group: Any, response: Any,
                     cost: Optional[float]) -> bool:
    """Add one LLM call to its mission's usage. False when it was not counted (no mission, off, Redis down)."""
    if not enabled() or not isinstance(mission, dict):
        return False
    session_id, tenant_id = mission.get("session_id"), mission.get("tenant_id")
    if not session_id or not tenant_id:
        return False
    try:
        value = float(cost or 0.0)
    except (TypeError, ValueError):
        value = 0.0
    try:
        await asyncio.wait_for(_count(usage_key(tenant_id, session_id), _field(model_group),
                                      _field(mission.get("agent")), tokens_of(response), max(value, 0.0)),
                               COUNT_TIMEOUT_S)
        return True
    except Exception as e:  # never fail or slow the call
        logger.debug(f"[MISSION_USAGE] {session_id}: not counted ({type(e).__name__}: {e})")
        return False


def parse(raw: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The Redis hash as totals plus per-model and per-agent breakdowns."""
    raw = raw or {}

    def num(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return 0.0
    out: Dict[str, Any] = {"cost": round(num(raw.get("cost")), 6), "tokens_in": int(num(raw.get("tokens_in"))),
                           "tokens_out": int(num(raw.get("tokens_out"))), "calls": int(num(raw.get("calls"))),
                           "by_model": {}, "by_agent": {}}
    out["tokens"] = out["tokens_in"] + out["tokens_out"]
    for k, v in raw.items():
        parts = str(k).split(":")
        if len(parts) != 3 or parts[0] not in ("model", "agent"):
            continue
        group = out["by_model" if parts[0] == "model" else "by_agent"].setdefault(parts[1], {})
        group[parts[2]] = round(num(v), 6) if parts[2] == "cost" else int(num(v))
    return out


async def read_usage(tenant_id: str, session_id: str) -> Dict[str, Any]:
    """The mission's usage so far (zeros when nothing was counted). Raises when Redis cannot be read."""
    r = await _redis()
    return parse(await r.hgetall(usage_key(tenant_id, session_id)))
