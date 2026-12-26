"""
Agent-chosen result views: a step's typed result, laid out by an SDUI node the agent ships (and a tenant admin may
override). Design: local_ai_guardian docs 02-principles/foundation/agent-result-views.md.

An agent:

    from guardianhub.agents import result_views

    SPECS = Path(__file__).resolve().parents[2] / "specs" / "sdui"     # <node>/jsonSchema.json + uiSchema.json

    view = {"node": "lexguard-income-tax", "title": "Income tax: AY 2026-27", "payload": {...}}   # its own builder
    outcome["ui"] = await result_views.post_result(view, step=step, session_id=session_id, tenant_id=tenant_id,
                                                   sutram_url=sutram_url, agent="lexguard-compliance-service",
                                                   specs_dir=SPECS)

post_result registers the agent's default node with the tenant's SDUI registry when the tenant has none of that name,
or an older default (a tenant admin's edit always wins), then posts a timeline event of kind 'result', data = {node, payload}, which
Studio draws with the node. It returns {node, payload} for the step's outcome. Best effort: it never raises.

Payloads carry amounts and statuses, never personal identifiers; the timeline keeps at most MAX_RESULT_CHARS of data.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple, Union

import httpx

from guardianhub import get_logger

logger = get_logger(__name__)

MAX_RESULT_CHARS = 16000          # Sutram mission_events.MAX_FORM_DATA: larger data is stored as {truncated: true}

_registered: Set[Tuple[str, str]] = set()


def node_spec(specs_dir: Union[str, Path], name: str) -> Optional[Dict[str, Any]]:
    """{json_schema, ui_schema} of the agent's node `name` (specs_dir/<name>/jsonSchema.json + uiSchema.json)."""
    folder = Path(specs_dir) / name
    try:
        return {"json_schema": json.loads((folder / "jsonSchema.json").read_text()),
                "ui_schema": json.loads((folder / "uiSchema.json").read_text())}
    except (OSError, ValueError):
        return None


def unknown_fields(payload: Dict[str, Any], json_schema: Optional[Dict[str, Any]]) -> List[str]:
    """Top-level payload fields the node's jsonSchema does not declare (a layout never shows them)."""
    props = (json_schema or {}).get("properties")
    if not isinstance(props, dict):
        return []
    return sorted(k for k in payload if k not in props)


def result_event(step: Dict[str, Any], view: Dict[str, Any], agent: str, status: str = "done") -> Dict[str, Any]:
    """The timeline event (kind 'result') Studio draws with the node; it nests under the step by step_id."""
    return {"kind": "result", "status": status, "source": agent, "step_id": step.get("step_id"),
            "title": view.get("title") or view["node"], "data": {"node": view["node"], "payload": view["payload"]}}


def _registry_url(tool_registry_url: Optional[str]) -> str:
    if tool_registry_url:
        return str(tool_registry_url).rstrip("/")
    from guardianhub.config.settings import settings
    return str(settings.endpoints.get("TOOL_REGISTRY_URL", "http://tools-registry.guardianhub.com")).rstrip("/")


def _headers(tenant_id: str) -> Dict[str, str]:
    from guardianhub.agents.auth import agent_auth_headers
    return {"X-Tenant-ID": str(tenant_id), **agent_auth_headers()}


def _older(node: Any, spec: Dict[str, Any]) -> bool:
    """The tenant's node was registered from another version of this spec. An edited node is compared by the default it
    keeps, not by the tenant's layout."""
    node = node if isinstance(node, dict) else {}
    kept = (node.get("props") or {}).get("agent_default") or node
    return bool(kept.get("uiSchema")) and (kept.get("jsonSchema"), kept["uiSchema"]) != (spec["json_schema"], spec["ui_schema"])


async def ensure_node(tenant_id: str, name: str, specs_dir: Union[str, Path], *, description: str = "",
                      tool_registry_url: Optional[str] = None, client: Optional[httpx.AsyncClient] = None) -> bool:
    """Registers the agent's default node with the tenant's SDUI registry when it has none of that name, or brings the
    agent's newer layout. The registry decides: it never replaces what a tenant admin edited, and answers 409 when the
    node is not the agent's to change. Cached per tenant and node. Never raises."""
    if not tenant_id or (tenant_id, name) in _registered:
        return bool(tenant_id)
    spec = node_spec(specs_dir, name)
    if not spec:
        logger.warning(f"⚠️ [RESULT_VIEW] no spec for node {name} in {specs_dir}")
        return False
    base, headers = _registry_url(tool_registry_url), _headers(tenant_id)
    own = client is None
    client = client or httpx.AsyncClient(timeout=10.0)
    try:
        r = await client.get(f"{base}/sdui/nodes/by-slug", params={"slug": f"/admin/nodes/{name}"}, headers=headers)
        if r.status_code == 404 or (r.status_code == 200 and _older(r.json(), spec)):
            new = r.status_code == 404
            r = await client.post(f"{base}/sdui/nodes/schema", headers=headers, json={
                "node_slug": name, "name": name, "title": spec["ui_schema"].get("label") or name,
                "description": description or "the agent's default result view", "category": "result", **spec})
            if new or r.status_code != 409:
                r.raise_for_status()
                logger.info(f"🧩 [RESULT_VIEW] {tenant_id}: {'registered' if new else 'sent the newer'} SDUI node {name}")
        elif r.status_code != 200:
            logger.warning(f"⚠️ [RESULT_VIEW] {tenant_id}: node {name} lookup answered {r.status_code}")
            return False
        _registered.add((tenant_id, name))
        return True
    except Exception as e:
        logger.warning(f"⚠️ [RESULT_VIEW] {tenant_id}: node {name} not registered: {type(e).__name__}")
        return False
    finally:
        if own:
            await client.aclose()


async def post_result(view: Optional[Dict[str, Any]], *, step: Dict[str, Any], session_id: str,
                      tenant_id: Optional[str], sutram_url: Optional[str], agent: str,
                      specs_dir: Union[str, Path], status: str = "done",
                      tool_registry_url: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Registers the node if the tenant has none, posts the 'result' event and returns {node, payload} for the
    step's outcome (None without a view). Never raises."""
    if not view or not view.get("node") or not isinstance(view.get("payload"), dict):
        return None
    ui = {"node": view["node"], "payload": view["payload"]}
    try:
        spec = node_spec(specs_dir, view["node"])
        extra = unknown_fields(view["payload"], (spec or {}).get("json_schema"))
        if extra:
            logger.warning(f"⚠️ [RESULT_VIEW] {session_id}: {view['node']} payload fields not in its schema: {extra}")
        size = len(json.dumps(ui, default=str))
        if size > MAX_RESULT_CHARS:
            logger.warning(f"⚠️ [RESULT_VIEW] {session_id}: {view['node']} payload is {size} characters, over "
                           f"{MAX_RESULT_CHARS}: the timeline will keep only a placeholder")
        await ensure_node(str(tenant_id or ""), view["node"], specs_dir, tool_registry_url=tool_registry_url)
        from guardianhub.agents import mission_stream
        await mission_stream.post_events(session_id, tenant_id, [result_event(step, view, agent, status)],
                                         sutram_url)
    except Exception as e:
        logger.warning(f"⚠️ [RESULT_VIEW] {session_id}: result not posted: {type(e).__name__}: {e}")
    return ui


def schema_of(model: Any) -> Optional[Dict[str, Any]]:
    """The jsonSchema of a result model (a pydantic model class), for the annotated-tools registry."""
    fn = getattr(model, "model_json_schema", None)
    try:
        return fn() if callable(fn) else None
    except Exception:
        return None
