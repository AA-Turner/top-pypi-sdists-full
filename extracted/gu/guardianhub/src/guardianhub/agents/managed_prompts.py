"""
Langfuse-managed system prompts for the model calls specialists make themselves (tactical audit, planner fallback,
debrief, keyword extraction, and agents' own analysis prompts), wrapped in the tenant's prompt layers.

    text = await system_prompt("specialist/tactical-risk", TACTICAL_RISK_PROMPT)

  1. The text: the production version of `name` in Langfuse, else `default` (the code's text). Defaults registered
     with register_default() are synced to Langfuse at startup by guardianhub.agents.prompt_sync (create if missing;
     a version edited in Langfuse wins and is never overwritten), so a prompt can be tuned there without a redeploy.
  2. The layers (guardianhub.agents.lessons-style grants, prompt_manager names): the user's persona, then the
     company policy, which overrides it. Scope comes from the tenant service (prompt_scope) for the mission's tenant
     (X_TENANT_ID) and user (X_USER_ID, set by the mission workflow and carried to activities in a header).

Never raises and never blocks a call: Langfuse or the tenant service being down means the code's text, no layers.
Existence is checked with a listing (HTTP 200), so a missing prompt never puts a 404 in langfuse-web's log.
"""
import asyncio
import os
import time
from typing import Any, Dict, Optional, Tuple

from guardianhub import get_logger

logger = get_logger(__name__)

TTL_S = int(os.getenv("MANAGED_PROMPT_TTL_S", "300"))
DEFAULTS: Dict[str, str] = {}
_cache: Dict[str, Tuple[float, Optional[str]]] = {}


def register_default(name: str, text: str) -> str:
    """Declare a managed prompt and its code default (synced to Langfuse on startup). Returns `text`."""
    DEFAULTS.setdefault(name, text)
    return text


def _fetch(client: Any, name: str) -> Optional[str]:
    listed = client.api.prompts.list(name=name, limit=1)
    if not getattr(listed, "data", None):
        return None
    try:
        p = client.get_prompt(name, label="production", cache_ttl_seconds=0, max_retries=0)
    except Exception:
        return None
    text = getattr(p, "prompt", None)
    return text if isinstance(text, str) and text.strip() else None


async def production_text(name: str) -> Optional[str]:
    """Production text of a Langfuse prompt (cached TTL_S, misses too), or None."""
    hit = _cache.get(name)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    text = None
    try:
        from guardianhub.clients.langfuse.manager import LangfuseManager
        client = await asyncio.to_thread(LangfuseManager.get_instance)
        if client is not None:
            text = await asyncio.to_thread(_fetch, client, name)
    except Exception as e:
        logger.debug(f"[MANAGED_PROMPT] {name}: Langfuse unavailable ({type(e).__name__}); code default used")
    _cache[name] = (time.monotonic() + TTL_S, text)
    return text


def _escape(text: str) -> str:
    return text.replace("{", "{{").replace("}", "}}")


def compose(base: str, persona: str, policy: str, tenant_id: Optional[str], formatted: bool) -> str:
    """The system prompt with its layers (unit-tested). `formatted`: the caller will .format() it, so layer text
    is brace-escaped."""
    esc = _escape if formatted else (lambda t: t)
    parts = [base.rstrip()]
    if persona:
        parts.append("# USER PREFERENCES (this user's own taste; the company policy below overrides it where they "
                     f"conflict)\n{esc(persona)}")
    if policy:
        parts.append(f"# COMPANY POLICY ({tenant_id or 'tenant'}): binding; it overrides the user preferences above "
                     f"where they conflict\n{esc(policy)}")
    return "\n\n".join(parts)


def current_identity() -> Tuple[Optional[str], Optional[str]]:
    try:
        from guardianhub.agents.workflows.temporal_interceptors import X_TENANT_ID, X_USER_ID
        return (X_TENANT_ID.get() or None), (X_USER_ID.get() or None)
    except Exception:
        return None, None


async def system_prompt(name: Optional[str], default: str, *, layers: bool = True, formatted: bool = False,
                        tenant_id: Optional[str] = None, user: Optional[str] = None) -> str:
    """The managed text of `name` (or `default`), with the mission user's persona and the tenant's policy."""
    try:
        base = (await production_text(name) if name else None) or default
        if not layers:
            return base
        ctx_tenant, ctx_user = current_identity()
        tenant_id, user = tenant_id or ctx_tenant, user or ctx_user
        if not tenant_id:
            return base
        from guardianhub.agents.prompt_scope import resolve_prompt_scope
        from guardianhub.agents.services.prompt_manager import (layer_text, persona_prompt_name, prompt_scope,
                                                                tenant_policy_prompt_name)
        # no user: "-" still answers whether the tenant has a policy (no persona for nobody)
        scope = prompt_scope(None, await resolve_prompt_scope(tenant_id, user or "-"))
        persona = policy = ""
        if scope["persona"]:
            persona = layer_text(await production_text(persona_prompt_name(scope["tenant_id"], scope["user_id"])))
        if scope["tenant_policy"]:
            policy = layer_text(await production_text(tenant_policy_prompt_name(scope["tenant_id"])))
        return compose(base, persona, policy, scope["tenant_id"], formatted)
    except Exception as e:
        logger.debug(f"[MANAGED_PROMPT] {name}: {type(e).__name__}: {e}; code default used")
        return default
