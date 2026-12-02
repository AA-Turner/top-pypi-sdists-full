"""
Which optional prompt layers a user's prompts may include, from the tenant service's user grants:

    GET {tenant}/v1/agent-auth/tenants/{tenant_id}/prompt-scope?user=<id or email>
        (X-Agent-Key for agents; X-Service-Key for platform services such as Sutram)
    -> {tenant_id, user_id, persona, tenant_policy, agents}

Used by the prompt manager when its caller passes no scope. Cached per (tenant, user) for PROMPT_SCOPE_TTL_S
(default 300). Any failure (no agent key yet, tenant service down, user unknown) means "no optional layers",
cached for a minute, so a prompt is never blocked and Langfuse is never asked for a layer nobody granted.
"""
import os
import time
from typing import Any, Dict, Optional, Tuple
from urllib.parse import quote

import httpx

from guardianhub import get_logger

logger = get_logger(__name__)

TTL_S = int(os.getenv("PROMPT_SCOPE_TTL_S", "300"))
FAIL_TTL_S = 60
NONE: Dict[str, Any] = {"tenant_id": None, "user_id": None, "persona": False, "tenant_policy": False, "agents": []}
_cache: Dict[Tuple[str, str], Tuple[float, Dict[str, Any]]] = {}
_warned = set()


async def resolve_prompt_scope(tenant_id: Optional[str], user: Optional[str]) -> Dict[str, Any]:
    if not tenant_id or not user:
        return dict(NONE)
    key = (str(tenant_id), str(user).lower())
    hit = _cache.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    from guardianhub.agents.auth import caller_auth_headers, tenant_service_url
    url = (f"{tenant_service_url()}/v1/agent-auth/tenants/{quote(str(tenant_id), safe='')}/prompt-scope"
           f"?user={quote(str(user), safe='')}")
    scope, ttl = dict(NONE), FAIL_TTL_S
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url, headers=caller_auth_headers())
        if resp.status_code == 200:
            scope, ttl = {**NONE, **resp.json()}, TTL_S
        elif resp.status_code not in _warned:
            _warned.add(resp.status_code)
            logger.warning(f"⚠️ [PROMPT_SCOPE] tenant service answered {resp.status_code} for prompt-scope "
                           f"(no agent or platform service key?); prompts get no persona or tenant policy until it answers 200")
    except Exception as e:
        if "error" not in _warned:
            _warned.add("error")
            logger.warning(f"⚠️ [PROMPT_SCOPE] tenant service unreachable ({type(e).__name__}); no optional layers")
    _cache[key] = (time.monotonic() + ttl, scope)
    return scope
