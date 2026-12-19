"""
DNAs an agent declares for missions that no sentinel spec starts (a client's request in Studio, a chat): the same
`dna` block as a sentinel spec's (guardianhub.sentinels.dna), one per file, in the agent's repo:

    <agent repo>/specs/dna/<key>.json      (folder: AGENT_DNA_DIR, else ./specs/dna)

    {"key": "client-tax-work", "title": "...", "mission_category": "...", "brief_summary": "...",
     "success_criteria": [...],                       # how its missions are judged (guardianhub.agents.success_criteria)
     "metadata": {"purpose": "CA_INCOME_TAX_FILING"}}  # the purpose its missions serve: required here

On startup (SovereignSpecialistBase starts it; DNA_SYNC_ENABLED=false turns it off) the agent sends them to
tool-registry (PUT /dna/declared), which keeps them with the agent's registration. Sutram's preflight asks
tool-registry for the declared DNA of a mission's purpose (GET /dna/declared) before drafting one. One path for every
agent: nothing in Sutram knows which agent declared what.

Never raises and never blocks startup: errors are logged and the next start tries again.
"""
import asyncio
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

from guardianhub import get_logger
from guardianhub.sentinels.dna import validate_dna

logger = get_logger(__name__)


def validate_declared(block: Any, where: str = "dna") -> List[str]:
    """Problems with one declared DNA ([] when fine): a valid dna block that names its purpose."""
    errors = validate_dna(block, where)
    meta = block.get("metadata") if isinstance(block, dict) and isinstance(block.get("metadata"), dict) else {}
    if not isinstance(meta.get("purpose"), str) or not meta["purpose"].strip():
        errors.append(f"{where}.metadata.purpose must name the purpose its missions serve")
    return errors


def dna_dir(root: Optional[str] = None) -> Path:
    return Path(root or os.getenv("AGENT_DNA_DIR") or Path.cwd() / "specs" / "dna")


def load(root: Optional[str] = None) -> Tuple[List[Dict[str, Any]], List[str]]:
    """(declared DNAs, problems) from the folder. A file with problems is left out; two files with one key too."""
    dnas: List[Dict[str, Any]] = []
    problems: List[str] = []
    folder = dna_dir(root)
    if not folder.is_dir():
        return dnas, problems
    keys = set()
    for path in sorted(folder.glob("*.json")):
        try:
            block = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            problems.append(f"{path.name}: not readable JSON ({e})")
            continue
        errors = validate_declared(block, path.name)
        if not errors and block["key"] in keys:
            errors = [f"{path.name}: key {block['key']} is declared twice"]
        if errors:
            problems += errors
            continue
        keys.add(block["key"])
        dnas.append(block)
    return dnas, problems


def for_purpose(entries: List[Dict[str, Any]], purpose_code: Optional[str]) -> List[Dict[str, Any]]:
    """The declared DNAs ({agent, dna}) for a purpose, case ignored."""
    want = str(purpose_code or "").strip().upper()
    return [e for e in entries or [] if want and
            str(((e.get("dna") or {}).get("metadata") or {}).get("purpose") or "").strip().upper() == want]


async def register(agent: str, dnas: List[Dict[str, Any]], tenant_id: str, *,
                   tool_registry_url: Optional[str] = None, client: Optional[httpx.AsyncClient] = None) -> bool:
    """PUT the agent's declared DNAs to tool-registry (it replaces what the agent declared before). tenant_id only
    authenticates the call (any tenant subscribed to the agent): the declaration belongs to the agent."""
    from guardianhub.agents.result_views import _headers, _registry_url
    own = client is None
    client = client or httpx.AsyncClient(timeout=15.0)
    try:
        r = await client.put(f"{_registry_url(tool_registry_url)}/dna/declared", headers=_headers(tenant_id),
                             json={"agent": agent, "dnas": dnas})
        if r.status_code != 200:
            logger.warning(f"⚠️ [DNA_SYNC] {agent}: tool-registry answered {r.status_code}: {r.text[:200]}")
            return False
        logger.info(f"🧬 [DNA_SYNC] {agent}: declared {', '.join(d['key'] for d in dnas) or 'none'}")
        return True
    except Exception as e:
        logger.warning(f"⚠️ [DNA_SYNC] {agent}: not registered ({type(e).__name__}: {e})")
        return False
    finally:
        if own:
            await client.aclose()


async def run_dna_sync(root: Optional[str] = None, attempts: int = 10, wait_s: float = 30.0) -> Optional[bool]:
    """Startup task: load specs/dna, then register them, retrying while tool-registry or the tenant list is not up."""
    if not dna_dir(root).is_dir():
        return None
    dnas, problems = await asyncio.to_thread(load, root)
    for p in problems:
        logger.error(f"❌ [DNA_SYNC] {p}")
    from guardianhub.agents.auth import get_subscribed_tenants
    from guardianhub.config.settings import settings
    agent = settings.specialist.agent_name
    for _ in range(max(1, attempts)):
        tenants = await get_subscribed_tenants()
        if tenants and await register(agent, dnas, tenants[0]):
            return True
        await asyncio.sleep(wait_s)
    logger.warning(f"⚠️ [DNA_SYNC] {agent}: declared DNAs not registered after {attempts} tries")
    return False


def start_dna_sync() -> None:
    """Schedule run_dna_sync on the running loop (agents build their specialist inside the app lifespan)."""
    if os.getenv("DNA_SYNC_ENABLED", "true").strip().lower() in ("0", "false", "no", "off"):
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    task = loop.create_task(run_dna_sync())
    task.add_done_callback(lambda t: t.cancelled() or t.exception() and logger.warning(
        f"⚠️ [DNA_SYNC] stopped: {t.exception()}"))
