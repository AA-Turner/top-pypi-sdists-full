from __future__ import annotations

import copy
import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Callable, Literal, TypedDict, Union

from bitfab.serialize import to_json_safe
from bitfab.trace_metadata import caller_trace_metadata, record_caller_trace_metadata

RECORDED_OR_PLACEHOLDER: Literal["recorded-or-placeholder"] = "recorded-or-placeholder"

RECORDED_OR_LIVE: Literal["recorded-or-live"] = "recorded-or-live"

RECORDED_OR_FAIL: Literal["recorded-or-fail"] = "recorded-or-fail"

NEXT_RECORDED: Literal["next-recorded"] = "next-recorded"


class ToolPlaceholder(TypedDict):
    """The result a mocked tool returns in a scenario run when no recorded call has the
    same arguments. It must be JSON."""

    placeholder: Any


ToolFallback = Union[
    Literal["recorded-or-fail", "next-recorded", "recorded-or-placeholder"],
    ToolPlaceholder,
]

MockToolsOnReplay = Union[
    bool,
    list[str],
    tuple[str, ...],
    Literal["recorded-or-placeholder", "recorded-or-live"],
    Mapping[str, ToolFallback],
]


@dataclass(frozen=True)
class ToolFallbacks:
    by_name: dict[str, ToolFallback]
    mocks_every_tool: bool = False


MockTools = Union[
    bool,
    list[str],
    tuple[str, ...],
    Literal["recorded-or-placeholder", "recorded-or-live"],
    ToolFallbacks,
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

NEXT_RECORDED_TOOLS_KEY = "bitfab.next_recorded_tools"

NEXT_RECORDED_SPAN_KEY = "bitfab.next_recorded"


def is_tool_placeholder(fallback: Any) -> bool:
    return isinstance(fallback, Mapping) and list(fallback) == ["placeholder"]


def checked_mock_tools(setting: MockToolsOnReplay) -> MockTools:
    if not isinstance(setting, Mapping):
        return setting
    for name, fallback in setting.items():
        if not isinstance(name, str):
            raise ValueError(
                f"mock_tools_on_replay is keyed by tool name (got {name!r})."
            )
        if is_tool_placeholder(fallback):
            try:
                json.dumps(fallback["placeholder"])  # type: ignore[index]
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f'The mock_tools_on_replay placeholder for "{name}" must be '
                    f"JSON: {error}"
                ) from error
            continue
        if isinstance(fallback, str) and fallback in (
            RECORDED_OR_FAIL,
            NEXT_RECORDED,
            RECORDED_OR_PLACEHOLDER,
        ):
            continue
        raise ValueError(
            f'mock_tools_on_replay["{name}"] must be "{RECORDED_OR_FAIL}", '
            f'"{NEXT_RECORDED}", "{RECORDED_OR_PLACEHOLDER}", or '
            f'{{"placeholder": <result>}} (got {fallback!r}). A tool left out of '
            "the mapping runs live."
        )
    return ToolFallbacks(copy.deepcopy(dict(setting)))


def fallback_for_tool(setting: MockTools, name: str) -> ToolFallback | None:
    return setting.by_name.get(name) if isinstance(setting, ToolFallbacks) else None


def mocks_tool(setting: MockTools, name: str) -> bool:
    if isinstance(setting, ToolFallbacks):
        return setting.mocks_every_tool or name in setting.by_name
    if isinstance(setting, (list, tuple)):
        return name in setting
    return setting is True or setting in (RECORDED_OR_PLACEHOLDER, RECORDED_OR_LIVE)


def runs_when_unrecorded(setting: MockTools, mock_strategy: str | None) -> bool:
    return setting == RECORDED_OR_LIVE and mock_strategy == "marked"


def fails_when_unrecorded(
    setting: MockTools, name: str, mock_strategy: str | None
) -> bool:
    return placeholder_when_unrecorded(
        setting, name
    ) is None and not runs_when_unrecorded(setting, mock_strategy)


def placeholder_when_unrecorded(
    setting: MockTools, name: str
) -> Callable[[], Any] | None:
    fallback = fallback_for_tool(setting, name)
    if is_tool_placeholder(fallback):
        return lambda: copy.deepcopy(fallback["placeholder"])  # type: ignore[index]
    if RECORDED_OR_PLACEHOLDER in (setting, fallback):
        return lambda: PLACEHOLDER_TOOL_RESULT
    return None


def placeholder_text_when_unrecorded(
    setting: MockTools, name: str
) -> Callable[[], str] | None:
    placeholder = placeholder_when_unrecorded(setting, name)
    if placeholder is None:
        return None
    result = placeholder()
    text = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
    return lambda: text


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
