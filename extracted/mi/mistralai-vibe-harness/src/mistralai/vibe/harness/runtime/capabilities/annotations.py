"""Capability-owned annotation policies for public tool history."""

from collections.abc import Mapping
from typing import Final, Literal

from pydantic import JsonValue

from .mcp_annotations import (
    McpAppToolResultSource,
    merge_mcp_app_route_annotations,
    with_mcp_app_completed_tool_result,
)

# Set to `true` on a tool result's history entry when a replacement implementation, such as a
# test double, produced the result, so a reader can tell it from a real one. Only the Runtime sets
# it, from the result's typed `mocked` field.
MOCKED_TOOL_ANNOTATION_KEY: Final[Literal["mocked"]] = "mocked"


def merge_tool_execution_annotations(
    route_annotations: Mapping[str, JsonValue],
    execution_annotations: Mapping[str, JsonValue],
) -> dict[str, JsonValue]:
    return merge_mcp_app_route_annotations(route_annotations, execution_annotations)


def complete_tool_result_annotations(
    annotations: Mapping[str, JsonValue],
    result: McpAppToolResultSource,
) -> dict[str, JsonValue]:
    return with_mcp_app_completed_tool_result(annotations, result)


def tool_result_annotations(
    annotations: Mapping[str, JsonValue], *, mocked: bool
) -> dict[str, JsonValue]:
    """A result's annotations for its history entry, with the marker only the Runtime sets.

    A server's ``_meta`` and a tool's own metadata also reach the annotations, so a marker found
    there is dropped: only a result whose ``mocked`` field says so is marked.
    """
    kept = {key: value for key, value in annotations.items() if key != MOCKED_TOOL_ANNOTATION_KEY}
    return {**kept, MOCKED_TOOL_ANNOTATION_KEY: True} if mocked else kept


def is_mocked_tool_result(annotations: Mapping[str, JsonValue]) -> bool:
    """Whether a replacement implementation, not the tool itself, produced this result."""
    return annotations.get(MOCKED_TOOL_ANNOTATION_KEY) is True


__all__ = [
    "MOCKED_TOOL_ANNOTATION_KEY",
    "complete_tool_result_annotations",
    "is_mocked_tool_result",
    "merge_tool_execution_annotations",
    "tool_result_annotations",
]
