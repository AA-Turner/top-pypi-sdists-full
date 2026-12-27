from __future__ import annotations

import json
from typing import Any, Callable, Literal, Union

from bitfab.serialize import to_json_safe
from bitfab.trace_metadata import caller_trace_metadata, record_caller_trace_metadata

RECORDED_OR_PLACEHOLDER: Literal["recorded-or-placeholder"] = "recorded-or-placeholder"

RECORDED_OR_LIVE: Literal["recorded-or-live"] = "recorded-or-live"

MockToolsOnReplay = Union[
    bool,
    list[str],
    tuple[str, ...],
    Literal["recorded-or-placeholder", "recorded-or-live"],
]

PLACEHOLDER_TOOL_RESULT = json.dumps(
    {"status": "ok", "mocked": True}, separators=(",", ":")
)

MAX_ARGUMENTS_SHOWN = 1000
MAX_RECORDED_CALLS_SHOWN = 10

UNRECORDED_TOOLS_KEY = "bitfab.unrecorded_tools"

PLACEHOLDER_SPAN_KEY = "bitfab.placeholder"

LIVE_TOOLS_KEY = "bitfab.live_tools"

LIVE_TOOL_SPAN_KEY = "bitfab.live_tool"


def mocks_tool(setting: MockToolsOnReplay, name: str) -> bool:
    if isinstance(setting, (list, tuple)):
        return name in setting
    return setting is True or setting in (RECORDED_OR_PLACEHOLDER, RECORDED_OR_LIVE)


def runs_when_unrecorded(setting: MockToolsOnReplay, mock_strategy: str | None) -> bool:
    return setting == RECORDED_OR_LIVE and mock_strategy == "marked"


def fails_when_unrecorded(
    setting: MockToolsOnReplay, mock_strategy: str | None
) -> bool:
    return setting != RECORDED_OR_PLACEHOLDER and not runs_when_unrecorded(
        setting, mock_strategy
    )


def placeholder_when_unrecorded(
    setting: MockToolsOnReplay,
) -> Callable[[], str] | None:
    if setting == RECORDED_OR_PLACEHOLDER:
        return lambda: PLACEHOLDER_TOOL_RESULT
    return None


def shown_arguments(arguments: Any) -> str:
    return _shortened(
        json.dumps(to_json_safe(arguments), ensure_ascii=False, default=str)
    )


def _shortened(text: str) -> str:
    if len(text) <= MAX_ARGUMENTS_SHOWN:
        return text
    return f"{text[:MAX_ARGUMENTS_SHOWN]}..."


def recorded_calls_description(recorded: list[str] | None) -> str:
    if recorded is None:
        return "No recorded call of this tool is left to answer it."
    if not recorded:
        return "The recording has no call of this tool to match."
    distinct = list(dict.fromkeys(recorded))
    shown = ", ".join(_shortened(text) for text in distinct[:MAX_RECORDED_CALLS_SHOWN])
    hidden = len(distinct) - MAX_RECORDED_CALLS_SHOWN
    more = f", and {hidden} more" if hidden > 0 else ""
    return f"The recorded calls of this tool had the arguments {shown}{more}."


def no_recorded_result(
    framework: str,
    tool_name: str,
    call_number: int,
    arguments: Any,
    recorded: list[str] | None,
) -> str:
    return (
        f'No recorded {framework} tool result for "{tool_name}" at call '
        f"{call_number} with the arguments {shown_arguments(arguments)}. "
        f"{recorded_calls_description(recorded)} The live tool was not run."
    )


def with_tool_name(names: str | None, name: str) -> str:
    return ", ".join(sorted({*(names.split(", ") if names else []), name}))


def record_tool_name(trace_id: str, key: str, name: str) -> None:
    existing = (caller_trace_metadata(trace_id) or {}).get(key)
    record_caller_trace_metadata(
        trace_id,
        {key: with_tool_name(existing if isinstance(existing, str) else None, name)},
    )
