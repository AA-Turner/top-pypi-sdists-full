"""A Session's carried state holds each listed MCP tool's description and schemas once.

A materialization keeps each tool an MCP source listed (`source_snapshots`) and each tool the agent
provides (`configuration.provided_tools`): both are "listed" tools here. Core's tool groups
(`core_capabilities`) repeat each one's description and schemas. The effective configuration
(`RuntimeSessionState.config`) repeats Core's tool groups again. With many connectors, those copies
are most of the carried state. At 60 connectors of 15 tools that's about 0.9 MB of the compressed
continue-as-new payload, two thirds of it copies.

The carried form drops a copy only where it equals its source, and no note records the drop:
- a Core tool bound to a listed tool has no `description`, `input_schema` or `output_schema` key
  when those equal the listed tool's; the reader takes a missing key from the listing;
- the effective configuration has no `tool_groups` key when they are the base configuration's
  groups followed by the active materialization's Core groups (manager.py); the reader derives them.

A field that differs from its source stays in the carried form, so nothing is lost if a copy ever
drifts from its listing. Every dump (journals, queries, logs) keeps every copy: only
`without_tool_copies` drops anything. It is a function, not a serializer on the model, so a dump
that does not drop copies runs entirely in pydantic-core: a serializer on the model would build the
whole state as Python objects inside the workflow task, even for `model_dump_json`.

The reader is `with_tool_copies`, one explicit step before the state is validated (ADR 0043): no
validator on a model restores a copy. It runs only on a payload carried in the latest version
(`continuation_state`, ADR 0044), so a plain state, which carries every copy, is never rewritten.
"""

import json
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from pydantic_core import to_json

from ..model import saved_state_json
from .models import McpSourceSnapshot, mcp_tool_binding_id

if TYPE_CHECKING:
    from ..session.state import RuntimeSessionState

# A Core tool's field, with the names a listed MCP tool carries it under (MCP's with `by_alias`,
# the snake_case one without) and its value when the listed tool leaves it out.
_LISTED_FIELDS: Mapping[str, tuple[tuple[str, ...], Any]] = {
    "description": (("description",), ""),
    "input_schema": (("inputSchema", "input_schema"), {}),
    "output_schema": (("outputSchema", "output_schema"), None),
}


def without_tool_copies(state: dict[str, Any]) -> dict[str, Any]:
    """The JSON-mode dump of a `RuntimeSessionState` with each listed tool's copies dropped, as the
    continue-as-new payload carries it. `with_tool_copies` puts them back."""

    carried = _drop_config_tool_groups(state)
    materializations = carried.get("capability_materializations")
    if isinstance(materializations, dict):
        carried = {
            **carried,
            "capability_materializations": {
                revision: _drop_listed_copies(materialization)
                for revision, materialization in materializations.items()
            },
        }
    return carried


def with_tool_copies(state: dict[str, Any]) -> dict[str, Any]:
    """The carried `state` with each dropped copy taken back from its source: the materializations'
    Core tools from their listings first, then the effective configuration's tool groups."""

    materializations = state.get("capability_materializations")
    if isinstance(materializations, dict):
        state = {
            **state,
            "capability_materializations": {
                revision: _restore_listed_copies(materialization)
                for revision, materialization in materializations.items()
            },
        }
    return _restore_config_tool_groups(state)


def _drop_listed_copies(materialization: dict[str, Any]) -> dict[str, Any]:
    """The dumped `materialization` without each Core tool field equal to its listed tool's."""

    listed = _listed_tools(materialization)
    if not listed:
        return materialization

    def without_copies(tool: dict[str, Any], listed_tool: Mapping[str, Any]) -> dict[str, Any]:
        return {
            key: value
            for key, value in tool.items()
            if not (key in _LISTED_FIELDS and _same_json(value, _listed_value(listed_tool, key)))
        }

    return _map_routed_tools(materialization, listed, without_copies)


def _restore_listed_copies(materialization: dict[str, Any]) -> dict[str, Any]:
    """The carried `materialization` with each field a Core tool dropped taken from its listed
    tool."""

    listed = _listed_tools(materialization)
    if not listed:
        return materialization

    def with_copies(tool: dict[str, Any], listed_tool: Mapping[str, Any]) -> dict[str, Any]:
        missing = {
            key: _listed_value(listed_tool, key) for key in _LISTED_FIELDS if key not in tool
        }
        return {**tool, **missing}

    return _map_routed_tools(materialization, listed, with_copies)


def _drop_config_tool_groups(state: dict[str, Any]) -> dict[str, Any]:
    """The dumped `state` without the effective configuration's tool groups, when they are the base
    configuration's groups plus the active materialization's Core groups. Call it before the
    materializations drop their listed copies."""

    config = state.get("config")
    derived = _derived_tool_groups(state)
    if not isinstance(config, dict) or derived is None:
        return state
    capabilities = config.get("capabilities")
    if not isinstance(capabilities, dict) or "tool_groups" not in capabilities:
        return state
    if capabilities["tool_groups"] != derived:
        return state
    without_groups = {key: value for key, value in capabilities.items() if key != "tool_groups"}
    return {**state, "config": {**config, "capabilities": without_groups}}


def _restore_config_tool_groups(state: dict[str, Any]) -> dict[str, Any]:
    """The state with the effective configuration's tool groups derived where they are missing."""

    config = state.get("config")
    if not isinstance(config, dict):
        return state
    capabilities = config.get("capabilities")
    if not isinstance(capabilities, dict) or "tool_groups" in capabilities:
        return state
    derived = _derived_tool_groups(state)
    if derived is None:
        raise ValueError(
            "a carried state has no configuration tool groups and no active capability "
            "materialization or base configuration to derive them from"
        )
    return {
        **state,
        "config": {**config, "capabilities": {**capabilities, "tool_groups": derived}},
    }


def _derived_tool_groups(state: Mapping[str, Any]) -> list[Any] | None:
    """The effective configuration's tool groups: the active materialization's Core capabilities
    already hold the base configuration's groups, then the Core groups (manager.py). None when
    either is missing."""

    active = _active_materialization(state)
    base_config = state.get("base_config")
    if active is None or not isinstance(base_config, dict):
        return None
    base_capabilities = base_config.get("capabilities")
    if not isinstance(base_capabilities, dict):
        return None
    return list(active["core_capabilities"].get("tool_groups", []))


def _active_materialization(state: Mapping[str, Any]) -> dict[str, Any] | None:
    materializations = state.get("capability_materializations")
    if not isinstance(materializations, dict):
        return None
    revision = state.get("active_capability_revision", 0)
    # JSON keys are strings; a state dumped in Python mode keeps them as ints.
    active = materializations.get(revision, materializations.get(str(revision)))
    return active if isinstance(active, dict) else None


def _listed_tools(materialization: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    """Each tool a listed MCP source holds (`mcp_tool_binding_id`), and each tool the agent
    provides (its configuration's `provided_tools`), by its binding."""

    listed: dict[str, Mapping[str, Any]] = {
        mcp_tool_binding_id(snapshot["source"]["id"], tool["name"]): tool
        for snapshot in materialization.get("source_snapshots", [])
        if snapshot.get("type") == "mcp" and snapshot.get("status") == "succeeded"
        for tool in snapshot.get("tools", [])
    }
    configuration = materialization.get("configuration")
    provided = configuration.get("provided_tools", []) if isinstance(configuration, dict) else []
    for tool in provided:
        binding = tool.get("binding") if isinstance(tool, dict) else None
        if isinstance(binding, dict) and isinstance(binding.get("id"), str):
            listed.setdefault(binding["id"], tool)
    return listed


def _same_json(left: Any, right: Any) -> bool:
    """Whether two JSON values read back the same. Python's `==` holds for `1`, `1.0` and `True`,
    which JSON keeps apart: a schema's `1.0` must not come back as its listing's `1`."""

    kind = type(left)
    if kind is not type(right):
        return False
    if kind is str:
        return left == right
    if kind is dict:
        if len(left) != len(right):
            return False
        for key, value in left.items():
            if key not in right or not _same_json(value, right[key]):
                return False
        return True
    if kind is list:
        return len(left) == len(right) and all(map(_same_json, left, right))
    if kind is float:
        # `-0.0 == 0.0`, but JSON writes them apart.
        return repr(left) == repr(right)
    if kind is int or kind is bool or left is None:
        return left == right
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def _map_routed_tools(
    materialization: dict[str, Any],
    listed: Mapping[str, Mapping[str, Any]],
    change: Any,
) -> dict[str, Any]:
    """`materialization` with `change(tool, listed_tool)` applied to each Core tool whose route
    binds a listed MCP tool."""

    routes = materialization.get("routes", {})

    def listed_tool(group: Mapping[str, Any], tool: Mapping[str, Any]) -> Mapping[str, Any] | None:
        route = routes.get(f"provided:{group['name']}.{tool['name']}")
        binding = route.get("binding", {}).get("id") if isinstance(route, dict) else None
        return listed.get(binding) if binding is not None else None

    capabilities = materialization["core_capabilities"]
    groups = [
        {
            **group,
            "tools": [
                change(tool, source) if (source := listed_tool(group, tool)) is not None else tool
                for tool in group.get("tools", [])
            ],
        }
        for group in capabilities.get("tool_groups", [])
    ]
    return {**materialization, "core_capabilities": {**capabilities, "tool_groups": groups}}


def _listed_value(listed_tool: Mapping[str, Any], field: str) -> Any:
    names, default = _LISTED_FIELDS[field]
    for name in names:
        value = listed_tool.get(name)
        if value is not None:
            return value
    return default


def share_tool_catalog(state: "RuntimeSessionState") -> "RuntimeSessionState":
    """Re-link equal tool schemas and capability sets within a decoded ``state``."""
    for mat in state.capability_materializations.values():
        listed: dict[str, Any] = {p.binding.id: p for p in mat.configuration.provided_tools} | {
            mcp_tool_binding_id(snap.source.id, tool.name): tool
            for snap in mat.source_snapshots
            if isinstance(snap, McpSourceSnapshot)
            for tool in snap.tools
        }
        for group in mat.core_capabilities.tool_groups:
            for tool in group.tools:
                route = mat.provided_tool_route(group.name, tool.name)
                src = None if route is None else listed.get(route.binding.id)
                if src is None:
                    continue
                if tool.description == (desc := src.description or ""):
                    object.__setattr__(tool, "description", desc)
                for field in ("input_schema", "output_schema"):
                    val, s_val = getattr(tool, field), getattr(src, field)
                    if val is not s_val and to_json(val) == to_json(s_val):
                        object.__setattr__(tool, field, s_val)
    active = state.capability_materializations.get(state.active_capability_revision)
    if active is None or state.config.capabilities is active.core_capabilities:
        return state
    cfg, act = state.config.capabilities, active.core_capabilities
    if saved_state_json(cfg) == saved_state_json(act):
        object.__setattr__(state.config, "capabilities", act)
    elif len(cfg.tool_groups) == len(act.tool_groups) and all(
        saved_state_json(a) == saved_state_json(b)
        for a, b in zip(cfg.tool_groups, act.tool_groups, strict=True)
    ):
        object.__setattr__(cfg, "tool_groups", act.tool_groups)
    return state
