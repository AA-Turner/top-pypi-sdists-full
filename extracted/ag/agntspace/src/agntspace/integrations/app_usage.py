"""Token use per app, and unused apps (ARMS plan, Phase 6).

An app the agent can reach costs prompt space even when nobody uses it: each
of its tools is described in the prompt. MCP servers' tools are in every
prompt; built-in tools are narrowed to the turn's namespaces, so for those
the total is an upper bound. This module counts, per outside app (the
integrations marked ``external`` and every MCP server):

- its tools and the tokens their descriptions take per prompt,
- the LLM calls in the window those descriptions rode along on,
- the calls the agent actually made to its tools, and when it last did.

Pure counting over the registry, the MCP client, the decision log and the cost
log; thresholds in ``_meta/app-usage/config/usage.yaml``. The route, the CLI
and the unused-app detector all call ``compute_app_usage``.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

log = logging.getLogger(__name__)

SKILL = "app-usage"
CONFIG_FILE = "usage.yaml"
TOOL_ACTIONS = ("tool", "tool_call")  # arch:deterministic — the decision-log action types a tool call is recorded as


def load_config(skill_loader: Any) -> dict[str, Any]:
    if skill_loader is None or not hasattr(skill_loader, "load_skill_config_file"):
        return {}
    try:
        cfg = skill_loader.load_skill_config_file(SKILL, CONFIG_FILE)
    except Exception:
        return {}
    return cfg if isinstance(cfg, dict) else {}


def schema_tokens(definitions: list[dict[str, Any]]) -> int:
    """Prompt tokens the tool descriptions take: their JSON, at characters / 4."""
    total = 0
    for d in definitions:
        body = {"name": d.get("name"), "description": d.get("description"), "input_schema": d.get("input_schema")}
        total += len(json.dumps(body, ensure_ascii=False)) // 4
    return total


def outside_apps(registry: Any, mcp: Any) -> list[dict[str, Any]]:
    """Every outside app with its tool definitions: the ``external``
    integrations and the MCP servers."""
    apps: list[dict[str, Any]] = []
    if registry is not None:
        tools = getattr(registry, "_tools", {}) or {}
        for i in registry.list_integrations():
            if not i.get("external"):
                continue
            defs = [
                {"name": t.name, "description": t.description, "input_schema": t.input_schema}
                for t in tools.values() if t.integration == i.get("name")
            ]
            apps.append({
                "id": f"integration:{i.get('name')}", "label": i.get("display_name") or i.get("name"),
                "kind": "integration", "connected": bool(i.get("connected")), "always_loaded": False,
                "definitions": defs,
            })
    if mcp is not None:
        ext = list(mcp.get_external_tool_definitions()) if hasattr(mcp, "get_external_tool_definitions") else []
        for server in mcp.list_servers() if hasattr(mcp, "list_servers") else []:
            name = server.get("name", "")
            defs = [d for d in ext if d.get("_mcp_server") == name]
            apps.append({
                "id": f"mcp:{name}", "label": name, "kind": "mcp",
                "connected": server.get("status") == "connected" or bool(server.get("connected")),
                "always_loaded": True, "definitions": defs,
            })
    return apps


def summarize(apps: list[dict[str, Any]], calls: list[dict[str, Any]], llm_calls: int) -> list[dict[str, Any]]:
    """Per app: tools, tokens per prompt, prompt tokens over the window (an
    upper bound unless the app's tools are in every prompt), calls made, last call."""
    owner: dict[str, str] = {}
    for app in apps:
        for d in app["definitions"]:
            owner[str(d.get("name"))] = app["id"]
    used: dict[str, int] = {}
    last: dict[str, str] = {}
    for row in calls:
        app_id = owner.get(str(row.get("action_target") or row.get("target") or ""))
        if app_id is None:
            continue
        used[app_id] = used.get(app_id, 0) + 1
        ts = str(row.get("ts") or row.get("timestamp") or "")
        if ts > last.get(app_id, ""):
            last[app_id] = ts
    out = []
    for app in apps:
        per_prompt = schema_tokens(app["definitions"])
        out.append({
            "id": app["id"], "label": app["label"], "kind": app["kind"], "connected": app["connected"],
            "tools": len(app["definitions"]), "tokens_per_prompt": per_prompt,
            "always_loaded": app["always_loaded"],
            "prompt_tokens": per_prompt * llm_calls,
            "calls": used.get(app["id"], 0), "last_call_at": last.get(app["id"], ""),
        })
    out.sort(key=lambda r: (-r["prompt_tokens"], r["label"].lower()))
    return out


async def compute_app_usage(app_state: Any, days: int | None = None) -> dict[str, Any]:
    """The usage table for the last ``days`` (the config's ``window_days`` by default)."""
    cfg = load_config(getattr(app_state, "skills", None))
    window = max(1, int(days or cfg.get("window_days", 30)))
    since = (datetime.now(UTC) - timedelta(days=window)).isoformat()
    apps = outside_apps(getattr(app_state, "registry", None), getattr(app_state, "mcp_client", None))
    calls: list[dict[str, Any]] = []
    decisions = getattr(app_state, "decisions", None)
    scan = int(cfg.get("scan_limit", 50000))
    capped = False
    if decisions is not None:
        for action_type in TOOL_ACTIONS:
            try:
                rows = await decisions.query(action_type=action_type, since=since, limit=scan)
            except Exception:
                log.debug("app usage: decision query failed (%s)", action_type, exc_info=True)
                continue
            capped = capped or len(rows) >= scan  # Rule 20: a full page may hide more
            calls.extend(rows)
    llm_calls = 0
    tracker = getattr(app_state, "cost_tracker", None)
    if tracker is not None:
        try:
            llm_calls = int((await tracker.get_usage_summary(days=window)).get("total_requests") or 0)
        except Exception:
            log.debug("app usage: cost log unreadable", exc_info=True)
    items = summarize(apps, calls, llm_calls)
    return {"window_days": window, "llm_calls": llm_calls, "tool_calls_scanned": len(calls),
            "scan_capped": capped, "items": items, "total": len(items)}
