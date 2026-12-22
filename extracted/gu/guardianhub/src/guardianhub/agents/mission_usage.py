"""
What each mission's LLM calls used: cost, tokens and calls, per mission, model group and agent.

LLMService.chat_completion counts every call made inside a mission phase or step (obs.MISSION, set by ledger_phase and
ledger_activity) into a Redis hash:

    mission_usage:<tenant>:<session>    cost, tokens_in, tokens_out, calls,
                                        model:<group>:cost|tokens|calls, agent:<agent>:cost|calls   (30 days)

Cost is LiteLLM's x-litellm-response-cost: the notional per-token prices on the LiteLLM deployments (nothing is billed).
Two kinds of call are counted on their own path:
    OpenClaw    calls LiteLLM itself. Its turns, with their tokens, are in the session messages the SDK polls:
                count_agent_turns adds them, priced from LiteLLM's own price list (prices).
    Sutram      runs its graph outside a phase or step: it names the mission with counting_for(...). After its last
                call it brings the row lifecycle.usage up to date (refresh_row); the agent wrote it before that.
Not counted: mission chat (metered by Sutram per tenant and user) and the Langfuse evaluators.

Counting is best effort: it never fails a call and gives up after COUNT_TIMEOUT_S. MISSION_USAGE=off turns it off.
The budget check (workflows/budget_gate.py) reads the hash through the check_mission_budget activity.
"""
from __future__ import annotations

import asyncio
import contextvars
import os
import time
from contextlib import contextmanager
from typing import Any, Dict, List, Optional

from guardianhub import get_logger

logger = get_logger(__name__)

TTL_S = 30 * 24 * 3600
COUNT_TIMEOUT_S = 1.0
PRICES_TTL_S = 3600.0
PRICES_RETRY_S = 300.0       # after a failed read
_client = None
_prices: Dict[str, Any] = {"at": None, "ttl": 0.0, "by_group": {}}

# The mission whose calls this code makes, where obs.MISSION is not set (it would also move the calls' traces)
COUNT_FOR: contextvars.ContextVar = contextvars.ContextVar("guardianhub_count_for", default=None)


@contextmanager
def counting_for(session_id: Optional[str], tenant_id: Optional[str], agent: str):
    """Count the LLM calls made inside the block for this mission. Does nothing without a session and tenant."""
    token = COUNT_FOR.set({"session_id": session_id, "tenant_id": tenant_id, "agent": agent}
                          if session_id and tenant_id else None)
    try:
        yield
    finally:
        COUNT_FOR.reset(token)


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


async def _count(key: str, model_group: str, agent: str, tokens: Dict[str, int], cost: float, calls: int = 1) -> None:
    r = await _redis()
    total = tokens["in"] + tokens["out"]
    pipe = r.pipeline(transaction=False)
    pipe.hincrbyfloat(key, "cost", cost)
    pipe.hincrby(key, "tokens_in", tokens["in"])
    pipe.hincrby(key, "tokens_out", tokens["out"])
    pipe.hincrby(key, "calls", calls)
    pipe.hincrbyfloat(key, f"model:{model_group}:cost", cost)
    pipe.hincrby(key, f"model:{model_group}:tokens", total)
    pipe.hincrby(key, f"model:{model_group}:calls", calls)
    pipe.hincrbyfloat(key, f"agent:{agent}:cost", cost)
    pipe.hincrby(key, f"agent:{agent}:calls", calls)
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


async def prices() -> Dict[str, Dict[str, float]]:
    """{model group: {"in", "out"}} USD per token from LiteLLM's /model_group/info; kept for an hour. {} when unread."""
    now = time.monotonic()
    if _prices["at"] is not None and now - _prices["at"] < _prices["ttl"]:
        return _prices["by_group"]
    try:
        import httpx
        from guardianhub.config.settings import settings
        key = settings.credentials.get("LITELLM_MASTER_KEY")
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{str(settings.endpoints.get('LLM_URL')).rstrip('/')}/model_group/info",
                                    headers={"Authorization": f"Bearer {key}"} if key else {})
        resp.raise_for_status()
        by_group = {g["model_group"]: {"in": float(g.get("input_cost_per_token") or 0.0),
                                       "out": float(g.get("output_cost_per_token") or 0.0)}
                    for g in resp.json().get("data") or [] if g.get("model_group")}
        _prices.update(at=now, ttl=PRICES_TTL_S, by_group=by_group)
    except Exception as e:      # keep the last known prices
        logger.warning(f"⚠️ [MISSION_USAGE] LiteLLM prices not read ({type(e).__name__}); agent turns are counted "
                       f"{'at the last known prices' if _prices['by_group'] else 'without a cost'}")
        _prices.update(at=now, ttl=PRICES_RETRY_S)
    return _prices["by_group"]


def turns_of(messages: Optional[List[Any]]) -> Dict[str, Dict[str, int]]:
    """{model group: {"calls", "in", "out"}} of an OpenClaw session's messages: each assistant row with token usage is
    one model call. Rows OpenClaw writes itself (notices, delivery copies) carry no usage."""
    def n(usage, key):
        try:
            return max(int(usage.get(key) or 0), 0)
        except (TypeError, ValueError):
            return 0
    out: Dict[str, Dict[str, int]] = {}
    for m in messages or []:
        usage = m.get("usage") if isinstance(m, dict) and m.get("role") == "assistant" else None
        if not isinstance(usage, dict) or m.get("provider") == "openclaw":
            continue
        tokens_in = n(usage, "input") + n(usage, "cacheRead") + n(usage, "cacheWrite")
        tokens_out = n(usage, "output")
        if not tokens_in and not tokens_out:
            continue
        t = out.setdefault(str(m.get("model") or "unknown").split("/")[-1], {"calls": 0, "in": 0, "out": 0})
        t["calls"] += 1
        t["in"] += tokens_in
        t["out"] += tokens_out
    return out


async def count_agent_turns(mission: Optional[Dict[str, Any]], messages: Optional[List[Any]]) -> int:
    """Add an OpenClaw agent's new model turns to the mission's usage; the calls counted. Never raises."""
    if not enabled() or not isinstance(mission, dict) or not mission.get("session_id") or not mission.get("tenant_id"):
        return 0
    counted = 0
    try:
        turns = turns_of(messages)
        price = await prices() if turns else {}
        for group, t in turns.items():
            p = price.get(group) or {}
            cost = t["in"] * p.get("in", 0.0) + t["out"] * p.get("out", 0.0)
            await asyncio.wait_for(
                _count(usage_key(mission["tenant_id"], mission["session_id"]), _field(group),
                       _field(f"{mission.get('agent') or 'agent'} (OpenClaw)"), t, cost, calls=t["calls"]),
                COUNT_TIMEOUT_S)
            counted += t["calls"]
    except Exception as e:
        logger.debug(f"[MISSION_USAGE] {mission.get('session_id')}: agent turns not counted ({type(e).__name__}: {e})")
    return counted


async def refresh_row(tenant_id: Optional[str], session_id: Optional[str]) -> bool:
    """
    Bring the ledger row lifecycle.usage up to the calls counted since the agent wrote it, against the same limits.
    False when there is no row yet or nothing was added. Never raises; it decides nothing (the holds are the workflow's).
    """
    if not enabled() or not tenant_id or not session_id:
        return False
    try:
        from guardianhub.agents.mission_ledger import MissionLedgerClient
        from guardianhub.agents.workflows import budget_gate
        ledger = MissionLedgerClient(tenant_id)
        try:
            check = await ledger.get_step_data(session_id, "lifecycle.usage")
        except Exception:       # no row: the agent has not written it (it then counts these calls itself)
            return False
        usage = await asyncio.wait_for(read_usage(tenant_id, session_id), COUNT_TIMEOUT_S)
        if not isinstance(check, dict) or usage["calls"] <= int((check.get("usage") or {}).get("calls") or 0):
            return False
        check = {**check, "usage": usage, **budget_gate.band(usage, check.get("limits") or {})}
        # Only the fields that change: the row keeps the agent's names
        await ledger.put_step(session_id, "lifecycle.usage", status="COMPLETED", attained=check["band"] != "over",
                              summary=budget_gate.summary(check)[:500], data=check)
        return True
    except Exception as e:
        logger.warning(f"⚠️ [MISSION_USAGE] {session_id}: lifecycle.usage not refreshed ({type(e).__name__}: {e})")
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
