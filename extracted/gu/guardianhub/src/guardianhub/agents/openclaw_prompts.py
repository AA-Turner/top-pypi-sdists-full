"""
An agent's prompts in a tenant's own OpenClaw: the version that is live in the tenant's Langfuse project.

Akshi writes them into the shared OpenClaw (sync_openclaw_prompts). She works for the tenants that subscribe to her, and a
tenant's own OpenClaw may be one we do not run, so there the agent brings its own, before its first task and then at most
every CHECK_S:

    1. the `production` version in the tenant's Langfuse project      workspace/agents/<agent-id>/<ASPECT>
    2. Langfuse has none: the file this agent was built with          prompts/agents/<agent-id>/<ASPECT>.md

While Langfuse does not answer, a file that is there stays, and only a missing one is filled from 2. An agent never starts
without prompts it should have: then the task is held (PromptsNotSet). An older version that cannot be replaced is reported
and used.
"""
import asyncio
import time
from typing import Any, Awaitable, Callable, Dict, Optional, Tuple

from guardianhub import get_logger
from guardianhub.agents import prompt_sync

logger = get_logger(__name__)

ASPECTS = ("IDENTITY", "SOUL", "AGENTS", "TOOLS", "USER")       # the files OpenClaw takes (HEARTBEAT is not one)
CHECK_S = 600.0
_checked: Dict[Tuple[str, str, str], float] = {}


class PromptsNotSet(RuntimeError):
    """The agent would have worked without its prompts."""


def forget() -> None:
    _checked.clear()


def _live(tenant: str, agent_id: str) -> Tuple[Dict[str, str], bool]:
    """(aspect -> text, did Langfuse answer). Blocking: run in a thread."""
    from guardianhub.clients.langfuse.manager import LangfuseManager
    # for_tenant answers with another project when this tenant's was never loaded: its prompts are not this tenant's
    client = LangfuseManager.for_tenant(tenant) if tenant in LangfuseManager._tenant_keys else None
    if client is None:
        return {}, False
    found = {}
    for aspect in ASPECTS:
        prompt = prompt_sync.labeled_prompt(client, prompt_sync.prompt_name(agent_id, aspect))
        if prompt and isinstance(prompt.get("content"), str):
            found[aspect] = prompt["content"]
    return found, True


async def ensure(call: Callable[..., Awaitable[Dict[str, Any]]], gateway: Any, agent_id: str) -> None:
    """Bring `agent_id`'s files in the tenant's own OpenClaw up to date. Nothing to do on the shared one."""
    tenant: Optional[str] = getattr(gateway, "tenant", None)
    if not tenant:
        return
    key, now = (tenant, gateway.http_url, agent_id), time.monotonic()
    if key in _checked and now - _checked[key] < CHECK_S:
        return
    try:
        live, answered = await asyncio.to_thread(_live, tenant, agent_id)
    except Exception as e:
        live, answered = {}, False
        logger.warning(f"⚠️ [OPENCLAW_PROMPTS] {tenant}/{agent_id}: Langfuse did not answer ({type(e).__name__})")
    ours = {p["aspect"]: p["content"] for p in await asyncio.to_thread(prompt_sync.local_prompts) if p["agent"] == agent_id}
    written, problems, without = [], [], []
    for aspect in ASPECTS:
        text = live.get(aspect, ours.get(aspect))
        if text is None:
            continue
        name = f"{aspect}.md"
        got = await call("agents.files.get", {"agentId": agent_id, "name": name}) or {}
        if "unsupported file" in str(got.get("error")):
            continue
        file = (got.get("payload") or {}).get("file") or {}
        there = bool(got.get("ok")) and bool(file) and not file.get("missing")
        if there and (file.get("content") == text or not answered):
            continue
        params = {"agentId": agent_id, "name": name, "content": text}
        if there and file.get("hash"):
            params["expectedHash"] = file["hash"]           # somebody else's edit in between is not overwritten unseen
        put = (await call("agents.files.set", params) or {}) if got.get("ok") else got
        if put.get("ok"):
            written.append(name)
            continue
        problems.append(f"{name}: {str(put.get('error') or 'no answer')[:120]}")
        if not there:
            without.append(name)
    if without:
        raise PromptsNotSet(f"{agent_id} has no {', '.join(without)} in the OpenClaw of tenant '{tenant}' "
                            f"({'; '.join(problems)})")
    if problems:
        logger.warning(f"⚠️ [OPENCLAW_PROMPTS] {tenant}/{agent_id}: an older version stays: {'; '.join(problems)}")
    elif answered:
        _checked[key] = now
    if written:
        source = "from Langfuse, or the agent's own copy where it has none" if answered else "the agent's own copy"
        logger.info(f"🧬 [OPENCLAW_PROMPTS] {tenant}/{agent_id}: {', '.join(written)} set ({source})")
