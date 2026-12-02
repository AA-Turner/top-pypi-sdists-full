"""Connector discovery (ARMS plan, Phase 6).

For an app the user names, the lightest ways the agent can reach it, in order:
built in (an AgntSpace integration, or a browser-catalog site the agent can be
signed in to), then a CLI, an API and an MCP server from web search. Each
option carries its weight: the extra prompt tokens it costs per turn once
connected, an estimate from the skill config.

Only links the search returned are offered (Rule 16); a link on the app's own
domain is marked official. Proposing files an ``integration-gap`` proposal
that lists the options; approving it acknowledges, and connecting stays the
user's (Rule 7).

Tiers, queries, weights and wording: ``_meta/connector-discovery/config/discovery.yaml``.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

log = logging.getLogger(__name__)

SKILL = "connector-discovery"
CONFIG_FILE = "discovery.yaml"
KIND = "integration-gap"

Search = Callable[[str, int], Awaitable[list[dict[str, Any]]]]


def load_config(skill_loader: Any) -> dict[str, Any]:
    if skill_loader is None or not hasattr(skill_loader, "load_skill_config_file"):
        return {}
    try:
        cfg = skill_loader.load_skill_config_file(SKILL, CONFIG_FILE)
    except Exception:
        return {}
    return cfg if isinstance(cfg, dict) else {}


def normalize(name: str) -> str:
    """Letters and digits only, lower-case: how an app name is compared."""
    return re.sub(r"[\W_]+", "", (name or "").lower(), flags=re.UNICODE)


def host_of(url: str) -> str:
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""
    return host[4:] if host.startswith("www.") else host


def is_official(url: str, app: str) -> bool:
    """A link on the app's own domain: the app's name is a label of the host."""
    key = normalize(app)
    if not key:
        return False
    labels = [normalize(label) for label in host_of(url).split(".")]
    return key in labels


def builtin_options(app: str, cfg: dict[str, Any], integrations: list[dict[str, Any]],
                    sites: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """AgntSpace integrations and catalog sites whose name is the app's."""
    key = normalize(app)
    b = cfg.get("builtin") or {}
    out: list[dict[str, Any]] = []
    for i in integrations:
        names = {normalize(i.get("name", "")), normalize(i.get("display_name", ""))}
        names |= {normalize(w) for w in re.findall(r"\w+", str(i.get("display_name", "")), flags=re.UNICODE)}
        if key and key in names:
            out.append({
                "tier": "builtin", "label": str(b.get("label") or ""), "title": i.get("display_name") or i.get("name"),
                "url": "", "official": True, "connected": bool(i.get("connected")),
                "weight_tokens": int(b.get("weight_tokens", 0)), "weight_note": str(b.get("integration_note") or ""),
                "settings_anchor": f"settings-{i.get('name', '')}", "integration": i.get("name", ""),
            })
    for s in sites:
        if key and key in {normalize(s.get("key", "")), normalize(s.get("name", ""))}:
            out.append({
                "tier": "builtin", "label": str(b.get("label") or ""), "title": s.get("name") or s.get("key"),
                "url": s.get("login_url") or "", "official": True, "connected": False,
                "weight_tokens": int(b.get("weight_tokens", 0)), "weight_note": str(b.get("site_note") or ""),
                "settings_anchor": str(b.get("site_anchor") or ""), "site": s.get("key", ""),
            })
    return out


async def discover(
    app: str,
    cfg: dict[str, Any],
    *,
    integrations: list[dict[str, Any]],
    sites: list[dict[str, Any]],
    search: Search | None,
) -> dict[str, Any]:
    """The options for ``app``, lightest first. ``searched`` says whether web
    search ran; ``search_error`` says why a tier came back empty when it failed."""
    app = " ".join((app or "").split())
    if not app:
        raise ValueError("name the app")
    options = builtin_options(app, cfg, integrations, sites)
    per_tier = int(cfg.get("results_per_tier", 2))
    excluded = {str(h).lower() for h in cfg.get("exclude_hosts") or []}
    errors: list[str] = []
    seen: set[str] = set()
    for tier in cfg.get("tiers") or []:
        if search is None:
            break
        query = str(tier.get("query") or "").replace("{app}", app)
        try:
            results = await search(query, per_tier * 3)
        except Exception as exc:  # the search is best effort; the reason is reported
            errors.append(f"{tier.get('id')}: {type(exc).__name__}")
            continue
        kept = 0
        for r in results or []:
            url = str(r.get("url") or "")
            host = host_of(url)
            if not url or not host or url in seen:
                continue
            if any(host == h or host.endswith("." + h) for h in excluded):
                continue
            seen.add(url)
            options.append({
                "tier": str(tier.get("id") or ""), "label": str(tier.get("label") or ""),
                "title": str(r.get("title") or host), "url": url, "snippet": str(r.get("snippet") or ""),
                "official": is_official(url, app), "connected": False,
                "weight_tokens": int(tier.get("weight_tokens", 0)), "weight_note": str(tier.get("weight_note") or ""),
                "how": str(tier.get("how") or ""), "settings_anchor": str(tier.get("settings_anchor") or ""),
            })
            kept += 1
            if kept >= per_tier:
                break
    order = {"builtin": 0, **{str(t.get("id")): i + 1 for i, t in enumerate(cfg.get("tiers") or [])}}
    # Lightest tier first; inside a tier, the app's own site first.
    options.sort(key=lambda o: (order.get(o["tier"], 99), not o["official"]))
    return {"app": app, "options": options, "total": len(options), "searched": search is not None,
            "search_error": "; ".join(errors)}


def propose(vault_dir: Path, result: dict[str, Any], cfg: dict[str, Any]) -> tuple[str, str]:
    """File the options as an ``integration-gap`` proposal. ``(proposal_id, error)``."""
    from agntspace.automation.capability_proposals import write_proposal

    app = result["app"]
    if not result.get("options"):
        return "", "there are no options to propose"
    p = cfg.get("proposal") or {}
    first = result["options"][0]
    lines = [
        f"- {o['label']}: {o['title']}" + (f" ({o['url']})" if o.get("url") else "")
        + f", about {o['weight_tokens']:,} tokens per turn"
        for o in result["options"]
    ]
    proposal, error = write_proposal(
        vault_dir, KIND,
        target=f"discover-{normalize(app) or 'app'}",
        title=str(p.get("title") or "").replace("{app}", app) or app,
        description="\n".join(lines),
        rationale=str(p.get("description") or "").replace("{app}", app),
        proposed_by="connector-discovery",
        payload={
            "integration": normalize(app), "label": app, "source": "connector-discovery",
            "settings_anchor": first.get("settings_anchor") or "",
            "options": result["options"],
        },
    )
    return (proposal.proposal_id if proposal else ""), error


async def run_discovery(app_state: Any, app: str, *, propose_it: bool = False) -> dict[str, Any]:
    """Discovery as the route, the agent tool and the CLI run it: the
    registry's integrations, the browser site catalog, and the agent's own web
    search (SearXNG when configured, else DuckDuckGo). With ``propose_it`` the
    options are filed as a proposal and its id is in the result."""
    import asyncio

    cfg = load_config(getattr(app_state, "skills", None))
    registry = getattr(app_state, "registry", None)
    integrations = registry.list_integrations() if registry is not None else []
    catalog = getattr(app_state, "browser_site_catalog", None)
    sites = catalog.to_dict().get("sites", []) if catalog is not None else []
    executor = getattr(getattr(app_state, "agent", None), "_tool_executor", None)
    search: Search | None = None
    if executor is not None and hasattr(executor, "_exec_web_search"):
        async def search(query: str, n: int) -> list[dict[str, Any]]:
            out = await asyncio.to_thread(executor._exec_web_search, {"query": query, "max_results": n})
            if isinstance(out, dict) and out.get("error"):
                raise RuntimeError(str(out["error"])[:120])
            return list((out or {}).get("results") or [])

    result = await discover(app, cfg, integrations=integrations, sites=sites, search=search)
    if propose_it:
        vault = getattr(app_state, "settings", None)
        root = getattr(vault, "root_dir", None)
        if root is None:
            result["proposal_error"] = "no vault is configured"
        else:
            pid, error = propose(Path(root), result, cfg)
            result["proposal_id"], result["proposal_error"] = pid, error
    return result
