"""
Agent prompts: each agent repo owns its prompts, Langfuse decides which version is live, OpenClaw copies production.

    <agent repo>/prompts/agents/<agent-id>/IDENTITY.md | SOUL.md | HEARTBEAT.md | AGENTS.md | TOOLS.md | USER.md
        -> Langfuse  workspace/agents/<agent-id>/<ASPECT>          (text prompt, label `production`)

<agent-id> is the folder name, the name the agent has in Langfuse and OpenClaw (aiops-service, research-service);
it is not settings.specialist.agent_name, which differs for some agents.

On startup (SovereignSpecialistBase starts it; PROMPT_SYNC_ENABLED=false turns it off) every file is compared with
Langfuse and `decide()` picks one action:

    unchanged   production already has this content, and says it came from the repo
    adopt       production has this content but no provenance (made by hand): one identical version with provenance
                takes `production`, so later repo edits can go live on their own
    create      no production version yet, or production came from the repo and the file changed: a new version
                takes `production`
    propose     production was set by hand to other content (an operator's choice in the Langfuse UI): the repo's
                version is uploaded without `production` (it is `latest`), and stays waiting until someone promotes
                it or production goes back to a repo version
    waiting     that proposal is already the latest version: nothing to upload

Provenance is the version's config: {"source": "repo", "agent", "aspect", "content_hash"} and a commit message.

Mission prompts (SovereignPromptRegistry.get_mission_prompt(task_key), e.g. Dhruv's dna-architect) live in the same
folder as plain files, named by the Langfuse name the registry searches for:

    <agent repo>/prompts/missions/<name>.md        -> Langfuse  <name>        (e.g. missions/dna-architect.md)
    <agent repo>/prompts/missions/core/<name>.md   -> Langfuse  core/<name>

so a missing mission prompt is fixed by adding its file to the agent that asks for it, never by pointing the code at
another prompt. Until the file reaches Langfuse (the next restart), get_mission_prompt uses the file itself.

The same applies to managed system prompts (guardianhub.agents.managed_prompts.register_default): the SDK's
specialist/* prompts and an agent's own agents/<agent-id>/* prompts, whose defaults live in code.
Never raises and never blocks startup: Langfuse errors are logged and the next start tries again.
"""
import asyncio
import hashlib
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from guardianhub import get_logger

logger = get_logger(__name__)

ASPECTS = ("IDENTITY", "SOUL", "HEARTBEAT", "AGENTS", "TOOLS", "USER")
SOURCE = "repo"
PROD = "production"


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def prompt_name(agent_id: str, aspect: str) -> str:
    return f"workspace/agents/{agent_id}/{aspect}"


def _view(p: Any) -> Optional[Dict[str, Any]]:
    """A Langfuse prompt client as {version, content, config}, or None."""
    if p is None:
        return None
    return {"version": getattr(p, "version", None), "content": getattr(p, "prompt", None),
            "config": getattr(p, "config", None) or {}}


def decide(content: str, production: Optional[Dict[str, Any]], latest: Optional[Dict[str, Any]]) -> str:
    """One of unchanged | adopt | create | propose | waiting (unit-tested)."""
    if production is None:
        return "create"
    from_repo = (production.get("config") or {}).get("source") == SOURCE
    if production.get("content") == content:
        return "unchanged" if from_repo else "adopt"
    if from_repo:
        return "create"
    if latest and latest.get("content") == content and (latest.get("config") or {}).get("source") == SOURCE:
        return "waiting"
    return "propose"


def local_prompts(root: Optional[str] = None) -> List[Dict[str, str]]:
    """Every prompt file under <root>/agents/<agent-id>/ (root: AGENT_PROMPTS_DIR, else ./prompts)."""
    base = Path(root or os.getenv("AGENT_PROMPTS_DIR") or Path.cwd() / "prompts") / "agents"
    found: List[Dict[str, str]] = []
    if not base.is_dir():
        return found
    for agent_dir in sorted(p for p in base.iterdir() if p.is_dir()):
        for aspect in ASPECTS:
            f = agent_dir / f"{aspect}.md"
            if f.is_file():
                found.append({"agent": agent_dir.name, "aspect": aspect, "path": str(f),
                              "content": f.read_text(encoding="utf-8")})
    return found


def _prompts_root(root: Optional[str] = None) -> Path:
    return Path(root or os.getenv("AGENT_PROMPTS_DIR") or Path.cwd() / "prompts")


def local_mission_prompts(root: Optional[str] = None) -> List[Dict[str, str]]:
    """Every <root>/missions/**/<name>.md, synced as Langfuse prompt <name> (its path under missions/, no .md)."""
    base = _prompts_root(root) / "missions"
    if not base.is_dir():
        return []
    owner = os.getenv("GH_SERVICE__NAME") or "mission"
    return [{"name": f.relative_to(base).with_suffix("").as_posix(), "agent": owner, "aspect": "mission",
             "path": str(f), "content": f.read_text(encoding="utf-8")}
            for f in sorted(base.rglob("*.md")) if f.is_file()]


def repo_mission_prompt(names: List[str], root: Optional[str] = None) -> Optional[Dict[str, str]]:
    """The first of `names` (Langfuse prompt names, in search order) that has a file under <root>/missions/:
    {name, path, content}, or None."""
    base = _prompts_root(root) / "missions"
    for name in names:
        clean = str(name or "").strip().strip("/")
        if not clean or ".." in clean.split("/"):
            continue
        f = base / f"{clean[:-3] if clean.endswith('.md') else clean}.md"
        if f.is_file():
            return {"name": clean, "path": str(f), "content": f.read_text(encoding="utf-8")}
    return None


def _is_not_found(e: Exception) -> bool:
    return (type(e).__name__.endswith("NotFoundError") or getattr(e, "status_code", None) == 404
            or "not found" in str(e).lower())


def _exists(client: Any, name: str) -> bool:
    """A listing (HTTP 200) instead of a get that 404s: each 404 is a 'Prompt not found' line on langfuse-web."""
    try:
        return bool(getattr(client.api.prompts.list(name=name, limit=1), "data", None))
    except Exception:
        return True   # cannot tell: let the get decide


def _get(client: Any, name: str, label: str) -> Optional[Dict[str, Any]]:
    if not _exists(client, name):
        return None
    try:
        return _view(client.get_prompt(name, label=label, cache_ttl_seconds=0, max_retries=0))
    except Exception as e:
        if _is_not_found(e):
            return None
        raise


def labeled_prompt(client: Any, name: str, label: str = PROD) -> Optional[Dict[str, Any]]:
    """{version, content, config} of the version of `name` carrying `label`, None if there is none (others raise).
    Used by Akshi's OpenClaw sync, which copies production into the agents' OpenClaw workspaces."""
    return _get(client, name, label)


def sync_prompts(client: Any, prompts: List[Dict[str, str]], dry_run: bool = False) -> Dict[str, List[str]]:
    """Apply decide() to each prompt; returns {action: [names]}. Blocking (Langfuse SDK): run in a thread."""
    result: Dict[str, List[str]] = {}
    for p in prompts:
        name = p.get("name") or prompt_name(p["agent"], p["aspect"])
        try:
            production = _get(client, name, PROD)
            latest = _get(client, name, "latest") if production else None
            action = decide(p["content"], production, latest)
            h = content_hash(p["content"])
            if action in ("adopt", "create", "propose") and not dry_run:
                client.create_prompt(
                    name=name, prompt=p["content"], type="text",
                    labels=[PROD] if action != "propose" else [],
                    tags=["mission-prompt" if p.get("aspect") == "mission" else "agent-prompt", p["agent"]],
                    config={"source": SOURCE, "agent": p["agent"], "aspect": p["aspect"], "content_hash": h},
                    commit_message=f"{p['agent']} {p['aspect']} from the agent repo ({h})"
                                   + (" - adopted, same content" if action == "adopt" else ""))
            if action == "propose":
                logger.warning(f"⚠️ [PROMPT_SYNC] {name}: production was set by hand to other content; the repo's "
                               f"version ({h}) is uploaded as latest and waits to be promoted")
        except Exception as e:
            action = "failed"
            logger.warning(f"⚠️ [PROMPT_SYNC] {name}: {type(e).__name__}: {e}")
        result.setdefault(action, []).append(name)
    return result


def managed_defaults() -> List[Dict[str, str]]:
    """Registered managed prompts as sync entries: specialist/<key> -> agent 'specialist', agents/<id>/<key> -> <id>."""
    from guardianhub.agents.managed_prompts import DEFAULTS
    out = []
    for name, text in sorted(DEFAULTS.items()):
        parts = name.split("/")
        agent = parts[1] if parts[0] == "agents" and len(parts) > 2 else parts[0]
        out.append({"name": name, "agent": agent, "aspect": parts[-1], "path": "code", "content": text})
    return out


async def run_prompt_sync(root: Optional[str] = None, attempts: int = 10, wait_s: float = 30.0) -> Optional[Dict]:
    """
    Startup task: wait for Langfuse credentials (they arrive with the tenant container's Vault hydration, after the
    specialist is built), then sync once. Gives up quietly after `attempts`.
    """
    prompts = (await asyncio.to_thread(local_prompts, root) + await asyncio.to_thread(local_mission_prompts, root)
               + managed_defaults())
    if not prompts:
        logger.info("🧬 [PROMPT_SYNC] no prompts/agents/<agent-id>/ or prompts/missions/ folder and no managed "
                    "prompts; nothing to sync")
        return None
    from guardianhub.clients.langfuse.manager import LangfuseManager
    for _ in range(max(1, attempts)):
        client = await asyncio.to_thread(LangfuseManager.get_instance)
        if client is not None:
            result = await asyncio.to_thread(sync_prompts, client, prompts)
            logger.info("🧬 [PROMPT_SYNC] " + " | ".join(f"{k}: {len(v)}" for k, v in sorted(result.items())))
            return result
        await asyncio.sleep(wait_s)
    logger.warning(f"⚠️ [PROMPT_SYNC] no Langfuse credentials after {attempts} tries; prompts not synced")
    return None


def start_prompt_sync() -> None:
    """Schedule run_prompt_sync on the running loop (agents build their specialist inside the app lifespan)."""
    if os.getenv("PROMPT_SYNC_ENABLED", "true").strip().lower() in ("0", "false", "no", "off"):
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    task = loop.create_task(run_prompt_sync())
    task.add_done_callback(lambda t: t.cancelled() or t.exception() and logger.warning(
        f"⚠️ [PROMPT_SYNC] stopped: {t.exception()}"))
