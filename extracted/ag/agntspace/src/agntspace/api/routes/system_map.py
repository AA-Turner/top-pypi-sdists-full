"""System map — one read over the rings of the agent system.

The /graph "System map" tab draws the agent system as rings around its
identity core: Skills, Routines, Memory, Apps. This route gathers the server
half in ONE call so the picture and ``agntspace system-map`` read the same
numbers (Rule 20 / Rule 25 shared path). The Apps ring is the UI's own nav
list, so the UI assembles it; the server supplies which agents serve each
module (``agents[].modules``), which is what links an app to the rest.

Every block is read independently. A block that could not be read carries
``available: false`` and an ``error`` instead of zeros, because a zero would
claim the vault has nothing there.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Query, Request

log = logging.getLogger(__name__)

router = APIRouter(prefix="/system-map", tags=["system-map"])

_CLS_LAYERS = ("hippocampal", "neocortical", "counterfactual")  # arch:deterministic — the three Phase-6 system layers every triple lives in; structural enum, not strategy


def _iso(value: Any) -> str | None:
    """Epoch seconds or an ISO string → ISO-8601 UTC, ``None`` when absent."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(float(value), tz=UTC).isoformat()
    return str(value)


def _unavailable(error: Exception | str) -> dict:
    return {"available": False, "error": str(error), "items": [], "total": 0}


def _core_block(reader: Any) -> dict:
    """What the agent reads before every turn: the six identity files the
    reader hot-watches, and MEMORY.md, the assembled map of what it remembers."""
    from agntspace.vault.reader import _IDENTITY_FILES as identity_files

    if reader is None:
        return _unavailable("vault reader not initialized")
    paths = [(name, f"system/identity/{name}") for name in identity_files]
    paths.append(("MEMORY.md", "memory/MEMORY.md"))
    items = []
    for name, path in paths:
        mtime = reader.file_mtime(path)
        items.append({"id": name, "path": path, "exists": mtime is not None, "updated_at": _iso(mtime)})
    return {"available": True, "items": items, "total": len(items)}


def _agents_block(orchestrator: Any) -> tuple[dict, dict[str, set[str]]]:
    if orchestrator is None:
        return _unavailable("orchestrator not initialized"), {}
    agents = []
    # Reuse the roster's tool sets for the connection links. Keep them out
    # of the public map and never ask the dispatch path to authorize a read.
    allowed = {}
    for a in orchestrator.list_agents():
        allowed[a["key"]] = set(a["effective_tools"])
        agents.append({
            "id": a.get("key", ""),
            "name": a.get("name") or a.get("key", ""),
            "type": a.get("type") or "specialist",
            "status": a.get("status") or "active",
            "roster_group": a.get("roster_group") or "",
            "skills": list(a.get("skills") or []),
            "modules": list(a.get("modules") or []),
        })
    return {"available": True, "items": agents, "total": len(agents)}, allowed


def _skills_block(skill_loader: Any, recorder: Any, agents: list[dict]) -> dict:
    """Every loaded skill with the agents that list it and its use count."""
    if skill_loader is None:
        return _unavailable("skill loader not initialized")
    owners: dict[str, list[str]] = {}
    for agent in agents:
        for skill in agent["skills"]:
            owners.setdefault(skill, []).append(agent["id"])
    items = []
    for skill in skill_loader.list_skills():
        name = skill.get("name", "")
        use_count = 0
        if recorder is not None:
            try:
                use_count = int((recorder.get_usage(skill.get("path", "")) or {}).get("use_count") or 0)
            except Exception:  # noqa: BLE001 — a broken usage sidecar reads as unused, never fails the map
                use_count = 0
        items.append({
            "id": name,
            "title": skill.get("title") or name,
            "category": skill.get("category") or "",
            "status": skill.get("status") or "",
            "updated_at": _iso(skill.get("modified_at")),
            "use_count": use_count,
            "agents": sorted(owners.get(name, [])),
        })
    return {"available": True, "items": items, "total": len(items)}


async def _routines_block(cron: Any, orchestrator: Any) -> dict:
    """Every scheduled job. A job created through the routine blueprint is a
    ``routine`` (an agent's recurring task); the rest are the system's own."""
    from agntspace.automation.routines import list_routines, scheduled_job_label

    if cron is None:
        return _unavailable("scheduler not initialized")
    jobs = await cron.list_jobs()
    routines = {r.get("name"): r for r in list_routines(jobs, orchestrator)}
    items = []
    for job in jobs:
        name = job.get("name", "")
        routine = routines.get(name)
        items.append({
            "id": name,
            "label": scheduled_job_label(name, routine),
            "kind": "routine" if routine else "job",
            "agent_key": (routine or {}).get("agent_key") or None,
            "enabled": bool(job.get("enabled")),
            "schedule": job.get("schedule") or "",
            "last_run": job.get("last_run"),
            "next_run": job.get("next_run"),
            "last_result": job.get("last_result"),
        })
    return {"available": True, "items": items, "total": len(items)}


def _connections_block(registry: Any, channels: Any, mcp: Any, allowed: dict[str, set[str]]) -> dict:
    """The apps the agent can reach outside the chat: the integrations marked
    ``external`` (the same set /connections lists; internal subsystems are not
    apps), message channels, and external MCP servers. Each names the agents
    whose allowed tools include one of its tools."""
    if registry is None and channels is None and mcp is None:
        return _unavailable("no integration registry, channel manager or MCP client")
    items = []
    for integration in (registry.list_integrations() if registry is not None else []):
        if not integration.get("external"):
            continue
        tools = set(integration.get("tools") or [])
        items.append({
            "id": f"integration:{integration.get('name', '')}",
            "label": integration.get("display_name") or integration.get("name", ""),
            "kind": "integration",
            "connected": bool(integration.get("connected")),
            "tools": len(tools),
            "agents": sorted(k for k, mine in allowed.items() if tools & mine),
        })
    for channel in (channels.list_channels() if channels is not None else []):
        items.append({
            "id": f"channel:{channel.get('name', '')}",
            "label": channel.get("name", ""),
            "kind": "channel",
            "connected": bool(channel.get("connected")),
            "tools": 0,
            "agents": [],
        })
    for server in (mcp.list_servers() if mcp is not None else []):
        items.append({
            "id": f"mcp:{server.get('name', '')}",
            "label": server.get("name", ""),
            "kind": "mcp",
            "connected": server.get("status") == "connected" or bool(server.get("connected")),
            "tools": 0,
            "agents": [],
        })
    return {"available": True, "items": items, "total": len(items)}


async def _memory_block(request: Request) -> dict:
    """The three system layers (true triple counts), the rolling summaries,
    and the size of the knowledge graph they sit on."""
    graph = getattr(request.app.state, "knowledge_graph", None)
    if graph is None:
        return {**_unavailable("knowledge graph not initialized"), "layers": [], "summaries": [], "graph": None}

    def _counts() -> tuple[list[dict], dict]:
        layers = [{"id": layer, "count": len(graph.triples_by_layer(layer))} for layer in _CLS_LAYERS]
        nodes, edges = graph.node_edge_counts()
        return layers, {"nodes": nodes, "edges": edges}

    layers, totals = await asyncio.to_thread(_counts)

    summaries: list[dict] = []
    try:
        from agntspace.api.routes.memory import list_summaries

        for row in await list_summaries(request):
            summaries.append({
                "id": row.get("layer", ""),
                "exists": bool(row.get("exists")),
                "updated_at": row.get("updated") or None,
            })
    except Exception as exc:  # noqa: BLE001 — summaries are one part of the block; the layer counts still stand
        log.info("system map: memory summaries unavailable: %s", exc)

    items = [*layers, *summaries]
    return {"available": True, "layers": layers, "summaries": summaries, "graph": totals, "items": items, "total": len(items)}


async def _read_block(read: Awaitable[dict], **missing: Any) -> dict:
    try:
        return await read
    except Exception as exc:  # noqa: BLE001 — isolate one unavailable service, propagate cancellation
        return {**_unavailable(exc), **missing}


def _roster_and_skills(state: Any, orchestrator: Any) -> tuple[dict, dict[str, set[str]], dict]:
    try:
        agents_block, allowed = _agents_block(orchestrator)
    except Exception as exc:  # noqa: BLE001
        agents_block, allowed = _unavailable(exc), {}

    try:
        skills = _skills_block(
            getattr(state, "skills", None), getattr(state, "skill_usage_recorder", None),
            agents_block["items"],
        )
    except Exception as exc:  # noqa: BLE001
        skills = _unavailable(exc)
    return agents_block, allowed, skills


@router.get("")
async def get_system_map(request: Request) -> dict:
    """Core, agents, skills, routines, memory and connected apps in one read.
    Every list here is bounded by domain (seven core files, the installed
    skills and agents, the scheduler's jobs, the configured connections), so
    each ``total`` is the true count."""
    state = request.app.state
    orchestrator = getattr(state, "orchestrator", None)

    # File mtimes, skill usage sidecars and graph counts can each be slow.
    # Only skill ownership depends on the roster. Run independent reads
    # together and preserve each block's failure boundary.
    core, roster, routines, memory = await asyncio.gather(
        _read_block(asyncio.to_thread(_core_block, getattr(state, "vault_reader", None))),
        asyncio.to_thread(_roster_and_skills, state, orchestrator),
        _read_block(_routines_block(getattr(state, "cron", None), orchestrator)),
        _read_block(_memory_block(request), layers=[], summaries=[], graph=None),
    )
    agents_block, allowed, skills = roster

    try:
        connections = _connections_block(
            getattr(state, "registry", None),
            getattr(state, "channel_manager", None),
            getattr(state, "mcp_client", None),
            allowed,
        )
    except Exception as exc:  # noqa: BLE001
        connections = _unavailable(exc)

    return {
        "core": core,
        "agents": agents_block,
        "skills": skills,
        "routines": routines,
        "memory": memory,
        "connections": connections,
        "generated_at": datetime.now(tz=UTC).isoformat(),
    }


@router.get("/work-status")
async def get_module_work_status(request: Request) -> dict:
    """Payload-free, complete counters for the launcher. Fail independently."""
    from agntspace.video.jobs import get_registry

    result: dict[str, Any] = {"generated_at": datetime.now(tz=UTC).isoformat()}
    queue = getattr(request.app.state, "work_queue", None)
    try:
        if queue is None:
            raise RuntimeError("Work queue not initialized")
        result["queue"] = {"available": True, "types": await queue.counts_by_type()}
    except Exception as exc:  # noqa: BLE001 — unknown must not masquerade as an empty queue
        result["queue"] = {"available": False, "error": str(exc)}
    try:
        result["video"] = {"available": True, "states": await get_registry().counts(), "scope": "retained"}
    except Exception as exc:  # noqa: BLE001 — independent availability
        result["video"] = {"available": False, "error": str(exc)}
    return result


# ── Timeline: what changed when, one row per layer ─────────────────────────

_TIMELINE_DAYS = 60


def department_of(path: str) -> str:
    """The vault department a logical file path belongs to: each knowledge base
    on its own, every other top-level area as one, "" for a bare name.

    Mirrors ``departmentOf`` in ui/src/pages/graph/system/globeLayout.ts — the
    globe colours by the same departments the timeline rows by. Both carry the
    same example table in their tests. The rule itself is
    ``memory.workspace_map.area_of``, which the agent's workspace map uses too."""
    from agntspace.memory.workspace_map import area_of

    return area_of(path)


def _local_day(value: Any, tz: Any) -> str | None:
    """Epoch seconds or an ISO timestamp → the local calendar day, else None."""
    if value is None or value == "":
        return None
    try:
        if isinstance(value, (int, float)):
            moment = datetime.fromtimestamp(float(value), tz=UTC)
        else:
            moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=UTC)
        return moment.astimezone(tz).date().isoformat()
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def _row(row_id: str, kind: str, items: list[dict], start: str, department: str | None = None) -> dict:
    """A timeline row. Counts come from the complete item list (Rule 20):
    ``in_window`` + ``older`` + ``undated`` == ``total``."""
    in_window = sum(1 for i in items if i["date"] and i["date"] >= start)
    undated = sum(1 for i in items if not i["date"])
    return {
        "id": row_id,
        "kind": kind,
        "department": department,
        "total": len(items),
        "in_window": in_window,
        "older": len(items) - in_window - undated,
        "undated": undated,
        "items": sorted(items, key=lambda i: (i["date"] or "", i["label"]), reverse=True),
    }


def _memory_rows(graph: Any, reader: Any, tz: Any, start: str) -> list[dict]:
    """One row per department, from the knowledge graph's FILE nodes (the same
    nodes the globe draws) and each file's last change on disk. Entities carry
    no edit time, so they are not on the timeline."""
    data = graph.get_graph_data(allow_stale=True)
    by_dept: dict[str, list[dict]] = {}
    for node in data.get("nodes") or []:
        if node.get("type") != "file":
            continue
        path = str(node.get("id") or "")
        dept = department_of(path)
        if not dept:
            continue
        by_dept.setdefault(dept, []).append({
            "id": path,
            "label": node.get("label") or path.rsplit("/", 1)[-1],
            "date": _local_day(reader.file_mtime(path) if reader is not None else None, tz),
        })
    return [_row(f"memory:{dept}", "memory", items, start, department=dept) for dept, items in sorted(by_dept.items())]


@router.get("/timeline")
async def get_timeline(request: Request, days: int = Query(_TIMELINE_DAYS, ge=1, le=366)) -> dict:
    """What each layer last changed, by local day, for the last ``days`` days.

    Rows: apps, routines, core, agents, one per memory department, skills.
    Every row lists ALL its items with their day (``null`` when the item has
    no date), so the counts are true and a cell can name what it holds. Days
    are calendar days in the user's timezone. A row whose source cannot be
    read is reported under ``unavailable`` with its error, never as an empty
    row."""
    from agntspace.infra.timezone import get_tz, get_tz_name

    state = request.app.state
    tz = get_tz()
    today = datetime.now(tz).date()
    start_day = today - timedelta(days=days - 1)
    start = start_day.isoformat()
    day_list = [(start_day + timedelta(days=i)).isoformat() for i in range(days)]
    reader = getattr(state, "vault_reader", None)
    orchestrator = getattr(state, "orchestrator", None)
    rows: list[dict] = []
    unavailable: list[dict] = []

    def failed(row_id: str, exc: Exception | str) -> None:
        unavailable.append({"id": row_id, "error": str(exc)})

    try:
        mcp = getattr(state, "mcp_client", None)
        apps = _connections_block(getattr(state, "registry", None), getattr(state, "channel_manager", None), mcp, {})
        if not apps.get("available"):
            raise RuntimeError(apps.get("error") or "apps unavailable")
        servers = {f"mcp:{s.get('name', '')}": s for s in (mcp.list_servers() if mcp is not None else [])}
        rows.append(_row("apps", "apps", [
            {"id": a["id"], "label": a["label"], "date": _local_day((servers.get(a["id"]) or {}).get("last_connected_at"), tz)}
            for a in apps["items"]
        ], start))
    except Exception as exc:  # noqa: BLE001 — each row reports its own failure
        failed("apps", exc)

    try:
        cron = getattr(state, "cron", None)
        if cron is None:
            raise RuntimeError("scheduler not initialized")
        block = await _routines_block(cron, orchestrator)
        rows.append(_row("routines", "routines", [
            {"id": r["id"], "label": r["label"], "date": _local_day(r["last_run"], tz), "kind": r["kind"]}
            for r in block["items"]
        ], start))
    except Exception as exc:  # noqa: BLE001
        failed("routines", exc)

    try:
        core = _core_block(reader)
        if not core.get("available"):
            raise RuntimeError(core.get("error") or "core unavailable")
        rows.append(_row("core", "core", [
            {"id": c["id"], "label": c["id"], "date": _local_day(c["updated_at"], tz)} for c in core["items"]
        ], start))
    except Exception as exc:  # noqa: BLE001
        failed("core", exc)

    try:
        if orchestrator is None or reader is None:
            raise RuntimeError("orchestrator or vault reader not initialized")
        rows.append(_row("agents", "agents", [
            {
                "id": a.get("key", ""),
                "label": a.get("name") or a.get("key", ""),
                "date": _local_day(reader.file_mtime(f"system/agents/{a.get('key', '')}.md"), tz),
            }
            for a in orchestrator.list_agents()
        ], start))
    except Exception as exc:  # noqa: BLE001
        failed("agents", exc)

    try:
        graph = getattr(state, "knowledge_graph", None)
        if graph is None:
            raise RuntimeError("knowledge graph not initialized")
        rows.extend(await asyncio.to_thread(_memory_rows, graph, reader, tz, start))
    except Exception as exc:  # noqa: BLE001
        failed("memory", exc)

    try:
        skills = getattr(state, "skills", None)
        if skills is None:
            raise RuntimeError("skill loader not initialized")
        rows.append(_row("skills", "skills", [
            {"id": s.get("name", ""), "label": s.get("title") or s.get("name", ""), "date": _local_day(s.get("modified_at"), tz)}
            for s in skills.list_skills()
        ], start))
    except Exception as exc:  # noqa: BLE001
        failed("skills", exc)

    return {
        "from": start,
        "to": today.isoformat(),
        "days": day_list,
        "timezone": get_tz_name(),
        "rows": rows,
        "unavailable": unavailable,
    }
