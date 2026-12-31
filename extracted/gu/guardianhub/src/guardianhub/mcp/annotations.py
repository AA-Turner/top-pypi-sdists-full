"""
Pāṇinian annotations for domain-agent MCP tools, and the registry the Ashtadhyayi compiler reads.

Every domain agent exposes its OWN tools (no shared/copied tool sets). The pattern:

    from guardianhub.mcp.annotations import ashtadhyayi_tool, call_muscle, register_annotated_tools_route

    @mcp_server.tool(name="run_relational_db_recon")
    @ashtadhyayi_tool(dhatu_root="doṣa_nirdeśa", karaka_role="karma", asset_domain="relational_database",
                      governance_tier="RULE_GOVERNED_PRIMITIVE", action_directive="EXECUTE_DB_RECON",
                      subsequent_root="execute_relational_db_scan")
    async def run_relational_db_recon(database_url: str) -> dict:
        # docstring: what the tool does (OpenClaw shows it to the model)
        return await call_muscle(MUSCLE_REF, "run_relational_db_recon", {"database_url": database_url})

    # main.py
    register_annotated_tools_route(app, mcp_server, default_domain="relational_database")

`call_muscle` wraps the tool arguments in the same {"step": {"tool_args": ...}} envelope the Temporal
activities already parse, so an MCP call and a mission step run the same code.
"""
from __future__ import annotations

from functools import wraps
from typing import Any, Callable, Dict, Iterable, Optional

from guardianhub import get_logger

logger = get_logger(__name__)

# Governance tiers used across agents (free-form strings are still accepted)
READ_ONLY = "RULE_GOVERNED_PRIMITIVE"
AUTONOMOUS = "AUTONOMOUS_INFRASTRUCTURE_NODE"
HUMAN_GATED = "GOVERNED_HUMAN_APPROVAL"


def ashtadhyayi_tool(
    dhatu_root: str,
    karaka_role: str,
    asset_domain: str,
    governance_tier: str,
    action_directive: str,
    subsequent_root: Optional[str] = None,
    default_args: Optional[Dict[str, Any]] = None,
    check: Optional[list] = None,
    result_model: Optional[Any] = None,
    ui_node: Optional[str] = None,
    abilities: Optional[Iterable[str]] = None,
    undo: Optional[str] = None,
):
    """Attach Pāṇinian grammar metadata to an MCP tool (apply BELOW @mcp_server.tool).

    check: step-check rules (guardianhub.agents.checks) the tool's result must satisfy; published in
    the annotated-tools registry so peers and the planner can see what the tool promises.
    result_model: the pydantic model of the tool's typed result; its jsonSchema is published in the registry.
    ui_node: the SDUI node that lays the result out by default (guardianhub.agents.result_views; a tenant admin
    may override it). Both are optional: a tool without them streams as before.
    abilities: what the tool needs a mission to be allowed (guardianhub.agents.abilities.ABILITIES); [] when it needs
    none. Left out, the tool counts as undeclared: recorded, and refused where the rules are enforced.
    undo: how to take the change back, in a sentence; shown to the person who approves it (guardianhub.agents.change_gate).
    """
    if abilities is not None:
        from guardianhub.agents.abilities import check_names
        abilities = check_names(abilities)
    if check:
        from guardianhub.agents.checks import validate_rules
        validate_rules(check)

    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await func(*args, **kwargs)

        wrapper._ashtadhyayi_meta = {
            "tool_id": func.__name__,
            "dhatu_root": dhatu_root,
            "karaka_role": karaka_role,
            "asset_domain": asset_domain,
            "governance_tier": governance_tier,
            "action_directive": action_directive,
            "subsequent_root": subsequent_root,
            "default_args": default_args or {},
            "check": list(check or []),
            "ui_node": ui_node,
            "result_model": result_model,
            "abilities": abilities,
            "undo": undo,
        }
        # The step events (guardianhub.agents.step_events) read a step's annotation by its tool name
        from guardianhub.agents import step_events
        step_events.register(func.__name__, wrapper._ashtadhyayi_meta)
        return wrapper

    return decorator


def step_payload(step_id: str, tool_args: Dict[str, Any], tenant_id: Optional[str] = None, **extra: Any) -> Dict[str, Any]:
    """The payload envelope Temporal activities receive for a mission step."""
    payload: Dict[str, Any] = {
        "step": {"step_id": step_id, "tool_args": {k: v for k, v in tool_args.items() if v is not None}},
        "metadata": {"tenant_id": tenant_id} if tenant_id else {},
    }
    if tenant_id:
        payload["tenant_id"] = tenant_id
    payload.update(extra)
    return payload


async def call_muscle(
    muscle: Any,
    method: str,
    tool_args: Optional[Dict[str, Any]] = None,
    tenant_id: Optional[str] = None,
    **extra: Any,
) -> Any:
    """Run the agent's activity `method` with tool_args in the mission-step envelope."""
    if muscle is None:
        return {"status": "error", "message": "Muscle reference unbound (agent still starting)."}
    fn = getattr(muscle, method, None)
    if fn is None:
        return {"status": "error", "message": f"{type(muscle).__name__} has no capability '{method}'."}
    return await fn(step_payload(method, tool_args or {}, tenant_id, **extra))


def _tools(mcp_server: Any) -> Dict[str, Any]:
    """{name: function} for MCPServer/FastMCP across mcp versions."""
    manager = getattr(mcp_server, "_tool_manager", None)
    tools = getattr(manager, "_tools", None) or {}
    return {name: getattr(info, "fn", info) for name, info in tools.items()}


def build_action_registry(
    mcp_server: Any,
    default_domain: str = "default",
    preferred_domains: Iterable[str] = (),
) -> Dict[str, Dict[str, Any]]:
    """
    Root/domain-indexed action registry for the Ashtadhyayi compiler.

    Keys: "<root>@<asset_domain>", "<root>" (first wins unless the domain is preferred) and an
    ASCII alias of each without diacritics (ṣ→s, ā→a, ṭ→t).
    """
    preferred = set(preferred_domains)
    registry: Dict[str, Dict[str, Any]] = {}

    def put(key: str, entry: Dict[str, Any], primary: bool, domain: str) -> None:
        if not primary or key not in registry or domain in preferred:
            registry[key] = entry

    for tool_name, func in _tools(mcp_server).items():
        meta = getattr(func, "_ashtadhyayi_meta", None)
        if not meta:
            registry[tool_name] = {
                "directive": tool_name.upper(), "bound_tool": tool_name, "default_args": {},
                "karaka_role": "karma", "asset_domain": default_domain, "subsequent_root": None,
                "governance_tier": READ_ONLY,
            }
            continue
        root = meta.get("dhatu_root", tool_name)
        domain = meta.get("asset_domain", default_domain)
        entry = {
            "directive": meta.get("action_directive", tool_name.upper()),
            "bound_tool": meta.get("tool_id", tool_name),
            "default_args": meta.get("default_args", {}),
            "karaka_role": meta.get("karaka_role", "karma"),
            "asset_domain": domain,
            "subsequent_root": meta.get("subsequent_root"),
            "governance_tier": meta.get("governance_tier"),
            "check": meta.get("check") or [],
        }
        if meta.get("abilities") is not None:
            entry["abilities"] = meta["abilities"]
        if meta.get("ui_node"):
            entry["ui_node"] = meta["ui_node"]
        if meta.get("result_model") is not None:
            from guardianhub.agents.result_views import schema_of
            entry["result_schema"] = schema_of(meta["result_model"])
        clean = root.replace("ṣ", "s").replace("ā", "a").replace("ṭ", "t")
        put(f"{root}@{domain}", entry, False, domain)
        put(root, entry, True, domain)
        put(f"{clean}@{domain}", entry, False, domain)
        put(clean, entry, True, domain)
    return registry


def register_annotated_tools_route(
    app: Any,
    mcp_server: Any,
    default_domain: str = "default",
    preferred_domains: Iterable[str] = (),
    path: str = "/api/v1/registry/annotated-tools",
) -> None:
    """GET <path> -> {"agent", "action_registry", "tools"}: what the Ashtadhyayi compiler indexes."""
    from guardianhub.config.settings import settings

    preferred = tuple(preferred_domains)

    @app.get(path, tags=["MCP"])
    async def annotated_tools():
        registry = build_action_registry(mcp_server, default_domain, preferred)
        return {
            "agent": settings.service.name,
            "action_registry": registry,
            "tools": sorted(_tools(mcp_server)),
        }
