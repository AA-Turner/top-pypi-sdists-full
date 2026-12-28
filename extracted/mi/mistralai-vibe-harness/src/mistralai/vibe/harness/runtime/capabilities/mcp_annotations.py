"""MCP tool annotations: behaviour hints, UI metadata parsing plus app and integration payloads."""

from collections.abc import Mapping
from typing import Final, Literal, Protocol, cast

from pydantic import Field, JsonValue, TypeAdapter

from ...app_server.session.models.configuration import ToolAnnotations
from ...core import protocol as core_protocol
from ..model import RuntimeModel
from .models import McpIntegrationMetadata, SessionMaterialization

MCP_TOOL_MODEL_VISIBILITY: Final[Literal["model"]] = "model"
MCP_TOOL_APP_VISIBILITY: Final[Literal["app"]] = "app"
MCP_APP_ANNOTATION_KEY: Final[Literal["mcp_app"]] = "mcp_app"
MCP_INTEGRATION_ANNOTATION_KEY: Final[Literal["integration"]] = "integration"
MCP_UI_RESOURCE_URI_META_KEY: Final = "ui/resourceUri"
MCP_UI_URI_SCHEME: Final = "ui://"
type McpToolVisibility = Literal["model", "app"]
DEFAULT_MCP_TOOL_VISIBILITY: Final[tuple[McpToolVisibility, ...]] = (
    MCP_TOOL_MODEL_VISIBILITY,
    MCP_TOOL_APP_VISIBILITY,
)
_SUPPORTED_MCP_TOOL_VISIBILITIES: Final = frozenset(DEFAULT_MCP_TOOL_VISIBILITY)
_JSON_OBJECT_ADAPTER = TypeAdapter(dict[str, JsonValue])
# MCP's wire names of the hints an approver reads, by ToolAnnotations field. MCP's ``title``
# is left out: an approval has its own.
_MCP_TOOL_HINTS: Final = {
    "read_only_hint": "readOnlyHint",
    "destructive_hint": "destructiveHint",
    "idempotent_hint": "idempotentHint",
    "open_world_hint": "openWorldHint",
}


class McpAppToolResultSource(Protocol):
    content: list[core_protocol.ContentBlock]
    structured_content: JsonValue


class McpToolUiMetadata(RuntimeModel):
    ui_resource_uri: str | None = None
    declared_visibility: tuple[McpToolVisibility, ...] | None = None

    @property
    def visibility(self) -> tuple[McpToolVisibility, ...]:
        if self.declared_visibility is None:
            return DEFAULT_MCP_TOOL_VISIBILITY
        return self.declared_visibility

    @property
    def app_resource_uri(self) -> str | None:
        if MCP_TOOL_APP_VISIBILITY not in self.visibility:
            return None
        return self.ui_resource_uri

    def is_model_visible(self) -> bool:
        return MCP_TOOL_MODEL_VISIBILITY in self.visibility


class McpAppMetadata(RuntimeModel):
    ui_resource_uri: str
    connector_id: str
    # A plugin server's: the plugin version's mount reference, as the Host gave it, so a host
    # reads the View from the version the Session runs (an Agents SDK Registry plugin's is
    # `registry:<id>@<version>`).
    mount_ref: str | None = Field(default=None, exclude_if=lambda value: value is None)


def parse_mcp_tool_ui_metadata(meta: Mapping[str, JsonValue] | None) -> McpToolUiMetadata:
    return McpToolUiMetadata(
        ui_resource_uri=_parse_mcp_tool_ui_resource_uri(meta),
        declared_visibility=_parse_declared_mcp_tool_visibility(meta),
    )


def parse_mcp_tool_hints(annotations: JsonValue) -> ToolAnnotations | None:
    """The hints of an MCP tool's ``annotations`` object, as its server sends them.

    A hint that is absent or not a boolean is left out, so a server's malformed hint never
    costs the tool. None when the tool declares no hint.
    """

    if not isinstance(annotations, Mapping):
        return None
    hints = {
        field: value
        for field, wire_name in _MCP_TOOL_HINTS.items()
        if isinstance(value := annotations.get(wire_name), bool)
    }
    return ToolAnnotations(**hints) if hints else None


def mcp_app_metadata_from_tool(
    *,
    meta: Mapping[str, JsonValue] | None,
    connector_id: str | None,
    mount_ref: str | None = None,
) -> McpAppMetadata | None:
    if connector_id is None:
        return None
    ui_metadata = parse_mcp_tool_ui_metadata(meta)
    if ui_metadata.app_resource_uri is None:
        return None
    return McpAppMetadata(
        ui_resource_uri=ui_metadata.app_resource_uri,
        connector_id=connector_id,
        mount_ref=mount_ref,
    )


def mcp_app_running_annotations(metadata: McpAppMetadata | None) -> dict[str, JsonValue]:
    if metadata is None:
        return {}
    payload: dict[str, JsonValue] = {
        "uri": metadata.ui_resource_uri,
        "connector_id": metadata.connector_id,
    }
    if metadata.mount_ref is not None:
        payload["mount_ref"] = metadata.mount_ref
    return {MCP_APP_ANNOTATION_KEY: payload}


def mcp_integration_running_annotations(
    metadata: McpIntegrationMetadata | None,
) -> dict[str, JsonValue]:
    if metadata is None:
        return {}
    payload: dict[str, JsonValue] = {
        "id": metadata.id,
        "name": metadata.name,
    }
    if metadata.display_name is not None:
        payload["display_name"] = metadata.display_name
    if metadata.icon_url is not None:
        payload["icon_url"] = metadata.icon_url
    return {MCP_INTEGRATION_ANNOTATION_KEY: payload}


def mcp_integration_connector_id(annotations: Mapping[str, JsonValue]) -> str | None:
    payload = annotations.get(MCP_INTEGRATION_ANNOTATION_KEY)
    if not isinstance(payload, Mapping):
        return None
    connector_id = payload.get("id")
    return connector_id if isinstance(connector_id, str) else None


def provided_tool_connector_id(
    materialization: SessionMaterialization | None,
    call: core_protocol.ProvidedToolCall,
) -> str | None:
    """The connector a provided tool call belongs to in `materialization`, if any."""
    if materialization is None:
        return None
    route = materialization.provided_tool_route(call.group_name, call.tool_name)
    if route is None:
        return None
    return mcp_integration_connector_id(route.running_annotations)


def merge_mcp_app_route_annotations(
    route_annotations: Mapping[str, JsonValue],
    execution_annotations: Mapping[str, JsonValue],
) -> dict[str, JsonValue]:
    merged = {**route_annotations, **execution_annotations}
    for key in (MCP_APP_ANNOTATION_KEY, MCP_INTEGRATION_ANNOTATION_KEY):
        if key in route_annotations and key in execution_annotations:
            merged[key] = route_annotations[key]
    return merged


def with_mcp_app_completed_tool_result(
    annotations: Mapping[str, JsonValue],
    result: McpAppToolResultSource,
) -> dict[str, JsonValue]:
    updated = dict(annotations)
    payload = updated.get(MCP_APP_ANNOTATION_KEY)
    if not isinstance(payload, Mapping):
        return updated
    uri = payload.get("uri")
    connector_id = payload.get("connector_id")
    if not isinstance(uri, str) or not isinstance(connector_id, str):
        return updated
    # Keep what the call's annotation names besides the View, such as a plugin's `mount_ref`.
    updated[MCP_APP_ANNOTATION_KEY] = _JSON_OBJECT_ADAPTER.validate_python(
        {**payload, "tool_result": _mcp_app_tool_result(result)}
    )
    return updated


def _mcp_app_tool_result(result: McpAppToolResultSource) -> dict[str, JsonValue]:
    payload: dict[str, JsonValue] = {
        "content": [
            {"type": "text", "text": block.text}
            for block in result.content
            if isinstance(block, core_protocol.TextContentBlock) and block.text
        ]
    }
    if result.structured_content is not None:
        payload["metadata"] = {"structuredContent": result.structured_content}
    return payload


def _parse_mcp_tool_ui_resource_uri(meta: Mapping[str, JsonValue] | None) -> str | None:
    if meta is None:
        return None

    ui = meta.get("ui")
    uri = ui.get("resourceUri") if isinstance(ui, Mapping) else None
    if uri is None:
        uri = ui.get("resource_uri") if isinstance(ui, Mapping) else None
    if uri is None:
        uri = meta.get(MCP_UI_RESOURCE_URI_META_KEY)
    if not isinstance(uri, str):
        return None

    stripped = uri.strip()
    if not stripped.startswith(MCP_UI_URI_SCHEME) or len(stripped) == len(MCP_UI_URI_SCHEME):
        return None
    return stripped


def _parse_declared_mcp_tool_visibility(
    meta: Mapping[str, JsonValue] | None,
) -> tuple[McpToolVisibility, ...] | None:
    if meta is None:
        return None

    ui = meta.get("ui")
    visibility = ui.get("visibility") if isinstance(ui, Mapping) else None
    if not isinstance(visibility, list):
        return None

    parsed_visibility: list[McpToolVisibility] = []
    for item in visibility:
        if not isinstance(item, str) or item not in _SUPPORTED_MCP_TOOL_VISIBILITIES:
            return None
        parsed_visibility.append(cast(McpToolVisibility, item))
    return tuple(parsed_visibility)


__all__ = [
    "MCP_APP_ANNOTATION_KEY",
    "MCP_INTEGRATION_ANNOTATION_KEY",
    "MCP_TOOL_APP_VISIBILITY",
    "MCP_TOOL_MODEL_VISIBILITY",
    "McpAppMetadata",
    "McpIntegrationMetadata",
    "McpToolUiMetadata",
    "mcp_app_metadata_from_tool",
    "mcp_app_running_annotations",
    "mcp_integration_connector_id",
    "mcp_integration_running_annotations",
    "merge_mcp_app_route_annotations",
    "parse_mcp_tool_hints",
    "parse_mcp_tool_ui_metadata",
    "with_mcp_app_completed_tool_result",
]
