from __future__ import annotations

import json
from typing import Callable, Literal, Union

from bitfab.trace_metadata import caller_trace_metadata, record_caller_trace_metadata

RECORDED_OR_PLACEHOLDER: Literal["recorded-or-placeholder"] = "recorded-or-placeholder"

MockToolsOnReplay = Union[
    bool, list[str], tuple[str, ...], Literal["recorded-or-placeholder"]
]

PLACEHOLDER_TOOL_RESULT = json.dumps(
    {"status": "ok", "mocked": True}, separators=(",", ":")
)

UNRECORDED_TOOLS_KEY = "bitfab.unrecorded_tools"

PLACEHOLDER_SPAN_KEY = "bitfab.placeholder"


def mocks_tool(setting: MockToolsOnReplay, name: str) -> bool:
    if isinstance(setting, (list, tuple)):
        return name in setting
    return setting is True or setting == RECORDED_OR_PLACEHOLDER


def placeholder_when_unrecorded(
    setting: MockToolsOnReplay,
) -> Callable[[], str] | None:
    if setting == RECORDED_OR_PLACEHOLDER:
        return lambda: PLACEHOLDER_TOOL_RESULT
    return None


def with_unrecorded_tool(names: str | None, name: str) -> str:
    return ", ".join(sorted({*(names.split(", ") if names else []), name}))


def record_unrecorded_tool(trace_id: str, name: str) -> None:
    existing = (caller_trace_metadata(trace_id) or {}).get(UNRECORDED_TOOLS_KEY)
    record_caller_trace_metadata(
        trace_id,
        {
            UNRECORDED_TOOLS_KEY: with_unrecorded_tool(
                existing if isinstance(existing, str) else None, name
            )
        },
    )
