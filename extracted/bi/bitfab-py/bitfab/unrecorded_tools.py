from __future__ import annotations

import json
from typing import Any, Callable, Literal, Union

from bitfab.serialize import to_json_safe
from bitfab.trace_metadata import caller_trace_metadata, record_caller_trace_metadata

RECORDED_OR_PLACEHOLDER: Literal["recorded-or-placeholder"] = "recorded-or-placeholder"

MockToolsOnReplay = Union[
    bool, list[str], tuple[str, ...], Literal["recorded-or-placeholder"]
]

PLACEHOLDER_TOOL_RESULT = json.dumps(
    {"status": "ok", "mocked": True}, separators=(",", ":")
)

MAX_ARGUMENTS_SHOWN = 1000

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


def shown_arguments(arguments: Any) -> str:
    text = json.dumps(to_json_safe(arguments), ensure_ascii=False, default=str)
    if len(text) <= MAX_ARGUMENTS_SHOWN:
        return text
    return f"{text[:MAX_ARGUMENTS_SHOWN]}..."


def no_recorded_result(
    framework: str, tool_name: str, call_number: int, arguments: Any
) -> str:
    return (
        f'No recorded {framework} tool result for "{tool_name}" at call '
        f"{call_number} with the arguments {shown_arguments(arguments)}: they were "
        "never recorded, and no other recorded answer is left. The live tool was "
        "not run."
    )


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
