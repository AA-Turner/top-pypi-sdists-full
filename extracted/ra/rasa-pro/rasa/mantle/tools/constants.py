"""Shared constants for builder-defined ``@tool`` functions."""

from __future__ import annotations

TOOL_CONTEXT_PARAMETER = "context"

# Names omitted from the LLM tool schema. The runtime injects only
# TOOL_CONTEXT_PARAMETER; the other names are excluded and not passed in.
SCHEMA_EXCLUDED_TOOL_PARAMETERS = frozenset({TOOL_CONTEXT_PARAMETER, "tracker_handle"})
