"""Translate MCP ``CallToolResult`` objects and MCP content blocks into Runtime content.

An MCP host's result, and a tool or a client tool answer that returns MCP types, go through
this translation, so images, resources, block annotations, ``_meta`` and ``isError`` content
survive.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Literal, cast

from pydantic import BaseModel, JsonValue, TypeAdapter

from ...core import protocol as core_protocol
from ..content import (
    DEFAULT_TOOL_ERROR_MESSAGE,
    is_model_visible,
    is_runtime_meta_key,
    to_model_json_text,
    tool_error_message,
)
from ..logging import get_logger

if TYPE_CHECKING:
    from mcp import types as mcp_types

TOOL_CONTENT_REPLACED_EVENT = "harness.tool_content_replaced"

type ReplacedContentKind = Literal["image", "binary_resource", "audio"]

_JSON_VALUE_ADAPTER: TypeAdapter[JsonValue] = TypeAdapter(JsonValue)
_logger = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class McpResultParts:
    """The parts of one MCP tool result in Runtime form."""

    content: list[core_protocol.ContentBlock] = field(default_factory=list)
    structured_content: JsonValue = None
    has_structured_content: bool = False
    is_error: bool = False
    meta: dict[str, JsonValue] | None = None
    error_message: str = DEFAULT_TOOL_ERROR_MESSAGE


def from_mcp_result(result: "mcp_types.CallToolResult") -> McpResultParts:
    """Translate an MCP tool result block for block, as the server sent it.

    The model sees the server's content. The structured value is the server's
    ``structuredContent``, and only when the server sent one. A result with only
    ``structuredContent`` gets one text block holding its compact JSON.
    """

    payload = _wire(result)
    content: list[core_protocol.ContentBlock] = [
        _from_wire_block(block) for block in _wire_objects(payload.get("content"))
    ]
    structured: JsonValue = None
    has_structured = False
    if payload.get("structuredContent") is not None:
        structured = _JSON_VALUE_ADAPTER.validate_python(payload["structuredContent"])
        has_structured = True
        if not content:
            # MCP: a server SHOULD also send the JSON as text. When it does not, the model
            # reads the structured content the way a text result would carry it.
            content = [core_protocol.TextContentBlock(text=to_model_json_text(structured))]
    return McpResultParts(
        content=content,
        structured_content=structured,
        has_structured_content=has_structured,
        is_error=payload.get("isError") is True,
        meta=_json_object(payload.get("_meta")),
        error_message=tool_error_message(content),
    )


def unreadable_content_note(what: str, why: str) -> str:
    """The note the model reads in place of content it cannot get, such as ``an image``.

    It says no new call can show the content either: without that, models call the tool
    again for the content, up to their iteration limit.
    """

    return (
        f"[The tool returned {what}, which {why}; a new call cannot show it to you either, "
        "so answer with what you have.]"
    )


def log_replaced_content(kind: ReplacedContentKind, blocks: int) -> None:
    """Log the blocks of one tool result that a host replaced with a note the model reads.

    The lines show how often models meet content a host cannot pass on, and which tools send
    it. The ids on the line come from the caller's bound log context: the Workflow host binds
    the tool, Turn and Action ids around each call; on other hosts the MCP capability adapter
    binds the tool and the Session's Action scheduler the Turn and Action ids.
    """

    if blocks:
        _logger.info(TOOL_CONTENT_REPLACED_EVENT, kind=kind, blocks=blocks)


def with_structured_content_from_text(parts: McpResultParts) -> McpResultParts:
    """Give a text-only result without structured content the structured value of its text.

    The value is the joined text the model sees, parsed as JSON when it is JSON. Text for the
    user alone is left out of it, since code the model writes reads the structured value.
    """

    if parts.has_structured_content or not parts.content:
        return parts
    if not all(isinstance(block, core_protocol.TextContentBlock) for block in parts.content):
        return parts
    visible_texts = [
        block.text
        for block in parts.content
        if isinstance(block, core_protocol.TextContentBlock) and is_model_visible(block)
    ]
    if not visible_texts:
        return parts
    return replace(
        parts,
        structured_content=_structured_content_from_text("\n".join(visible_texts)),
        has_structured_content=True,
    )


def from_mcp_content(
    blocks: Sequence["mcp_types.ContentBlock"],
) -> list[core_protocol.ContentBlock]:
    return [from_mcp_content_block(block) for block in blocks]


def from_mcp_content_block(block: "mcp_types.ContentBlock") -> core_protocol.ContentBlock:
    return _from_wire_block(_wire(block))


def _wire(model: BaseModel) -> dict[str, object]:
    # The wire (camelCase) names are the field names in MCP 1 and the aliases in MCP 2, so one
    # path reads both. Extra fields, such as an icon `theme` MCP 1 does not declare, are kept.
    return model.model_dump(mode="json", by_alias=True, exclude_none=True)


def _from_wire_block(block: Mapping[str, object]) -> core_protocol.ContentBlock:
    annotations = _annotations(block.get("annotations"))
    meta = _json_object(block.get("_meta"))
    match block.get("type"):
        case "text":
            return core_protocol.TextContentBlock(
                text=_text(block, "text"), annotations=annotations, _meta=meta
            )
        case "image":
            return core_protocol.ImageContentBlock(
                data=_text(block, "data"),
                mime_type=_text(block, "mimeType"),
                annotations=annotations,
                _meta=meta,
            )
        case "audio":
            # As for Session content: no completion provider takes audio, so a Turn holding it
            # would fail.
            raise ValueError("no completion provider takes audio")
        case "resource_link":
            return core_protocol.ResourceLinkContentBlock(
                uri=_text(block, "uri"),
                name=_text(block, "name"),
                title=_optional_text(block, "title"),
                description=_optional_text(block, "description"),
                mime_type=_optional_text(block, "mimeType"),
                size=_optional_int(block, "size"),
                icons=[_icon(icon) for icon in _wire_objects(block.get("icons"))],
                annotations=annotations,
                _meta=meta,
            )
        case "resource":
            resource = block.get("resource")
            if not isinstance(resource, Mapping):
                raise ValueError("MCP embedded resource has no resource")
            return core_protocol.EmbeddedResourceContentBlock(
                resource=_resource(cast("Mapping[str, object]", resource)),
                annotations=annotations,
                _meta=meta,
            )
        case other:
            raise ValueError(f"unsupported MCP content block type: {other!r}")


def _icon(icon: Mapping[str, object]) -> core_protocol.ContentIcon:
    theme = icon.get("theme")
    sizes = icon.get("sizes")
    return core_protocol.ContentIcon(
        src=_text(icon, "src"),
        mime_type=_optional_text(icon, "mimeType"),
        sizes=[size for size in sizes if isinstance(size, str)] if isinstance(sizes, list) else [],
        theme=theme if theme in ("light", "dark") else None,
    )


def _resource(resource: Mapping[str, object]) -> core_protocol.ResourceContents:
    meta = _json_object(resource.get("_meta"))
    uri = _text(resource, "uri")
    mime_type = _optional_text(resource, "mimeType")
    if "blob" in resource:
        return core_protocol.BlobResourceContents(
            uri=uri, mime_type=mime_type, blob=_text(resource, "blob"), _meta=meta
        )
    return core_protocol.TextResourceContents(
        uri=uri, mime_type=mime_type, text=_text(resource, "text"), _meta=meta
    )


def _annotations(annotations: object) -> core_protocol.ContentAnnotations | None:
    if not isinstance(annotations, Mapping):
        return None
    audience = annotations.get("audience")
    priority = annotations.get("priority")
    return core_protocol.ContentAnnotations(
        audience=list(audience) if isinstance(audience, list) else [],
        priority=priority if isinstance(priority, int | float) else None,
        last_modified=_optional_text(annotations, "lastModified"),
    )


def _wire_objects(value: object) -> list[Mapping[str, object]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, Mapping)]


def _text(values: Mapping[str, object], key: str) -> str:
    value = values.get(key)
    if not isinstance(value, str):
        raise ValueError(f"MCP content field {key!r} is not a string")
    return value


def _optional_text(values: Mapping[str, object], key: str) -> str | None:
    value = values.get(key)
    return value if isinstance(value, str) else None


def _optional_int(values: Mapping[str, object], key: str) -> int | None:
    value = values.get(key)
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _json_object(value: object) -> dict[str, JsonValue] | None:
    """An MCP ``_meta`` without the Runtime's own keys: a server cannot set them."""
    if not isinstance(value, Mapping):
        return None
    meta = {
        str(key): _JSON_VALUE_ADAPTER.validate_python(item)
        for key, item in value.items()
        if not is_runtime_meta_key(str(key))
    }
    return meta or None


def _structured_content_from_text(text: str) -> JsonValue:
    try:
        return _JSON_VALUE_ADAPTER.validate_python(json.loads(text))
    except json.JSONDecodeError:
        return text


__all__ = [
    "TOOL_CONTENT_REPLACED_EVENT",
    "McpResultParts",
    "ReplacedContentKind",
    "from_mcp_content",
    "from_mcp_content_block",
    "from_mcp_result",
    "log_replaced_content",
    "unreadable_content_note",
    "with_structured_content_from_text",
]
