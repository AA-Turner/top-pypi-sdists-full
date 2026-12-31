"""
An agent's settings for a tenant: set once by the tenant's administrator (the base), made stricter by a lineage or a
DNA, never looser. Plan (guardianhub): docs/plans/active/agent-setup-in-one-place-2026-12-26.md. The same for every
agent: no name of an agent appears here.

    found = await settings(SCHEMA, tenant_id, lineage="lin:...", dna="telegram-signal.ram", limits=[("purpose", {...})])
    found["settings"]["intake"]["channels_per_run"]     the values, nested as the schema is
    found["sources"]["intake.channels_per_run"]         default | base | purpose | lineage | dna
    found["ignored"]                                    values that were not stricter, or not valid, and why
    found["read"]                                       now | kept (tenant service away: the last read) | defaults

It needs no mission: a schedule asks before there is one. A run asks once, at its start, and keeps the answer.

SCHEMA is a JSON Schema with defaults. A property is a setting when it says how it can be tightened:

    x-tighten   lower | higher | fewer | more | off | on | pick | fixed
                lower / higher   a number, or an `enum` listed from loosest to strictest (higher)
                fewer / more     remove from the list / add to it
                off / on         a boolean, switched off / on
                pick             one of the `enum`: a choice, not a limit, so the most specific level wins
                fixed            only the base may set it
    x-zero-is-none   lower: 0 means no limit
    x-ceiling        the platform's default is the loosest a tenant may set
    x-who            platform | tenant (default): who may change the base
    x-applies        next_mission (default) | live | restart
    description      a plain sentence; the screen shows it

Where the values are: the tenant's configuration of the agent, which keeps its history. It holds the base, and the
stricter values beside it, in the same words:

    {"intake": {"channels_per_run": 6},
     "tighter": {"lineage": {"<lineage key>": {"cost.usd": 0.15}}, "dna": {"<DNA key>": {"cost.usd": 0.1}}}}
"""
from __future__ import annotations

import copy
import os
import time
from typing import Any, Dict, Iterable, Optional, Tuple

import httpx

from guardianhub import get_logger
from guardianhub.agents.auth import AGENT_KEY_HEADER, agent_api_key, tenant_service_url
from guardianhub.agents.setting_rules import check_base, check_tighter, defaults, resolve  # noqa: F401

logger = get_logger(__name__)

CONFIG_TTL_S = float(os.getenv("AGENT_CONFIG_TTL_S", "60"))
_cache: Dict[str, Any] = {"at": None, "by_tenant": {}, "read": "defaults"}


# ---------------------------------------------------------------- the tenant's configuration

async def _fetch() -> Optional[Dict[str, Dict[str, Any]]]:
    key = agent_api_key()
    if not key:
        return None
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{tenant_service_url()}/v1/agent-auth/tenants", headers={AGENT_KEY_HEADER: key})
    resp.raise_for_status()
    return {str(t.get("tenant_id")): (t.get("config") or {}) for t in resp.json() if isinstance(t, dict)}


async def tenant_config(tenant_id: Optional[str], *, now: Optional[float] = None, fetch=None) -> Dict[str, Any]:
    """The tenant's configuration of the calling agent: the platform's defaults with the tenant's changes, as the tenant
    service merges them; {} when there is none. Kept for AGENT_CONFIG_TTL_S, so a change holds within a minute. While
    the tenant service is away the last one read stays."""
    now = time.monotonic() if now is None else now
    if _cache["at"] is None or now - _cache["at"] >= CONFIG_TTL_S:
        try:
            fresh = await (fetch or _fetch)()
            if fresh is not None:
                _cache.update(by_tenant=fresh, read="now")
            _cache["at"] = now
        except Exception as e:
            _cache["at"] = now - CONFIG_TTL_S + min(10.0, CONFIG_TTL_S)     # again soon, not on every call
            _cache["read"] = "kept" if _cache["by_tenant"] else "defaults"
            logger.warning(f"⚠️ [AGENT_SETTINGS] tenant service unreadable ({type(e).__name__}): "
                           f"{'the last configuration stays' if _cache['by_tenant'] else 'defaults'}")
    found = _cache["by_tenant"].get(str(tenant_id)) if tenant_id else None
    return copy.deepcopy(found) if isinstance(found, dict) else {}


async def settings(schema: Dict[str, Any], tenant_id: Optional[str], *, lineage: Optional[str] = None,
                   dna: Optional[str] = None, limits: Iterable[Tuple[str, Dict[str, Any]]] = (), now: Optional[float] = None,
                   fetch=None) -> Dict[str, Any]:
    """The settings the calling agent works with for this tenant and kind of work."""
    config = await tenant_config(tenant_id, now=now, fetch=fetch)
    found = resolve(schema, config, lineage=lineage, dna=dna, limits=limits)
    for i in found["ignored"]:                  # the setting and why, never the value: it can be a client's word
        logger.warning(f"⚠️ [AGENT_SETTINGS] {tenant_id}: {i['level']} value of {i['setting']} not used: {i['why']}")
    return {**found, "read": _cache["read"]}


async def send_defaults(schema: Dict[str, Any], agent: str, *, put=None) -> str:
    """At startup: offers the defaults, and the schema that describes them, to the tenant service. It takes them when it has
    none or the last change was the agent's own, and keeps an administrator's. Returns its outcome, or skipped / failed.
    Never raises: the agent runs on its defaults either way."""
    body = {"config": defaults(schema), "schema": schema, "note": f"{agent}'s defaults, sent at startup"}
    key = agent_api_key()
    if not key and put is None:
        logger.info(f"🧩 [AGENT_SETTINGS] {agent}: no agent key, defaults not sent")
        return "skipped"
    try:
        if put is not None:
            outcome = await put(body)
        else:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.put(f"{tenant_service_url()}/v1/agent-auth/default-config", json=body,
                                        headers={AGENT_KEY_HEADER: key})
            resp.raise_for_status()
            outcome = resp.json().get("outcome") or "unknown"
    except Exception as e:
        logger.warning(f"⚠️ [AGENT_SETTINGS] {agent}: defaults not sent ({type(e).__name__}); they still hold")
        return "failed"
    logger.info(f"🧩 [AGENT_SETTINGS] {agent}: platform defaults {outcome}")
    return outcome


def _reset() -> None:   # tests
    _cache.update(at=None, by_tenant={}, read="defaults")
