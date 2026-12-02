"""
Placeholder persona and policy prompts for the users a tenant granted to this agent (its self-organization agent).

For every tenant subscribed to this agent (tenant service /v1/agent-auth/tenants) and every active grant
(/v1/agent-auth/tenants/{tenant}/user-grants):

    persona grant          users/<tenant>/<user_id>/PERSONA   placeholder until someone writes the user's taste
    any grant in a tenant  tenants/<tenant>/POLICY            placeholder until the tenant writes its policy

A placeholder is created only when the prompt does not exist at all (checked with a listing, which answers 200, so
no "Prompt not found" lines on langfuse-web); an existing prompt, placeholder or edited, is never touched. The
prompt manager treats placeholder text as empty, so nothing changes in a prompt until a real persona or policy is
written in Langfuse (or proposed by the agent).

Started by SovereignSpecialistBase when PERSONA_SYNC_ENABLED=true (the self-org agent's deployment), every
PERSONA_SYNC_EVERY_MIN (default 15). Needs the agent's key (GH_CREDENTIALS__AGENT_API_KEY); without one it logs once
and does nothing.
"""
import asyncio
import os
from typing import Any, Dict, Iterable, List, Optional, Set

import httpx

from guardianhub import get_logger
from guardianhub.agents.services.prompt_manager import PLACEHOLDER_MARK, persona_prompt_name, tenant_policy_prompt_name

logger = get_logger(__name__)

PERSONA_TEXT = (PLACEHOLDER_MARK + "\n# Personal preferences\nNone set yet. Replace this text (keep it short) with how this "
                "user likes answers: tone, length, format, language, what to focus on. Company policy always "
                "overrides it.\n")
POLICY_TEXT = (PLACEHOLDER_MARK + "\n# Company policy\nNone set yet. Replace this text with the rules every answer for "
               "this tenant must follow; they override any user's personal preferences.\n")


def placeholders_needed(tenant_id: str, grants: Iterable[Dict[str, Any]], existing: Set[str]) -> List[Dict[str, str]]:
    """The prompts to create for one tenant (unit-tested)."""
    active = [g for g in grants if g.get("status", "active") == "active"]
    wanted: List[Dict[str, str]] = []
    if active:
        wanted.append({"name": tenant_policy_prompt_name(tenant_id), "text": POLICY_TEXT, "kind": "policy"})
    for g in active:
        if g.get("persona") and g.get("user_id"):
            wanted.append({"name": persona_prompt_name(tenant_id, g["user_id"]), "text": PERSONA_TEXT, "kind": "persona"})
    seen: Set[str] = set()
    return [w for w in wanted if w["name"] not in existing and not (w["name"] in seen or seen.add(w["name"]))]


def _existing(client: Any, names: List[str]) -> Set[str]:
    found: Set[str] = set()
    for name in names:
        resp = client.api.prompts.list(name=name, limit=1)
        if getattr(resp, "data", None):
            found.add(name)
    return found


async def _get(path: str) -> Optional[Any]:
    from guardianhub.agents.auth import caller_auth_headers, tenant_service_url
    async with httpx.AsyncClient(timeout=10.0) as http:
        resp = await http.get(f"{tenant_service_url()}{path}", headers=caller_auth_headers())
    if resp.status_code != 200:
        raise RuntimeError(f"tenant service {path}: HTTP {resp.status_code}")
    return resp.json()


async def sync_once(client: Any) -> Dict[str, int]:
    tenants = await _get("/v1/agent-auth/tenants")
    created = 0
    for t in tenants or []:
        tid = t.get("tenant_id")
        grants = await _get(f"/v1/agent-auth/tenants/{tid}/user-grants")
        candidates = [w["name"] for w in placeholders_needed(tid, grants, set())]
        existing = await asyncio.to_thread(_existing, client, candidates)
        for w in placeholders_needed(tid, grants, existing):
            await asyncio.to_thread(
                client.create_prompt, name=w["name"], prompt=w["text"], type="text", labels=["production"],
                tags=["placeholder", w["kind"], str(tid)],
                config={"source": "placeholder", "kind": w["kind"], "tenant_id": tid},
                commit_message=f"{w['kind']} placeholder for a granted {'user' if w['kind'] == 'persona' else 'tenant'}")
            created += 1
            logger.info(f"🧩 [PERSONA_SYNC] {tid}: created {w['name']}")
    return {"tenants": len(tenants or []), "created": created}


async def persona_sync_loop(every_min: float) -> None:
    from guardianhub.agents.auth import agent_api_key
    from guardianhub.clients.langfuse.manager import LangfuseManager
    if not agent_api_key():   # needs its own agent identity: the grants listed are the ones made to this agent
        logger.warning("⚠️ [PERSONA_SYNC] no agent key (GH_CREDENTIALS__AGENT_API_KEY): grants cannot be read; "
                       "persona placeholders are not created")
        return
    while True:
        try:
            client = await asyncio.to_thread(LangfuseManager.get_instance)
            if client is not None:
                result = await sync_once(client)
                logger.info(f"🧩 [PERSONA_SYNC] {result['tenants']} tenant(s), {result['created']} placeholder(s) created")
        except Exception as e:
            logger.warning(f"⚠️ [PERSONA_SYNC] {type(e).__name__}: {str(e)[:200]}")
        await asyncio.sleep(max(1.0, every_min) * 60)


def start_persona_sync() -> None:
    if os.getenv("PERSONA_SYNC_ENABLED", "false").strip().lower() not in ("1", "true", "yes"):
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    loop.create_task(persona_sync_loop(float(os.getenv("PERSONA_SYNC_EVERY_MIN", "15"))))
