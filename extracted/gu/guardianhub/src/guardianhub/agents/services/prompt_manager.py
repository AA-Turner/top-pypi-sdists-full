import logging
import os
import re
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import redis.asyncio as redis
from guardianhub.clients.redis_client import SovereignRedisClient


from langfuse import Langfuse

from guardianhub import get_logger
from guardianhub.config.settings import settings
from guardianhub.agents.mission_ledger import memory_op  # memory ops as mission steps

LOGGER = get_logger(__name__)

# Optional prompts (templates/user-<slug>, the .md variant, per-mission overrides) are looked up on every
# mission prompt. A miss is expected, but the Langfuse SDK logs each one at ERROR ("Error while fetching
# prompt ... LangfuseNotFoundError"): ~200 lines an hour from sutram, which the CNN raised as incidents
# against sutram-ai-host and langfuse-web (lin:fam:raised_unexpected, 14 missions, none fixable).
# Misses are now cached (MISSING_TTL_S) and their SDK log line dropped; other Langfuse errors still log.
MISSING_TTL_S = int(os.getenv("PROMPT_MISSING_TTL_S", "3600"))
CONTENT_TTL_S = 3600

# Prompt layers, in merge order; a later layer wins where two conflict:
#   platform DNA -> user persona -> mission task -> tenant policy -> locked dharma enforcement
# The persona and the tenant policy are optional and are read only when the caller's prompt scope says the tenant
# granted them (tenant service: user grants), so a user or tenant without one never costs a Langfuse 404 (each miss
# was a "Prompt not found" line on langfuse-web that Akshi raised as an incident). The old per-email path
# templates/user-<slug> is read only with PROMPT_LEGACY_PERSONA=true, for one release.
LEGACY_PERSONA = os.getenv("PROMPT_LEGACY_PERSONA", "false").strip().lower() in ("1", "true", "yes")
# Placeholders (created for granted users before anyone writes a persona) carry this mark and add nothing
PLACEHOLDER_MARK = "<!-- placeholder -->"
_SAFE = re.compile(r"[^A-Za-z0-9_.-]")


def _current_tenant() -> Optional[str]:
    try:
        from guardianhub.agents.workflows.temporal_interceptors import X_TENANT_ID
        return X_TENANT_ID.get() or None
    except Exception:
        return None


def persona_prompt_name(tenant_id: str, user_id: str) -> str:
    """users/<tenant>/<user id>/PERSONA: the user's own section (the user id, never the email, is in the name)."""
    return f"users/{_SAFE.sub('', str(tenant_id))}/{_SAFE.sub('', str(user_id))}/PERSONA"


def tenant_policy_prompt_name(tenant_id: str) -> str:
    return f"tenants/{_SAFE.sub('', str(tenant_id))}/POLICY"


def prompt_scope(context_vars: Optional[Dict[str, Any]], explicit: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """{tenant_id, user_id, persona: bool, tenant_policy: bool}: what this prompt may include (unit-tested).
    From the explicit argument, else context_vars["prompt_scope"] (Sutram puts the user's grants there)."""
    raw = explicit if isinstance(explicit, dict) else ((context_vars or {}).get("prompt_scope") or {})
    raw = raw if isinstance(raw, dict) else {}
    tenant, user = raw.get("tenant_id"), raw.get("user_id")
    return {"tenant_id": tenant, "user_id": user,
            "persona": bool(raw.get("persona") and tenant and user),
            "tenant_policy": bool(raw.get("tenant_policy") and tenant)}


def layer_text(compiled: Optional[str]) -> str:
    """A layer's text, empty for a missing prompt or an untouched placeholder."""
    text_ = (compiled or "").strip()
    return "" if not text_ or PLACEHOLDER_MARK in text_ else text_


def assemble_prompt(base: str, persona: str, task_key: str, task: str, policy: str, dharma: str,
                    tenant_id: Optional[str] = None) -> str:
    """The merged prompt (unit-tested). The tenant's policy comes after the task and says it overrides the user's
    preferences, so a persona can shape tone and format but never loosen company rules."""
    parts = [base.strip()] if base.strip() else []
    if persona:
        parts.append("# USER PREFERENCES (this user's own taste; the company policy below overrides it where they "
                     f"conflict)\n{persona}")
    parts.append(f"# MISSION TASK: {task_key.upper()}\n{task}")
    if policy:
        parts.append(f"# COMPANY POLICY ({tenant_id or 'tenant'}): binding; it overrides the user preferences above "
                     f"where they conflict\n{policy}")
    parts.append(f"# FINAL DHARMA ENFORCEMENT (LOCKED)\n{dharma}")
    return "\n\n".join(parts) + "\n"
STALE_TTL_S = int(os.getenv("PROMPT_STALE_TTL_S", str(7 * 24 * 3600)))


def _is_not_found(exc: Exception) -> bool:
    return (type(exc).__name__.endswith("NotFoundError") or getattr(exc, "status_code", None) == 404
            or "LangfuseNotFoundError" in str(exc))


class _DropPromptNotFound(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        return not ("Error while fetching prompt" in msg and ("LangfuseNotFoundError" in msg or "404" in msg))


_langfuse_logger = logging.getLogger("langfuse")
if not any(isinstance(f, _DropPromptNotFound) for f in _langfuse_logger.filters):
    _langfuse_logger.addFilter(_DropPromptNotFound())


class SovereignPromptRegistry:
    def __init__(self, langfuse_client: Langfuse):
        self.client = langfuse_client
        # 📡 CONNECT TO PERSISTENT REDIS MESH

        client = SovereignRedisClient()
        self.r = client

        self.locked_regex = r"[A-Z]{5}[0-9]{4}[A-Z]{1}"

    # Inside SovereignPromptRegistry
    def _fetch_template(self, name: str):
        """(prompt, status) for `name`, then `name.md`: status FOUND, MISSING (Langfuse 404 for both) or
        ERROR (anything else: timeouts, 5xx, auth), which is not a miss and must not be cached as one."""
        if self.client is None:
            return None, "ERROR"
        error = None
        for candidate in (name,) if name.endswith(".md") else (name, f"{name}.md"):
            try:
                return self.client.get_prompt(candidate, label="production"), "FOUND"
            except Exception as e:
                if not _is_not_found(e):
                    error = e
        if error is not None:
            LOGGER.warning(f"⚠️ [PROMPT] Langfuse lookup of '{name}' failed (not a miss): "
                           f"{type(error).__name__}: {str(error)[:200]}")
            return None, "ERROR"
        return None, "MISSING"

    def _get_raw_template(self, name: str) -> Optional[Any]:
        """The production prompt `name` (or `name.md`), or None. Kept for callers outside this class."""
        return self._fetch_template(name)[0]

    @memory_op("prompt", "read")
    async def get_mission_prompt(
            self,
            task_key: str,
            user_id: str,
            agent_id: str,
            context_vars: Dict[str, Any],
            mission_template_id: Optional[str] = None,
            scope: Optional[Dict[str, Any]] = None,
    ) -> str:

        global_context = {
            "org_name": "YantramOps [The AI Operating System]",
            "current_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "system_version": "Yantram_OS_v1.5",
            "user_id": user_id
        }
        merged_facts = {**global_context, **context_vars}

        # --- LAYER 1 & 2: Base DNA & Persona (Cached) ---
        base_dna = await self._get_cached_template("templates/yantram-ops-dna-v1")
        base_dna_str = base_dna.compile(**context_vars) if base_dna else ""

        if scope is None and not (context_vars or {}).get("prompt_scope"):
            # No scope from the caller: ask the tenant service what this user was granted (cached, never raises)
            from guardianhub.agents.prompt_scope import resolve_prompt_scope
            scope = await resolve_prompt_scope(context_vars.get("tenant_id") or _current_tenant(), user_id)
        grants = prompt_scope(context_vars, scope)
        user_persona = None
        if grants["persona"]:
            user_persona = await self._get_cached_template(persona_prompt_name(grants["tenant_id"], grants["user_id"]))
        elif LEGACY_PERSONA:
            legacy = "templates/default-user" if not user_id else f"templates/user-{self._sanitize_user_id(user_id)}"
            user_persona = await self._get_cached_template(legacy)
        user_persona_str = layer_text(user_persona.compile(**context_vars) if user_persona else "")
        policy = (await self._get_cached_template(tenant_policy_prompt_name(grants["tenant_id"]))
                  if grants["tenant_policy"] else None)
        tenant_policy_str = layer_text(policy.compile(**context_vars) if policy else "")

        # ==========================================================
        # 🚀 REDIS FAST-PATH: CHECK RESOLVED PATH CACHE
        # ==========================================================
        resolved_path_key = f"yantram:prompt:resolved_path:{task_key}"
        winning_path = await self.r.get(resolved_path_key)

        task_prompt_obj = None

        if winning_path:
            # ⚡ FAST PATH: Skip probing fallback paths entirely
            task_prompt_obj = await self._get_cached_template(winning_path)

        if not task_prompt_obj:
            # 🐢 SLOW PATH: Probe search priority list
            search_paths = []
            if mission_template_id:
                search_paths.append(f"templates/{mission_template_id}/{task_key}")
            search_paths.append(task_key)
            search_paths.extend([f"core/{task_key}", f"pipelines/{task_key}"])

            for path in search_paths:
                task_prompt_obj = await self._get_cached_template(path)
                if task_prompt_obj:
                    # Cache the winning path for 24 hours so future calls hit the fast-path
                    await self.r.setex(resolved_path_key, 86400, path)
                    break

        if not task_prompt_obj:
            # Not in Langfuse: the agent repo's own copy (prompts/missions/<name>.md, synced at startup by prompt_sync)
            from guardianhub.agents.prompt_sync import repo_mission_prompt
            repo_copy = repo_mission_prompt(search_paths)   # the slow path above always ran to get here
            if repo_copy:
                LOGGER.warning(f"📄 [PROMPT] '{repo_copy['name']}' is not in Langfuse yet; using the repo file "
                               f"{repo_copy['path']} (prompt sync creates it at the next startup)")
                task_prompt_obj = CachedTemplateWrapper(repo_copy["content"])

        if not task_prompt_obj:
            LOGGER.error(f"🚨 [PROMPT] Exhausted search for '{task_key}': not in Langfuse and no "
                         f"prompts/missions/{task_key}.md in this agent's repo (add the file; prompt sync uploads it)")
            return f"Error: No template found for {task_key}"

        # Compile and assemble final prompt
        compiled_task_str = task_prompt_obj.compile(**merged_facts)
        domain_enforcement = self._resolve_dharma_enforcement(agent_id)

        return assemble_prompt(base_dna_str, user_persona_str, task_key, compiled_task_str, tenant_policy_str,
                               domain_enforcement, grants["tenant_id"])

    async def _get_cached_template(self, path: str):
        """Prompt `path` from the Redis content cache, else Langfuse (cached 1 h). A Langfuse 404 is cached as
        missing for MISSING_TTL_S so optional prompts are not fetched on every call. When Langfuse fails for any
        other reason, the last good copy (kept STALE_TTL_S) is used instead of reporting the prompt as missing."""
        cache_key = f"yantram:prompt:content:{path}"
        missing_key = f"yantram:prompt:missing:{path}"
        stale_key = f"yantram:prompt:stale:{path}"

        cached_text = await self.r.get(cache_key)
        if cached_text:
            return CachedTemplateWrapper(cached_text)
        if await self.r.get(missing_key):
            return None

        template_obj, status = self._fetch_template(path)
        if status == "FOUND":
            if template_obj is not None and hasattr(template_obj, "prompt") and isinstance(template_obj.prompt, str):
                await self.r.setex(cache_key, CONTENT_TTL_S, template_obj.prompt)
                await self.r.setex(stale_key, STALE_TTL_S, template_obj.prompt)
            return template_obj
        if status == "MISSING":
            await self.r.setex(missing_key, MISSING_TTL_S, "1")
            LOGGER.debug(f"[PROMPT] '{path}' is not in Langfuse; not looked up again for {MISSING_TTL_S}s")
            return None
        stale_text = await self.r.get(stale_key)
        if stale_text:
            LOGGER.warning(f"♻️ [PROMPT] Using the last good copy of '{path}' (Langfuse unavailable)")
            return CachedTemplateWrapper(stale_text)
        return None

    def _sanitize_user_id(self, user_id: str) -> str:
        """Convert email to slug-safe format."""
        sanitized = user_id.lower()
        sanitized = re.sub(r'[@.]', '-', sanitized)
        return re.sub(r'[^a-z0-9-_]', '', sanitized)

    def _resolve_dharma_enforcement(self, agent_id: str) -> str:
        return f"- PII MASKING: All PAN numbers matching {self.locked_regex} MUST be masked."

import re

import re

class CachedTemplateWrapper:
    def __init__(self, prompt_text: str):
        self.prompt_text = prompt_text

    def compile(self, **kwargs) -> str:
        compiled_text = self.prompt_text
        for key, value in kwargs.items():
            if value is not None:
                # {{key}} (Langfuse's syntax, so the same text compiles alike from the cache) or {key}
                k = re.escape(key)
                pattern = re.compile(r"\{\{\s*" + k + r"\s*\}\}|\{\s*" + k + r"\s*\}")
                # 🎯 Pass a lambda function so re.sub treats the replacement as a literal string
                compiled_text = pattern.sub(lambda match: str(value), compiled_text)
        return compiled_text