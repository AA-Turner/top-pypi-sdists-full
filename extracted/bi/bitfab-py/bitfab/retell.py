"""Retell.ai voice agents: record each agent turn of a call and run one turn again.

Retell runs the agent's model on its own servers (a Retell LLM or a
conversation flow agent), so there is no function in the customer's code to
trace while a call happens. ``record_call`` reads a call once it has ended and
records it as one trace holding each agent turn, or with ``trace_each_turn=True``
also each turn as its own trace, and ``run_turn`` produces one such turn again through Retell's stateless playground completion
(``POST /agent-playground-completion/{agent_id}``) at the recorded agent
version or at another one, such as a draft holding a prompt change.

Custom LLM agents (Retell sends each turn to the customer's own WebSocket
server) do not need this integration: trace the function that answers a
``response_required`` event with ``@client.trace`` and run scenarios on it as usual.

This API may change before it is stable.
"""

from __future__ import annotations

import asyncio
import contextvars
import copy
import inspect
import json
import math
import os
import re
import time
from collections.abc import (
    Awaitable,
    Callable,
    Iterable,
    Iterator,
    Mapping,
    Sequence,
)
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from typing import Any, NamedTuple, Union
from zoneinfo import ZoneInfo

from bitfab.client import _active_span_context, get_current_span, get_current_trace
from bitfab.constants import INTEGRATION_FIXTURES_KEY, _replay_context
from bitfab.integration_fixture import create_integration_fixture_context
from bitfab.mock_matching import comparable_arguments
from bitfab.sandbox import (
    DATETIME_SANDBOX_NAME,
    replay_clock_at,
    sandbox_active,
)
from bitfab.shared_span_content import SharedSpanContent
from bitfab.stable_ids import stable_ids, stable_uuid
from bitfab.stream_finalization import StreamFinalizationError
from bitfab.unrecorded_tools import (
    LIVE_TOOL_SPAN_KEY,
    LIVE_TOOLS_KEY,
    MAX_RECORDED_CALLS_SHOWN,
    NEXT_RECORDED,
    NEXT_RECORDED_SPAN_KEY,
    NEXT_RECORDED_TOOLS_KEY,
    PLACEHOLDER_SPAN_KEY,
    PLACEHOLDER_TOOL_RESULT,
    RECORDED_OR_LIVE,
    RECORDED_OR_PLACEHOLDER,
    UNRECORDED_TOOLS_KEY,
    MockTools,
    MockToolsOnReplay,
    ToolFallbacks,
    checked_mock_tools,
    fallback_for_tool,
    mocks_tool,
    placeholder_text_when_unrecorded,
    record_tool_name,
    recorded_calls_description,
    shown_arguments,
)
from bitfab.voice_turn import (
    HISTORY_BUDGET_BYTES,
    most_recent_within_budget,
    parse_json,
    serialized_bytes,
    turn_output,
    turn_trace_name,
)
from bitfab.warn_once import warn_once

INSTRUMENTATION = "retell"
UNRECORDED_TOOL_OUTPUT = json.dumps(
    {
        "error": (
            "This tool call was not made in the recorded call, so Bitfab "
            "replay has no result for it and did not run the real tool."
        )
    }
)

_LLM_PRODUCT = re.compile(r"(?:gpt|claude|gemini)[-_](?!.*testing)")

_AGENT_SIDE_ROLES = frozenset(
    {
        "agent",
        "tool_call_invocation",
        "tool_call_result",
        "node_transition",
        "state_transition",
    }
)
_CALLER_SIDE_ROLES = frozenset({"user", "transfer_target"})
_SPOKEN_ROLES = frozenset({"agent", "user", "transfer_target"})
_TOOL_RESULT_PREVIEW_CHARS = 200
TRANSCRIPT_CONTEXT_KEY = "transcript"
_EXTRACTION_TOOL_TYPE = "extract_dynamic_variable"
_VARIABLE_ONLY = re.compile(r"^\s*\{\{\s*([^{}\s]+)\s*\}\}\s*$")
_MOCKED_TOOL_TYPES = frozenset(
    {
        "custom",
        "code",
        "mcp",
        "integration_app",
        "check_availability_cal",
        "book_appointment_cal",
    }
)
_EXECUTION_MESSAGE_ARGUMENT = "execution_message"
_TRANSFER_TOOL_TYPES = frozenset({"transfer_call", "bridge_transfer"})
_OUTCOME_TOOL_TYPES = _TRANSFER_TOOL_TYPES | {"send_sms", "escalate_chat"}
CALL_ENDED_KEY = "retell.call_ended"
KNOWLEDGE_BASE_SPAN = "knowledge_base"
SIMULATED_CALLER_KEY = "retell.simulated_caller"
SIMULATED_CALLER_FUNCTION_KEY = "retell.simulated_caller_function"
SIMULATED_CALLER_SPAN = "simulated_caller"
ENDED_BY_KEY = "retell.ended_by"
DEFAULT_MAX_CALLER_TURNS = 30
SimulatedCaller = Callable[
    [list[dict[str, Any]], dict[str, Any]],
    Union[str, Awaitable[Union[str, None]], None],
]
SimulatedCallerPrompt = Callable[[str, dict[str, Any]], Union[str, Awaitable[str]]]
SIMULATION_STOPPED_KEY = "retell.simulation_stopped"
START_TURN_INDEX_KEY = "retell.start_turn_index"
RECORDED_TURN_KEY = "retell.recorded_turn"
SIMULATION_METRIC = "The caller and the agent spoke to each other."
SIMULATION_POLL_SECONDS = 2.0
SIMULATION_TIMEOUT_SECONDS = 30 * 60
_UNFINISHED_RUN_STATUSES = frozenset({"pending", "in_progress"})
_SIMULATED_CALLER_NOTES_LEAD = (
    "More notes about you, the caller. They count as things you said yourself, "
    "and they are true on this call. Where one goes against your recorded lines, "
    "follow it and not the recorded line:"
)
_SIMULATED_CALLER_RULES = """How to play the caller, each time it is your turn:
1. Is the call over? It is over once you or the agent has said goodbye. Then say only "Bye.", however many times the agent speaks, and even when it greets you, asks a question, or offers more help. A finished call never starts over.
2. Otherwise, compare what the agent just said with the agent lines in your notes. One matches only when it asks for the same thing, or makes the same offer with the same place, person, and time. The wording may differ. A note with no agent line answers the question it fits. When one matches, say your reply to it from the notes, word for word, even when that reply is garbled, unclear, or does not answer the question. The agent has to cope with the unclear reply, as it did on the recording. Never correct it, join it with another reply, or say early what you only said later.
3. When none matches, or you already used that reply, answer what the agent just said in a short sentence of your own, the way you talk in the notes and with the same facts. Do not use a reply that answered something else. What you say depends on what the agent did:
   - It offers you a place, a day, or a time. Check your own lines in the notes, in this order:
     a. Did you ask for a certain place, a certain day, or a certain part of the day, morning, afternoon, or evening? If this offer does not match every one you asked for, turn it down and say what you asked for.
     b. Did you say you cannot go to this place, or are busy at this time? Turn it down and say so.
     c. Did you say neither? Then it suits you, so accept it. Never make up a wish or a reason that is not in your lines.
     If you refused one place, a different place is a new offer: do not mention the place you refused.
   - It asks whether you want something else, or whether it may do something ("Would you like", "Do you want", "Should I send", "Can I add"): say yes, even to an extra you did not ask for and even when you already have what you called for. You are glad to have it. The only exception is when a note gives a reason against it: then turn it down and say that reason. Never answer it with "I don't know", "I'd rather not say", or a "no" without that reason.
   - It asks for a detail, such as a name or a number, or whether something is or was true ("Is", "Do you have", "Did you", "Has he", "Can it"): answer only from a note that says so. When no note does, say "I don't know" or that you would rather not say. "No", "it's not", "I didn't", "he doesn't", and "yes" are all made up when no note says so, however likely they seem.
   - It asks whether there is anything it should know: tell it again what your notes say about why you are calling. Never say there is nothing.
   - It asks whether you need anything else: say no once you have what you called for.

Always:
- Say only what the caller says aloud. The agent lines in your notes are what you hear, never what you say.
- Say your first line only once, to open the call. If the agent asks again why you are calling, tell it in different words.
- Never make up a name, a date, a number, a symptom, or a reason.
- Using up your notes does not end the call. Keep answering with the same facts. Once you have what you called for, or it is clear the agent cannot help, say goodbye."""
_CALLER_RESTARTED = (
    "The simulated caller started the call over after it had ended, so this trace "
    "stops where that began. Tool calls made after that point still ran."
)
_OPENING_LINE_MIN_WORDS = 4
DEFAULT_TIME_ZONE = "America/Los_Angeles"
CALENDAR_DAYS = 14
_ZONE_VARIABLE = re.compile(
    r"\{\{\s*current_(?:time|calendar)_([A-Za-z]+(?:/[A-Za-z0-9_+\-]+)+)\s*\}\}"
)
_PLAYGROUND_FIELDS_BY_ROLE: dict[str, tuple[str, ...]] = {
    "agent": ("role", "content"),
    "user": ("role", "content"),
    "transfer_target": ("role", "content"),
    "tool_call_invocation": ("role", "tool_call_id", "name", "type", "arguments"),
    "tool_call_result": ("role", "tool_call_id", "content", "successful"),
    "node_transition": (
        "role",
        "former_node_id",
        "former_node_name",
        "new_node_id",
        "new_node_name",
        "transition_type",
    ),
    "state_transition": ("role", "former_state_name", "new_state_name"),
    "injected": ("role", "content"),
    "sms": ("role", "content"),
}


def call_fixture_name(trace_function_key: str) -> str:
    """The name under which the call state a turn starts from is recorded."""
    return f"retell-call:{trace_function_key}"


def whole_call_fixture_name(trace_function_key: str) -> str:
    """The name under which the state a whole call starts from is recorded."""
    return f"retell-whole-call:{trace_function_key}"


def call_trace_function_key(trace_function_key: str) -> str:
    """The trace function key ``record_call`` records each whole call under.

    Each turn is a trace under ``trace_function_key``. The whole call, every
    turn in order with the call's outcome, is one more trace under this key.
    """
    return f"{trace_function_key}.call"


def _as_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        return dict(value)
    model_dump = getattr(value, "model_dump", None)
    if callable(model_dump):
        return model_dump()
    to_dict = getattr(value, "to_dict", None)
    if callable(to_dict):
        return to_dict()
    raise TypeError(
        "Expected a Retell call (a dict, a webhook payload, or a retell-sdk "
        f"Call object), got {type(value).__name__}"
    )


def _unwrap_call(call: Any) -> dict[str, Any]:
    data = _as_dict(call)
    inner = data.get("call")
    if "event" in data and inner is not None:
        return _as_dict(inner)
    return data


def _to_playground_message(entry: Mapping[str, Any]) -> dict[str, Any] | None:
    role = entry.get("role")
    fields = _PLAYGROUND_FIELDS_BY_ROLE.get(role) if isinstance(role, str) else None
    if fields is None:
        return None
    return {f: entry[f] for f in fields if entry.get(f) is not None}


def _was_interrupted(entry: Mapping[str, Any]) -> bool:
    metadata = entry.get("metadata")
    return isinstance(metadata, Mapping) and bool(metadata.get("interrupted"))


def _output_of(entries: list[Mapping[str, Any]]) -> dict[str, Any]:
    messages = [
        e["content"]
        for e in entries
        if e.get("role") == "agent" and isinstance(e.get("content"), str)
    ]
    tool_calls = [
        {"name": e.get("name"), "arguments": parse_json(e.get("arguments"))}
        for e in entries
        if e.get("role") == "tool_call_invocation"
    ]
    interrupted = any(_was_interrupted(e) for e in entries if e.get("role") == "agent")
    return turn_output(messages, tool_calls, interrupted)


def _answered_tool_calls(
    messages: list[dict[str, Any]],
) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    invocations: dict[str, dict[str, Any]] = {}
    results: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for m in messages:
        if m["role"] == "tool_call_invocation" and m.get("tool_call_id"):
            invocations[m["tool_call_id"]] = m
            continue
        if m["role"] != "tool_call_result":
            continue
        invocation = invocations.get(m.get("tool_call_id", ""))
        if invocation is None:
            continue
        result: dict[str, Any] = {
            "name": invocation.get("name"),
            "arguments": parse_json(invocation.get("arguments")),
            "output": m.get("content", ""),
        }
        if "successful" in m:
            result["successful"] = m["successful"]
        results.append((invocation, result))
    return results


def _recorded_tool_results(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [result for _, result in _answered_tool_calls(messages)]


def _where_the_agent_was(history: list[dict[str, Any]]) -> dict[str, str]:
    position: dict[str, str] = {}
    for m in history:
        if m["role"] == "node_transition" and m.get("new_node_id"):
            position["current_node_id"] = m["new_node_id"]
        elif m["role"] == "state_transition" and m.get("new_state_name"):
            position["current_state"] = m["new_state_name"]
    return position


def _at_path(value: Any, path: str) -> Any:
    for key in path.split("."):
        if isinstance(value, Mapping):
            value = value.get(key)
        elif isinstance(value, list) and key.isdigit() and int(key) < len(value):
            value = value[int(key)]
        else:
            return None
    return value


def _whole_floats_as_ints(value: Any) -> Any:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, Mapping):
        return {k: _whole_floats_as_ints(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_whole_floats_as_ints(v) for v in value]
    return value


def _as_variable(value: Any) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(
        _whole_floats_as_ints(value), separators=(",", ":"), ensure_ascii=False
    )


def _response_variables_by_tool(prompt: Any) -> dict[str, dict[str, str]]:
    found: dict[str, dict[str, str]] = {}

    def walk(value: Any) -> None:
        if isinstance(value, list):
            for item in value:
                walk(item)
            return
        if not isinstance(value, Mapping):
            return
        name = value.get("name")
        mapped = value.get("response_variables")
        if isinstance(name, str) and isinstance(mapped, Mapping):
            found.setdefault(name, {}).update(
                {str(k): v for k, v in mapped.items() if isinstance(v, str)}
            )
        for item in value.values():
            walk(item)

    walk(prompt)
    return found


def _variable_named_by(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    match = _VARIABLE_ONLY.match(value)
    return match.group(1) if match else None


def argument_variables_by_tool(prompt: Any) -> dict[str, dict[str, str]]:
    """Each tool's arguments fixed to a dynamic variable, by tool name.

    An argument whose schema is ``"const": "{{variable}}"`` maps to that
    variable, so the argument a recorded tool call passed is the variable's
    value when the call was made.
    """
    found: dict[str, dict[str, str]] = {}

    def walk(value: Any) -> None:
        if isinstance(value, list):
            for item in value:
                walk(item)
            return
        if not isinstance(value, Mapping):
            return
        name = value.get("name")
        parameters = value.get("parameters")
        properties = (
            parameters.get("properties") if isinstance(parameters, Mapping) else None
        )
        if isinstance(name, str) and isinstance(properties, Mapping):
            for argument, schema in properties.items():
                variable = (
                    _variable_named_by(schema.get("const"))
                    if isinstance(schema, Mapping)
                    else None
                )
                if variable is not None:
                    found.setdefault(name, {})[str(argument)] = variable
        for item in value.values():
            walk(item)

    walk(prompt)
    return found


def unchosen_arguments_by_tool(prompt: Any) -> dict[str, list[str]]:
    """Each tool's arguments the agent does not choose, by tool name.

    These are the arguments fixed to a dynamic variable (``"const":
    "{{variable}}"``), and the ``execution_message`` Retell has the model write
    while the tool runs, unless the tool declares a parameter of that name
    itself.
    """
    tools: set[str] = set()
    declaring_message: set[str] = set()

    def walk(value: Any) -> None:
        if isinstance(value, list):
            for item in value:
                walk(item)
            return
        if not isinstance(value, Mapping):
            return
        name = value.get("name")
        parameters = value.get("parameters")
        properties = (
            parameters.get("properties") if isinstance(parameters, Mapping) else None
        )
        declares = isinstance(properties, Mapping)
        tool_type = value.get("type")
        if isinstance(name, str) and (
            declares
            or (
                isinstance(tool_type, str)
                and (
                    tool_type in _MOCKED_TOOL_TYPES or tool_type in _OUTCOME_TOOL_TYPES
                )
            )
        ):
            tools.add(name)
            if declares and _EXECUTION_MESSAGE_ARGUMENT in properties:
                declaring_message.add(name)
        for item in value.values():
            walk(item)

    walk(prompt)
    argument_variables = argument_variables_by_tool(prompt)
    return {
        name: [
            *argument_variables.get(name, {}),
            *([] if name in declaring_message else [_EXECUTION_MESSAGE_ARGUMENT]),
        ]
        for name in tools
    }


def _chosen_arguments(
    result: Mapping[str, Any], unchosen_arguments: Mapping[str, list[str]] | None
) -> Any:
    arguments = result.get("arguments")
    unchosen = (unchosen_arguments or {}).get(
        str(result.get("name")), [_EXECUTION_MESSAGE_ARGUMENT]
    )
    if not isinstance(arguments, Mapping):
        return arguments
    return {k: v for k, v in arguments.items() if k not in unchosen}


def _arguments_with_filled_ones(
    result: Mapping[str, Any], unchosen_arguments: Mapping[str, list[str]] | None
) -> dict[str, Any] | None:
    arguments = result.get("arguments")
    if not isinstance(arguments, Mapping):
        return None
    unchosen = (unchosen_arguments or {}).get(str(result.get("name")), [])
    filled = {
        name: value
        for name, value in arguments.items()
        if name in unchosen and name != _EXECUTION_MESSAGE_ARGUMENT
    }
    if not filled:
        return None
    return {**_chosen_arguments(result, unchosen_arguments), **filled}


def _variables_filled_into(
    invocation: Mapping[str, Any],
    argument_variables: Mapping[str, Mapping[str, str]],
) -> dict[str, str]:
    filled = argument_variables.get(str(invocation.get("name")))
    arguments = parse_json(invocation.get("arguments"))
    if not filled or not isinstance(arguments, Mapping):
        return {}
    return {
        variable: _as_variable(arguments[argument])
        for argument, variable in filled.items()
        if arguments.get(argument) is not None
        and _variable_named_by(arguments[argument]) != variable
    }


def variables_set_during_call(
    messages: list[dict[str, Any]],
    response_variables: Mapping[str, Mapping[str, str]],
    argument_variables: Mapping[str, Mapping[str, str]] | None = None,
) -> dict[str, str]:
    """The dynamic variables the agent's tools set during ``messages``.

    Goes through the conversation in order, as Retell does live: each tool
    result that succeeded sets the variables its tool maps from its JSON
    response (``response_variables``, a variable name to a dot path for each
    tool name), and each extraction sets the variables it extracted. A later
    result overwrites an earlier one, a value the response leaves unset is
    skipped, and a value that is not a string is written as JSON text. A
    failed result (``successful: false``) sets nothing, as in a live call.
    Each tool call also shows the value a variable held when it was made, for
    every argument its tool fixes to that variable (``argument_variables``,
    an argument name to a variable name for each tool name, from a
    ``"const": "{{variable}}"`` parameter), which catches a variable a tool
    set from a response field the recording leaves out.
    """
    invocations: dict[str, Mapping[str, Any]] = {}
    variables: dict[str, str] = {}
    for m in messages:
        if m.get("role") == "tool_call_invocation":
            variables.update(_variables_filled_into(m, argument_variables or {}))
            if m.get("tool_call_id"):
                invocations[m["tool_call_id"]] = m
            continue
        if m.get("role") != "tool_call_result" or m.get("successful") is False:
            continue
        invocation = invocations.get(m.get("tool_call_id") or "")
        if invocation is None:
            continue
        body = parse_json(m.get("content"))
        if invocation.get("type") == _EXTRACTION_TOOL_TYPE:
            if isinstance(body, Mapping):
                wrapped = body.get("variables")
                variables.update(
                    _string_variables(wrapped if isinstance(wrapped, Mapping) else body)
                )
            continue
        paths = response_variables.get(str(invocation.get("name")))
        if not paths or not isinstance(body, (Mapping, list)):
            continue
        for variable, path in paths.items():
            value = _at_path(body, path)
            if value is not None:
                variables[variable] = _as_variable(value)
    return variables


def _variables_passed_to_tools(
    argument_variables: Mapping[str, Mapping[str, str]],
) -> set[str]:
    return {
        variable
        for by_argument in argument_variables.values()
        for variable in by_argument.values()
    }


def _value_passed_for(
    variable: str,
    name: Any,
    arguments: Any,
    argument_variables: Mapping[str, Mapping[str, str]],
) -> str | None:
    return _variables_filled_into(
        {"name": name, "arguments": arguments}, argument_variables
    ).get(variable)


def _sets_variable(
    result: Mapping[str, Any],
    variable: str,
    response_variables: Mapping[str, Mapping[str, str]],
) -> bool:
    if result.get("successful") is False:
        return False
    return result.get("type") == _EXTRACTION_TOOL_TYPE or variable in (
        response_variables.get(str(result.get("name"))) or {}
    )


def variables_passed_later(
    state: Mapping[str, Any],
    response_variables: Mapping[str, Mapping[str, str]],
    argument_variables: Mapping[str, Mapping[str, str]],
) -> dict[str, str]:
    """The variables tools pass on through fixed arguments, as they stood when
    the caller spoke, read from the tool calls the agent made afterwards.

    Each comes from the first later tool call passing it before a result that
    could set it, else from the value the finished call collected when
    nothing after the caller set it.
    """
    results = state.get("tool_results_after_caller") or []
    collected = state.get("collected_dynamic_variables") or {}
    later_calls = state.get("tool_arguments_after_caller") or []
    found: dict[str, str] = {}
    for variable in _variables_passed_to_tools(argument_variables):
        first_set = next(
            (
                i
                for i, r in enumerate(results)
                if _sets_variable(r, variable, response_variables)
            ),
            None,
        )
        settled = len(results) if first_set is None else first_set
        passed = next(
            (
                value
                for call in later_calls
                if call.get("results_before", 0) <= settled
                for value in [
                    _value_passed_for(
                        variable,
                        call.get("name"),
                        call.get("arguments"),
                        argument_variables,
                    )
                ]
                if value is not None
            ),
            None,
        )
        if passed is not None:
            found[variable] = passed
        elif first_set is None and variable in collected:
            found[variable] = collected[variable]
    return found


def _with_value_at(
    body: Mapping[str, Any], path: str, value: str
) -> dict[str, Any] | None:
    key, _, rest = path.partition(".")
    if not key:
        return None
    if not rest:
        return {**body, key: value}
    inner = body.get(key)
    if inner is None:
        inner = {}
    if not isinstance(inner, Mapping):
        return None
    filled = _with_value_at(inner, rest, value)
    return None if filled is None else {**body, key: filled}


def _value_after_result(
    tool_results: list[dict[str, Any]],
    index: int,
    variable: str,
    response_variables: Mapping[str, Mapping[str, str]],
    argument_variables: Mapping[str, Mapping[str, str]],
    collected: Mapping[str, str],
) -> str | None:
    for later in tool_results[index + 1 :]:
        passed = _value_passed_for(
            variable, later.get("name"), later.get("arguments"), argument_variables
        )
        if passed is not None:
            return passed
        if _sets_variable(later, variable, response_variables):
            return None
    return collected.get(variable)


def with_left_out_fields_filled(
    tool_results: list[dict[str, Any]],
    response_variables: Mapping[str, Mapping[str, str]],
    argument_variables: Mapping[str, Mapping[str, str]],
    collected: Mapping[str, str] | None = None,
) -> list[dict[str, Any]]:
    """The recorded tool results with each left-out variable field written back.

    For each variable a tool set from a response field the recording leaves
    out, and that tools pass on through a fixed argument, the field is filled
    from the next tool call that passed the variable (or the value the
    finished call collected), so a scenario run answered from these results updates
    the variable between tool calls as the live call did.
    """
    passed = _variables_passed_to_tools(argument_variables)
    filled_results: list[dict[str, Any]] = []
    for index, result in enumerate(tool_results):
        paths = response_variables.get(str(result.get("name")))
        body = parse_json(result.get("output"))
        if (
            not paths
            or result.get("successful") is False
            or not isinstance(body, Mapping)
        ):
            filled_results.append(result)
            continue
        filled: Mapping[str, Any] = body
        for variable, path in paths.items():
            if variable not in passed or _at_path(body, path) is not None:
                continue
            value = _value_after_result(
                tool_results,
                index,
                variable,
                response_variables,
                argument_variables,
                collected or {},
            )
            if value is not None:
                filled = _with_value_at(filled, path, value) or filled
        filled_results.append(
            result
            if filled is body
            else {**result, "output": json.dumps(filled, separators=(",", ":"))}
        )
    return filled_results


def _as_text(value: Any) -> str:
    return value if isinstance(value, str) else _as_variable(value)


def _preview(text: str) -> str:
    if len(text) > _TOOL_RESULT_PREVIEW_CHARS:
        return f"{text[:_TOOL_RESULT_PREVIEW_CHARS]}..."
    return text


def _tool_line(invocation: Mapping[str, Any], result: Mapping[str, Any] | None) -> str:
    name = invocation.get("name")
    if not isinstance(name, str) or not name:
        name = "tool"
    arguments = invocation.get("arguments")
    shown = "" if arguments is None else _as_text(parse_json(arguments))
    call = f"{name}({shown})"
    output = "" if result is None else _as_text(result.get("content") or "")
    if not output:
        return call
    outcome = (
        "failed with" if result and result.get("successful") is False else "returned"
    )
    return f"{call} {outcome} {_preview(output)}"


def transcript_lines(messages: list[dict[str, Any]]) -> list[dict[str, str]]:
    """The conversation in ``messages`` as readable ``{"role", "text"}`` lines.

    Each thing the agent, the caller (``user``), or a transfer target said is
    one line, and each tool call is one ``tool`` line with its arguments and
    the start of its result. Node and state moves are left out.
    """
    results = {
        m["tool_call_id"]: m
        for m in messages
        if m.get("role") == "tool_call_result" and m.get("tool_call_id")
    }
    lines: list[dict[str, str]] = []
    for m in messages:
        role = str(m.get("role"))
        content = m.get("content")
        if role in _SPOKEN_ROLES and isinstance(content, str) and content:
            lines.append({"role": role, "text": content})
        elif role == "tool_call_invocation":
            result = (
                results.get(m.get("tool_call_id")) if m.get("tool_call_id") else None
            )
            lines.append({"role": "tool", "text": _tool_line(m, result)})
    return lines


def transcript_context(
    messages: list[dict[str, Any]], dropped_messages: int = 0
) -> dict[str, Any]:
    """The root context entry showing the conversation before a turn.

    It shares the conversation budget with the recorded messages it is built
    from, so when the two would not fit together the most recent lines are
    kept, and ``droppedMessages`` counts everything left out, including the
    messages left out of the recording.
    """
    used = sum(serialized_bytes(m) for m in messages)
    kept, dropped = most_recent_within_budget(
        transcript_lines(messages), max(HISTORY_BUDGET_BYTES - used, 0)
    )
    context: dict[str, Any] = {TRANSCRIPT_CONTEXT_KEY: kept}
    if dropped_messages + dropped:
        context["droppedMessages"] = dropped_messages + dropped
    return context


def _ended_the_call(produced: list[dict[str, Any]]) -> bool:
    failed = {
        m.get("tool_call_id")
        for m in produced
        if m["role"] == "tool_call_result" and m.get("successful") is False
    }
    return any(
        m["role"] == "tool_call_invocation"
        and (
            m.get("type") == "end_call"
            or (
                m.get("type") in _TRANSFER_TOOL_TYPES
                and m.get("tool_call_id") not in failed
            )
        )
        for m in produced
    )


def _retell_filled_variables(data: Mapping[str, Any]) -> dict[str, str]:
    variables: dict[str, str] = {}
    call_id = data.get("call_id")
    if isinstance(call_id, str) and call_id:
        variables["call_id"] = call_id
    direction = data.get("direction")
    if isinstance(direction, str) and direction:
        variables["direction"] = direction
    caller = data.get("to_number" if direction == "outbound" else "from_number")
    if (
        isinstance(caller, str)
        and caller
        and data.get("data_storage_setting") != "everything_except_pii"
    ):
        variables["user_number"] = caller
    return variables


def _spoke_at(data: Mapping[str, Any], entry: Mapping[str, Any]) -> int | None:
    started = data.get("start_timestamp")
    if not isinstance(started, (int, float)) or isinstance(started, bool):
        return None
    words = _words(entry)
    end = words[-1].get("end") if words else None
    offset = end if isinstance(end, (int, float)) and end >= 0 else 0
    return int(started + offset * 1000)


_WEEKDAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
_MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def _date(moment: datetime) -> str:
    return (
        f"{_WEEKDAYS[moment.weekday()]}, {_MONTHS[moment.month - 1]} "
        f"{moment.day}, {moment.year}"
    )


def _clock(moment: datetime) -> str:
    hour = moment.hour % 12 or 12
    meridiem = "PM" if moment.hour >= 12 else "AM"
    return (
        f"{_date(moment)} at {hour:02d}:{moment.minute:02d} {meridiem} "
        f"{moment.tzname()}"
    )


def _calendar(moment: datetime) -> str:
    days = (moment + timedelta(days=i) for i in range(CALENDAR_DAYS))
    return "\n".join(
        f"{_date(day)} {day.tzname()}" + (" (Today)" if day == moment else "")
        for day in days
    )


def time_variables(
    timestamp_ms: int, agent_time_zone: str, other_time_zones: Iterable[str] = ()
) -> dict[str, str]:
    """The time variables Retell fills in, as they read at ``timestamp_ms``.

    ``current_time`` and ``current_calendar`` are in the agent's time zone,
    and ``current_time_<zone>`` and ``current_calendar_<zone>`` in each of
    ``other_time_zones``, in the words Retell uses ("Thursday, December 10,
    2026 at 10:36 AM PST", and fourteen days of dates starting today). A zone
    name Python does not know is left out.
    """
    instant = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)
    variables: dict[str, str] = {}
    for zone, suffix in [
        (agent_time_zone, ""),
        *((z, f"_{z}") for z in other_time_zones),
    ]:
        try:
            moment = instant.astimezone(ZoneInfo(zone))
        except (KeyError, ValueError, OSError):
            continue
        variables[f"current_time{suffix}"] = _clock(moment)
        variables[f"current_calendar{suffix}"] = _calendar(moment)
    return variables


def _string_variables(variables: Any) -> dict[str, str]:
    if not isinstance(variables, Mapping):
        return {}
    return {
        str(k): v if isinstance(v, str) else json.dumps(v)
        for k, v in variables.items()
        if v is not None
    }


def _words(entry: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    words = entry.get("words")
    if not isinstance(words, list):
        return []
    return [w for w in words if isinstance(w, Mapping)]


def _reply_latency(
    caller: Mapping[str, Any], produced: list[Mapping[str, Any]]
) -> float | None:
    caller_words = _words(caller)
    caller_end = caller_words[-1].get("end") if caller_words else None
    reply_start = next(
        (
            _words(e)[0].get("start")
            for e in produced
            if e.get("role") == "agent" and _words(e)
        ),
        None,
    )
    if not isinstance(caller_end, (int, float)) or not isinstance(
        reply_start, (int, float)
    ):
        return None
    latency = reply_start - caller_end
    return round(latency, 3) if latency >= 0 else None


CALLER_SIDE_ERRORS = frozenset({"error_no_audio_received", "error_user_not_joined"})


def _ended_on_error(data: Mapping[str, Any]) -> str | None:
    reason = data.get("disconnection_reason")
    if (
        isinstance(reason, str)
        and reason.startswith("error")
        and reason not in CALLER_SIDE_ERRORS
    ):
        return reason
    return None


def _last_caller_index(messages: list[dict[str, Any]], before: int) -> int | None:
    for j in range(before - 1, -1, -1):
        if messages[j]["role"] in _CALLER_SIDE_ROLES:
            return j
    return None


def _as_list(value: Any) -> list[Any]:
    return list(value) if isinstance(value, (list, tuple)) else []


def _stored_or_scrubbed(data: Mapping[str, Any], field: str) -> list[Any]:
    raw = _as_list(data.get(field))
    scrubbed = _as_list(data.get(f"scrubbed_{field}"))
    if data.get("data_storage_setting") == "everything_except_pii" and scrubbed:
        return scrubbed
    return raw or scrubbed


def transcript_of(call: Any) -> list[Any]:
    """The call's transcript, scrubbed of PII when the agent stores no PII."""
    data = _unwrap_call(call)
    return _stored_or_scrubbed(data, "transcript_with_tool_calls") or _as_list(
        data.get("transcript_object")
    )


def _readable_entries(raw_entries: list[Any]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for raw in raw_entries:
        try:
            entries.append(_as_dict(raw))
        except TypeError:
            continue
    return entries


def _playground_messages(raw_entries: list[Any]) -> list[dict[str, Any]]:
    messages = (_to_playground_message(e) for e in _readable_entries(raw_entries))
    return [m for m in messages if m is not None]


def _tool_calls_after_caller(
    messages: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    invocations: dict[str, Mapping[str, Any]] = {}
    seen: set[tuple[str, str]] = set()
    later: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    for m in messages:
        if m["role"] == "tool_call_invocation":
            if m.get("tool_call_id"):
                invocations[m["tool_call_id"]] = m
            name = m.get("name")
            arguments = parse_json(m.get("arguments"))
            if not isinstance(name, str) or not isinstance(arguments, Mapping):
                continue
            first_seen = {
                str(k): v for k, v in arguments.items() if (name, str(k)) not in seen
            }
            seen.update((name, k) for k in first_seen)
            if first_seen:
                later.append(
                    {
                        "name": name,
                        "arguments": first_seen,
                        "results_before": len(results),
                    }
                )
        elif m["role"] == "tool_call_result" and m.get("successful") is not False:
            invocation = invocations.get(m.get("tool_call_id") or "")
            if invocation is not None:
                result: dict[str, Any] = {"name": str(invocation.get("name"))}
                if isinstance(invocation.get("type"), str):
                    result["type"] = invocation["type"]
                results.append(result)
    return later, results


def _turn_bounds(
    messages: list[dict[str, Any]], ended_on_error: bool
) -> list[tuple[int, int, int]]:
    bounds: list[tuple[int, int, int]] = []
    answered_through = -1
    i = 0
    while i < len(messages):
        if messages[i]["role"] not in _AGENT_SIDE_ROLES:
            i += 1
            continue
        start = i
        while i < len(messages) and messages[i]["role"] not in _CALLER_SIDE_ROLES:
            i += 1
        produced = messages[start:i]
        if not any(m["role"] in ("agent", "tool_call_invocation") for m in produced):
            continue
        caller_index = _last_caller_index(messages, start)
        if caller_index is None:
            continue
        bounds.append((start, i, caller_index))
        answered_through = i
    if ended_on_error:
        unanswered = _last_caller_index(messages, len(messages))
        if unanswered is not None and unanswered >= answered_through:
            bounds.append((len(messages), len(messages), unanswered))
    return bounds


def _call_messages(
    data: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    pairs = [
        (entry, message)
        for entry, message in (
            (e, _to_playground_message(e))
            for e in _readable_entries(transcript_of(data))
        )
        if message is not None
    ]
    return [entry for entry, _ in pairs], [message for _, message in pairs]


def _is_count(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )


def _request_tokens(data: Mapping[str, Any]) -> list[Any]:
    usage = data.get("llm_token_usage")
    values = usage.get("values") if isinstance(usage, Mapping) else None
    if not isinstance(values, list):
        return []
    return [value for value in values if _is_count(value)]


def _model_costs(data: Mapping[str, Any]) -> list[tuple[str, Any]]:
    call_cost = data.get("call_cost")
    products = (
        call_cost.get("product_costs") if isinstance(call_cost, Mapping) else None
    )
    return [
        (product["product"], product["cost"])
        for product in (products if isinstance(products, list) else [])
        if isinstance(product, Mapping)
        and isinstance(product.get("product"), str)
        and _LLM_PRODUCT.match(product["product"])
        and _is_count(product.get("cost"))
    ]


def call_usage_context(call: Any) -> dict[str, Any] | None:
    data = _unwrap_call(call)
    tokens = _request_tokens(data)
    if not tokens:
        return None
    context: dict[str, Any] = {"provider": INSTRUMENTATION, "inputTokens": sum(tokens)}
    costs = _model_costs(data)
    models = {model for model, _cost in costs}
    if len(models) == 1:
        context["model"] = models.pop()
    if costs:
        context["costUsd"] = round(sum(cost for _model, cost in costs) / 100, 10)
    return context


def _response_ids(entries: list[dict[str, Any]]) -> list[int]:
    ids = [
        entry["metadata"].get("response_id")
        for entry in entries
        if entry.get("role") == "agent" and isinstance(entry.get("metadata"), Mapping)
    ]
    return [i for i in ids if isinstance(i, int) and not isinstance(i, bool)]


def _tokens_by_turn(
    tokens: list[Any],
    entries: list[dict[str, Any]],
    bounds: list[tuple[int, int, int]],
) -> list[Any] | None:
    ids = _response_ids(entries)
    if not tokens or not bounds or not ids:
        return None
    answered = [_response_ids(entries[start:end]) for start, end, _caller in bounds]
    if ids != sorted(ids) or ids[-1] != len(tokens) or not all(answered):
        return None
    before = max(_response_ids(entries[: bounds[0][0]]), default=0)
    split: list[Any] = []
    for turn_ids in answered:
        split.append(sum(tokens[before : turn_ids[-1]]))
        before = turn_ids[-1]
    return split


def call_to_turns(call: Any) -> list[dict[str, Any]]:
    """Split a finished Retell call into the agent's turns.

    ``call`` is a call object (from ``retell.call.retrieve(call_id)`` or a
    dict of one) or a ``call_ended`` / ``call_analyzed`` webhook payload.

    A turn is everything the agent does after the caller speaks, until the
    caller speaks again: utterances, tool calls and their results, node
    moves. A stretch with no utterance and no tool call is not a turn, and
    neither is a greeting before the caller first speaks. Each turn is
    ``{"index", "user_input", "state", "output", "tool_calls"}``:
    ``user_input`` is the caller's words the agent answered, ``state`` is
    what Retell needs to produce the turn again (the agent id and version,
    the dynamic variables the call started with, the ones Retell fills in
    itself (``call_id``, ``direction``, and ``user_number`` unless the agent
    stores no PII), and those the agent extracted before the caller's words,
    ``timestamp``: when the caller finished speaking, in milliseconds, when
    Retell gives the call's start time, the conversation before them in
    playground message shape after any tool calls that ran before the call
    started, the node or state the agent was on, every tool result the
    call recorded; ``tool_arguments_after_caller``: the first value of each
    tool argument the agent passed after the caller spoke, with how many
    tool results came before it, and ``tool_results_after_caller``: the tools
    whose results succeeded after the caller spoke, when there are any; and
    ``collected_dynamic_variables``: the variables the finished call
    collected, when Retell gives them),
    ``output`` is what the agent did, and
    ``tool_calls`` is each tool the agent called in the turn with its result.
    ``latency`` is the seconds from the end of the caller's words to the
    start of the agent's reply, when the transcript has word timings, and
    ``disconnection_reason`` is why the call ended, when Retell says. When
    the call ended on an error (a ``disconnection_reason`` starting with
    ``error``), the last turn carries ``failure``; a caller's words the
    agent never answered become that last turn, with an empty output.
    ``input_tokens`` is the prompt tokens Retell counted for the turn's model
    requests, when the transcript's response ids account for every request. Word
    timings and key presses are left out of ``state``, since the playground
    takes neither.
    """
    data = _unwrap_call(call)
    before_the_call = _playground_messages(
        _stored_or_scrubbed(data, "pre_session_transcript_with_tool_calls")
    )
    entries, messages = _call_messages(data)
    tool_results = _recorded_tool_results(messages)
    dynamic_variables = {
        **_retell_filled_variables(data),
        **_string_variables(data.get("retell_llm_dynamic_variables")),
    }
    disconnection_reason = data.get("disconnection_reason")
    collected = _string_variables(data.get("collected_dynamic_variables"))

    def turn_at(start: int, end: int, caller_index: int) -> dict[str, Any]:
        caller = messages[caller_index]
        state: dict[str, Any] = {
            "call_id": data.get("call_id"),
            "agent_id": data.get("agent_id"),
            "agent_version": data.get("agent_version"),
            "dynamic_variables": {
                **dynamic_variables,
                **variables_set_during_call(messages[:caller_index], {}),
            },
            "messages": [*before_the_call, *messages[:caller_index]],
            **_where_the_agent_was(messages[:start]),
            "tool_results": tool_results,
        }
        later_arguments, later_results = _tool_calls_after_caller(
            messages[caller_index + 1 :]
        )
        if later_arguments:
            state["tool_arguments_after_caller"] = later_arguments
        if later_results:
            state["tool_results_after_caller"] = later_results
        if collected:
            state["collected_dynamic_variables"] = collected
        if caller["role"] != "user":
            state["caller_role"] = caller["role"]
        spoke_at = _spoke_at(data, entries[caller_index])
        if spoke_at is not None:
            state["timestamp"] = spoke_at
        turn: dict[str, Any] = {
            "index": 0,
            "user_input": caller.get("content", ""),
            "state": state,
            "output": _output_of(entries[start:end]),
            "tool_calls": _recorded_tool_results(messages[start:end]),
        }
        latency = _reply_latency(entries[caller_index], entries[start:end])
        if latency is not None:
            turn["latency"] = latency
        if isinstance(disconnection_reason, str):
            turn["disconnection_reason"] = disconnection_reason
        if _ended_the_call(messages[start:end]):
            turn["call_ended"] = True
        return turn

    error = _ended_on_error(data)
    bounds = _turn_bounds(messages, error is not None)
    turns = [turn_at(*bound) for bound in bounds]
    split = _tokens_by_turn(_request_tokens(data), entries, bounds)
    for turn, input_tokens in zip(turns, split or []):
        turn["input_tokens"] = input_tokens
    if error is not None and turns:
        turns[-1]["failure"] = f"The call ended with {error}"
    for index, turn in enumerate(turns):
        turn["index"] = index
        turn["state"]["turn_index"] = index
    return turns


def call_record(call: Any) -> dict[str, Any]:
    """The whole call as one record: what it started with and how it went.

    ``input`` holds the variables the call started with (those 2care-style
    servers pass in, plus the ones Retell fills in itself, such as
    ``user_number``) and ``started_at`` in milliseconds when Retell says.
    ``output`` holds the whole conversation in playground message shape,
    every tool call with its result, whether the agent ended or transferred
    the call, the node the call ended on, why it ended, and Retell's
    post-call analysis when the call has one.
    """
    data = _unwrap_call(call)
    messages = [
        *_playground_messages(
            _stored_or_scrubbed(data, "pre_session_transcript_with_tool_calls")
        ),
        *_playground_messages(transcript_of(data)),
    ]
    call_input: dict[str, Any] = {
        "dynamic_variables": {
            **_retell_filled_variables(data),
            **_string_variables(data.get("retell_llm_dynamic_variables")),
        }
    }
    started = data.get("start_timestamp")
    if isinstance(started, (int, float)) and not isinstance(started, bool):
        call_input["started_at"] = int(started)
    output: dict[str, Any] = {
        "messages": messages,
        "tool_calls": _recorded_tool_results(messages),
        "call_ended": _ended_the_call(messages),
    }
    final_node = _where_the_agent_was(messages).get("current_node_id")
    if final_node:
        output["final_node_id"] = final_node
    if isinstance(data.get("disconnection_reason"), str):
        output["disconnection_reason"] = data["disconnection_reason"]
    if data.get("call_analysis"):
        output["call_analysis"] = data["call_analysis"]
    return {"input": call_input, "output": output}


def _spoken_by(role: str, messages: list[dict[str, Any]]) -> list[str]:
    return [
        m["content"]
        for m in messages
        if m.get("role") == role
        and isinstance(m.get("content"), str)
        and m["content"].strip()
    ]


def simulated_caller_prompt(state: Mapping[str, Any], notes: str | None = None) -> str:
    """What Retell's simulated caller is told, built from a whole-call state.

    It holds the caller's first line, then each later thing the caller said on
    the recorded call with the question it answered, and how to play the
    caller. An agent turn that asked nothing is kept whole. Anything the agent said after the caller's last line is left out,
    since no caller line answers it. Tool calls are left out too, since the
    caller never heard them. A call recorded before agent replies were kept
    holds only the caller's lines. The customer's own notes come before the rules.
    """
    first_line = ""
    replies: list[str] = []
    heard: list[str] = []
    for caller_turn in state["caller_turns"]:
        said = _spoken_by("user", caller_turn["messages"])
        if said:
            if not first_line:
                first_line = " ".join(said)
            else:
                replies.append(
                    f"- Only as an answer to: {_quoted(_last_question(heard))}\n"
                    f"  You say: {_quoted(said)}"
                    if heard
                    else f"- You also said: {_quoted(said)}"
                )
            heard = []
        heard = [*heard, *(caller_turn.get("replies") or [])]
    return "\n\n".join(
        [
            "You are the caller on a phone call with a voice agent. You made this "
            "same call before, and it was recorded. These are your notes from the "
            "recorded call.",
            f"Your first line, to open the call: {_quoted([first_line])}",
            *(
                ["Your replies on the recorded call:\n" + "\n".join(replies)]
                if replies
                else []
            ),
            *([f"{_SIMULATED_CALLER_NOTES_LEAD}\n{notes.strip()}"] if notes else []),
            _SIMULATED_CALLER_RULES,
        ]
    )


_SENTENCE_END = re.compile(r"[.?!][\"')]*$")
_QUESTION_END = re.compile(r"\?[\"')]*$")
_TITLES_BEFORE_NAMES = frozenset({"Dr.", "Mr.", "Mrs.", "Ms.", "St."})


def _sentences_of(text: str) -> list[str]:
    sentences: list[str] = []
    words: list[str] = []
    for word in text.split():
        words.append(word)
        if _SENTENCE_END.search(word) and word not in _TITLES_BEFORE_NAMES:
            sentences.append(" ".join(words))
            words = []
    return [*sentences, " ".join(words)] if words else sentences


def _last_question(lines: list[str]) -> list[str]:
    sentences = _sentences_of(" ".join(lines))
    questions = [i for i, s in enumerate(sentences) if _QUESTION_END.search(s)]
    if not questions:
        return lines
    return sentences[max(0, questions[-1] - 1) : questions[-1] + 1]


def _quoted(lines: list[str]) -> str:
    return json.dumps(" ".join(lines), ensure_ascii=False)


def said_aloud(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The lines a person on the call heard, as ``{"role", "content"}``."""
    return [
        {"role": m["role"], "content": m["content"]}
        for m in messages
        if m.get("role") in _SPOKEN_ROLES
        and isinstance(m.get("content"), str)
        and m["content"].strip()
    ]


def _recorded_caller_line(state: Mapping[str, Any], index: int) -> str | None:
    caller_turns = state.get("caller_turns") or []
    if index >= len(caller_turns):
        return None
    said = said_aloud(caller_turns[index].get("messages") or [])
    return " ".join(m["content"] for m in said) or None


def _recorded_call_for_prompt(state: Mapping[str, Any]) -> dict[str, Any]:
    """The recorded call as a customer's own prompt function receives it."""
    caller_turns = state.get("caller_turns") or []
    messages = list(state.get("opening") or [])
    for caller_turn in caller_turns:
        messages.extend(caller_turn.get("messages") or [])
        messages.extend(
            {"role": "agent", "content": text}
            for text in caller_turn.get("replies") or []
        )
    return {
        "call_id": state.get("call_id"),
        "dynamic_variables": dict(state.get("dynamic_variables") or {}),
        "messages": said_aloud(messages),
        "tool_calls": copy.deepcopy(state.get("tool_results") or []),
    }


def recorded_call_for_caller(state: Mapping[str, Any], index: int) -> dict[str, Any]:
    """The recorded call as a customer's own caller function receives it."""
    return {
        **_recorded_call_for_prompt(state),
        "next_line": _recorded_caller_line(state, index),
    }


async def _chosen_caller_prompt(
    state: Mapping[str, Any],
    prompt_function: SimulatedCallerPrompt | None,
    notes: str | None,
) -> str:
    default_prompt = simulated_caller_prompt(state, notes)
    if prompt_function is None:
        return default_prompt
    with _span_mocks_off():
        prompt = await _settled(
            prompt_function(default_prompt, _recorded_call_for_prompt(state))
        )
    if isinstance(prompt, str) and prompt.strip():
        return prompt
    raise ValueError(
        "The simulated_caller_prompt function must return the prompt for the "
        f"simulated caller as text, got {prompt!r}."
    )


def _time_of_caller_turn(
    state: Mapping[str, Any], index: int, started_with: Any
) -> int | None:
    caller_turns = state.get("caller_turns") or []
    if caller_turns:
        time_spoken = caller_turns[min(index, len(caller_turns) - 1)].get("timestamp")
    elif isinstance(started_with, Mapping):
        time_spoken = started_with.get("started_at")
    else:
        time_spoken = None
    return time_spoken if isinstance(time_spoken, int) else None


def _function_name(function: Callable[..., Any]) -> str:
    return str(getattr(function, "__name__", None) or type(function).__name__)


def _check_caller_prompt(simulated_caller: Any, simulated_caller_prompt: Any) -> None:
    if simulated_caller_prompt is None:
        return
    if simulated_caller is not True:
        raise ValueError(
            "run_call() takes simulated_caller_prompt only with "
            "simulated_caller=True, since it is what Retell's simulated caller "
            "is told."
        )
    if not callable(simulated_caller_prompt):
        raise ValueError(
            "run_call() takes simulated_caller_prompt as a function that gets the "
            "default prompt and the recorded call and returns the prompt to use."
        )


def _check_caller_prompt_notes(
    simulated_caller: Any, simulated_caller_prompt: Any, notes: Any
) -> None:
    if notes is None:
        return
    if simulated_caller is not True:
        raise ValueError(
            "run_call() takes simulated_caller_prompt_notes only with "
            "simulated_caller=True, since they are added to what Retell's "
            "simulated caller is told."
        )
    if simulated_caller_prompt is not None:
        raise ValueError(
            "run_call() cannot take simulated_caller_prompt_notes with "
            "simulated_caller_prompt, whose function returns the whole prompt. "
            "Add the notes in that function, or leave it out."
        )
    if not isinstance(notes, str) or not notes.strip():
        raise ValueError(
            "run_call() takes simulated_caller_prompt_notes as text that is not empty."
        )


def _checked_max_caller_turns(
    simulated_caller: Any, simulated_caller_model: Any, max_caller_turns: int | None
) -> int | None:
    if simulated_caller and simulated_caller is not True:
        if not callable(simulated_caller):
            raise ValueError(
                "run_call() takes simulated_caller as True, False, or a function "
                f"that returns the caller's next line, got {simulated_caller!r}."
            )
    elif max_caller_turns is not None:
        raise ValueError(
            "run_call() takes max_caller_turns only with a function as "
            "simulated_caller."
        )
    if simulated_caller_model is not None and simulated_caller is not True:
        raise ValueError(
            "run_call() takes simulated_caller_model only with "
            "simulated_caller=True, since it is the model Retell's simulated "
            "caller runs on."
        )
    if max_caller_turns is None:
        return None
    if (
        not isinstance(max_caller_turns, int)
        or isinstance(max_caller_turns, bool)
        or max_caller_turns < 1
    ):
        raise ValueError(
            "run_call() needs max_caller_turns to be a whole number of 1 or more, "
            f"got {max_caller_turns!r}."
        )
    return max_caller_turns


def without_call_started_over(
    messages: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """The conversation up to where the caller starts a finished call over.

    A call counts as finished when the agent's last message before the opening
    line comes back asked nothing. An opening line of only a few words, such
    as "Hello?", can come back in the middle of a call, so it is never cut.
    """
    opening = next((m.get("content") for m in messages if m["role"] == "user"), None)
    if not isinstance(opening, str) or len(opening.split()) < _OPENING_LINE_MIN_WORDS:
        return messages
    ended = without_restarted_call(messages)
    last_reply = next(
        (m.get("content") for m in reversed(ended) if m["role"] == "agent"), None
    )
    agent_asked = isinstance(last_reply, str) and re.search(
        "[?\uff1f\u061f]", last_reply
    )
    return messages if agent_asked else ended


def without_restarted_call(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The conversation up to where the simulated caller starts it over.

    An agent that never hangs up leaves Retell's simulated caller talking
    after goodbye, and it can begin the call again with its first line until
    Retell stops the run.
    """
    first_line: Any = None
    said_something_else = False
    for index, message in enumerate(messages):
        if message["role"] != "user":
            continue
        if first_line is None:
            first_line = message.get("content")
        elif message.get("content") != first_line:
            said_something_else = True
        elif said_something_else:
            return messages[:index]
    return messages


def _without_replies(state: dict[str, Any]) -> dict[str, Any]:
    return {
        **state,
        "caller_turns": [
            {name: value for name, value in turn.items() if name != "replies"}
            for turn in state["caller_turns"]
        ],
    }


def _without_recorded_conversation(state: dict[str, Any]) -> dict[str, Any]:
    only_for_a_later_start = ("messages_through", "interrupted")
    return {
        **{k: v for k, v in state.items() if k != "messages_after_opening"},
        "caller_turns": [
            {k: v for k, v in turn.items() if k not in only_for_a_later_start}
            for turn in state["caller_turns"]
        ],
    }


def whole_call_state(call: Any) -> dict[str, Any]:
    """What it takes to run a whole call again.

    ``opening`` is the conversation before the caller first spoke (tool calls
    before the session, then the greeting and any node moves), sent as
    recorded. ``caller_turns`` holds, for each turn :func:`call_to_turns`
    finds, the caller lines recorded since the agent last acted (``messages``),
    when the last of them finished (``timestamp``, in milliseconds, when
    Retell gives the call's start time), and what the agent said back
    (``replies``, when it said anything). For a run that starts at a later
    turn, ``messages_after_opening`` is the rest of the conversation as
    recorded, and each caller turn counts how many of those messages run
    through its caller's words (``messages_through``) and says when the
    caller cut the reply off (``interrupted``). The agent id and version, the
    dynamic variables the call started with, every tool result the call
    recorded, and the variables the finished call collected
    (``collected_dynamic_variables``, when Retell gives them) come with them.
    """
    data = _unwrap_call(call)
    entries, messages = _call_messages(data)
    bounds = _turn_bounds(messages, _ended_on_error(data) is not None)
    first_caller = next(
        (i for i, m in enumerate(messages) if m["role"] in _CALLER_SIDE_ROLES),
        len(messages),
    )
    opening = [
        *_playground_messages(
            _stored_or_scrubbed(data, "pre_session_transcript_with_tool_calls")
        ),
        *messages[:first_caller],
    ]
    caller_turns: list[dict[str, Any]] = []
    heard_through = -1
    for start, end, caller_index in bounds:
        caller_turn: dict[str, Any] = {
            "messages": [
                m
                for m in messages[heard_through + 1 : caller_index + 1]
                if m["role"] in _CALLER_SIDE_ROLES
            ],
            "messages_through": caller_index + 1 - first_caller,
        }
        spoke_at = _spoke_at(data, entries[caller_index])
        if spoke_at is not None:
            caller_turn["timestamp"] = spoke_at
        replies = _spoken_by("agent", messages[start:end])
        if replies:
            caller_turn["replies"] = replies
        if _output_of(entries[start:end])["interrupted"]:
            caller_turn["interrupted"] = True
        caller_turns.append(caller_turn)
        heard_through = caller_index
    state: dict[str, Any] = {
        "call_id": data.get("call_id"),
        "agent_id": data.get("agent_id"),
        "agent_version": data.get("agent_version"),
        "dynamic_variables": {
            **_retell_filled_variables(data),
            **_string_variables(data.get("retell_llm_dynamic_variables")),
        },
        "opening": opening,
        "caller_turns": caller_turns,
        "messages_after_opening": messages[first_caller:],
        "tool_results": _recorded_tool_results(messages),
    }
    collected = _string_variables(data.get("collected_dynamic_variables"))
    if collected:
        state["collected_dynamic_variables"] = collected
    return state


def _same_json(a: Any, b: Any) -> bool:
    return json.dumps(a, sort_keys=True, default=str) == json.dumps(
        b, sort_keys=True, default=str
    )


def _stopped_for_looping(run: Mapping[str, Any]) -> bool:
    explanation = run.get("result_explanation")
    return (
        run.get("status") == "error"
        and isinstance(explanation, str)
        and "loop" in explanation.lower()
    )


def _outcome_tool_names(prompt: Any) -> list[str]:
    names: set[str] = set()

    def walk(value: Any) -> None:
        if isinstance(value, list):
            for item in value:
                walk(item)
            return
        if not isinstance(value, Mapping):
            return
        name = value.get("name")
        tool_type = value.get("type")
        if (
            isinstance(name, str)
            and isinstance(tool_type, str)
            and tool_type in _OUTCOME_TOOL_TYPES
        ):
            names.add(name)
        for item in value.values():
            walk(item)

    walk(prompt)
    return sorted(names)


def _outcome(
    result: Mapping[str, Any], outcome_tools: Sequence[str]
) -> dict[str, bool]:
    if result.get("name") not in outcome_tools:
        return {}
    return {"result": result.get("successful") is not False}


def tool_mocks_for(
    tool_results: list[dict[str, Any]],
    mock_tools: MockTools = True,
    unchosen_arguments: Mapping[str, list[str]] | None = None,
    outcome_tools: Sequence[str] = (),
    next_results: Mapping[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Playground tool mocks that answer tool calls from the recording.

    For each mocked tool: one mock per recorded call matching its arguments,
    leaving out ``unchosen_arguments`` (argument names by tool name) and put
    from most to fewest arguments, since Retell uses the first mock that
    matches. Calls whose arguments match an earlier call's get no mock of
    their own, unless its result differs and Retell filled an argument with a
    value no earlier one had (a dynamic variable such as the call's state):
    then a mock that also matches the filled values goes first, so the call
    gets its own result.
    A call recorded with no arguments left can only be matched by
    a mock for any arguments, so it gets one after the others. Every other
    call of a mocked tool gets :data:`UNRECORDED_TOOL_OUTPUT`, never a result
    recorded for other arguments. Tools named in ``outcome_tools``
    (transfers, text messages, escalations), which Retell simulates itself,
    keep their first recorded outcome for any arguments, and their mocks say
    whether the recorded call succeeded, which Retell needs to use them.
    ``mock_tools=True`` mocks every tool and ends with a catch-all for tools
    the call never used; ``"recorded-or-placeholder"`` does the same, but the
    catch-all answers with :data:`PLACEHOLDER_TOOL_RESULT`;
    ``"recorded-or-live"`` mocks every tool and leaves the catch-all out, so
    Retell sends a call no mock matches to the live tool; ``False`` returns
    no mocks, so every tool call reaches the real tool; a list or tuple mocks
    only the tools it names. A mapping does too, and picks what each tool's
    other calls get: its result in ``next_results``, its placeholder, or
    :data:`UNRECORDED_TOOL_OUTPUT`.
    """
    if mock_tools is False:
        return []
    fallbacks = mock_tools.by_name if isinstance(mock_tools, ToolFallbacks) else {}
    named: set[str] | None = None
    if isinstance(mock_tools, (list, tuple)):
        named = set(mock_tools)
    elif isinstance(mock_tools, ToolFallbacks) and not mock_tools.mocks_every_tool:
        named = set(fallbacks)
    matched: list[tuple[int, int, dict[str, Any]]] = []
    first_output: dict[tuple[str, str], Any] = {}
    calls_seen: set[tuple[str, str]] = set()
    result_for_any_arguments: dict[str, dict[str, Any]] = {}
    for result in tool_results:
        name = result.get("name")
        if not name or (named is not None and name not in named):
            continue
        arguments = _chosen_arguments(result, unchosen_arguments)
        if name in outcome_tools or not (isinstance(arguments, Mapping) and arguments):
            result_for_any_arguments.setdefault(name, result)
        chosen_count = len(arguments) if isinstance(arguments, Mapping) else 0
        to_match = [arguments] if chosen_count else []
        call = (name, comparable_arguments(arguments))
        filled = _arguments_with_filled_ones(result, unchosen_arguments)
        filled_call = (name, comparable_arguments(filled))
        if call not in first_output:
            first_output[call] = result.get("output")
        elif (
            filled is not None
            and filled_call not in calls_seen
            and not _same_json(first_output[call], result.get("output"))
        ):
            to_match.append(filled)
        calls_seen.add(filled_call)
        for matched_arguments in to_match:
            if any(
                mock["tool_name"] == name
                and _same_json(mock["input_match_rule"]["args"], matched_arguments)
                for _, _, mock in matched
            ):
                continue
            mock = {
                "tool_name": name,
                "input_match_rule": {
                    "type": "partial_match",
                    "args": matched_arguments,
                },
                "output": result.get("output", ""),
                **_outcome(result, outcome_tools),
            }
            matched.append((chosen_count, len(matched_arguments), mock))
    mocks = [
        mock
        for _, _, mock in sorted(
            matched, key=lambda entry: (entry[0], entry[1]), reverse=True
        )
    ]
    for name, result in result_for_any_arguments.items():
        mocks.append(
            {
                "tool_name": name,
                "input_match_rule": {"type": "any"},
                "output": result.get("output", ""),
                **_outcome(result, outcome_tools),
            }
        )
    if mock_tools == RECORDED_OR_LIVE:
        return mocks
    for name in sorted(set(named or fallbacks) - set(result_for_any_arguments)):
        next_result = (next_results or {}).get(name)
        placeholder = placeholder_text_when_unrecorded(mock_tools, name)
        output = UNRECORDED_TOOL_OUTPUT
        if next_result is not None:
            output = next_result.get("output", "")
        elif placeholder is not None:
            output = placeholder()
        mocks.append(
            {
                "tool_name": name,
                "input_match_rule": {"type": "any"},
                "output": output,
                **(_outcome(next_result, outcome_tools) if next_result else {}),
            }
        )
    if named is None:
        mocks.append(
            {
                "input_match_rule": {"type": "any"},
                "output": (
                    PLACEHOLDER_TOOL_RESULT
                    if mock_tools == RECORDED_OR_PLACEHOLDER
                    else UNRECORDED_TOOL_OUTPUT
                ),
            }
        )
    return mocks


def _record_state(trace_function_key: str, turn: dict[str, Any]) -> None:
    state = dict(turn["state"])
    kept, dropped = most_recent_within_budget(state["messages"])
    if dropped:
        warn_once(
            f"retell-conversation-too-large:{trace_function_key}",
            f'The conversation before a "{trace_function_key}" turn is more than '
            f"one span can carry, so Bitfab recorded only its most recent "
            f"{len(kept)} of {len(state['messages'])} messages. A scenario run of that "
            "turn starts from those.",
        )
        state["messages"] = kept
        state["droppedMessages"] = dropped
    span = get_current_span()
    span.add_context(
        create_integration_fixture_context(call_fixture_name(trace_function_key), state)
    )
    span.add_context(
        transcript_context(state["messages"], state.get("droppedMessages") or 0)
    )


def _label_replay_trace(
    state: Mapping[str, Any], agent_id: str, version: int | str | None
) -> None:
    trace = get_current_trace()
    metadata: dict[str, Any] = {"retell.agent_id": str(agent_id)}
    turn_index = state.get("turn_index")
    has_index = isinstance(turn_index, int) and not isinstance(turn_index, bool)
    if has_index:
        metadata["retell.turn_index"] = turn_index
    call_id = state.get("call_id")
    if isinstance(call_id, str) and call_id:
        trace.set_session_id(call_id)
        if has_index:
            trace.set_name(turn_trace_name("Retell call", call_id, turn_index))
        metadata["retell.call_id"] = call_id
    if version is not None:
        metadata["retell.agent_version"] = str(version)
    direction = (state.get("dynamic_variables") or {}).get("direction")
    if direction:
        metadata["retell.direction"] = direction
    trace.set_metadata(metadata)


def _label_replay_call_trace(
    state: Mapping[str, Any], agent_id: str, version: int | str | None
) -> None:
    trace = get_current_trace()
    metadata: dict[str, Any] = {"retell.agent_id": agent_id}
    call_id = state.get("call_id")
    if isinstance(call_id, str) and call_id:
        trace.set_session_id(call_id)
        trace.set_name(f"Retell call {call_id}")
        metadata["retell.call_id"] = call_id
    if version is not None:
        metadata["retell.agent_version"] = str(version)
    direction = (state.get("dynamic_variables") or {}).get("direction")
    if direction:
        metadata["retell.direction"] = direction
    trace.set_metadata(metadata)


def _label_trace(turn: dict[str, Any]) -> None:
    trace = get_current_trace()
    state = turn["state"]
    call_id = state.get("call_id")
    metadata: dict[str, Any] = {"retell.turn_index": turn["index"]}
    if call_id:
        trace.set_session_id(str(call_id))
        trace.set_name(turn_trace_name("Retell call", str(call_id), turn["index"]))
        metadata["retell.call_id"] = str(call_id)
    if state.get("agent_id"):
        metadata["retell.agent_id"] = str(state["agent_id"])
    if state.get("agent_version") is not None:
        metadata["retell.agent_version"] = str(state["agent_version"])
    direction = (state.get("dynamic_variables") or {}).get("direction")
    if direction:
        metadata["retell.direction"] = direction
    if turn.get("call_ended"):
        metadata[CALL_ENDED_KEY] = True
    if "latency" in turn:
        metadata["retell.e2e_latency"] = turn["latency"]
    if turn.get("disconnection_reason"):
        metadata["retell.disconnection_reason"] = turn["disconnection_reason"]
    trace.set_metadata(metadata)


def _label_call_trace(
    data: Mapping[str, Any], record: dict[str, Any], turns: list[dict[str, Any]]
) -> None:
    trace = get_current_trace()
    call_id = data.get("call_id")
    metadata: dict[str, Any] = {"retell.turn_count": len(turns)}
    if isinstance(call_id, str) and call_id:
        trace.set_session_id(call_id)
        trace.set_name(f"Retell call {call_id}")
        metadata["retell.call_id"] = call_id
    if data.get("agent_id"):
        metadata["retell.agent_id"] = str(data["agent_id"])
    if data.get("agent_version") is not None:
        metadata["retell.agent_version"] = str(data["agent_version"])
    direction = record["input"]["dynamic_variables"].get("direction")
    if direction:
        metadata["retell.direction"] = direction
    if record["output"]["call_ended"]:
        metadata[CALL_ENDED_KEY] = True
    if record["output"].get("disconnection_reason"):
        metadata["retell.disconnection_reason"] = record["output"][
            "disconnection_reason"
        ]
    trace.set_metadata(metadata)


@dataclass(frozen=True)
class _TurnContent:
    turn: SharedSpanContent
    tool_calls: list[SharedSpanContent]

    @classmethod
    def of(cls, turn: dict[str, Any]) -> _TurnContent:
        return cls(
            SharedSpanContent(), [SharedSpanContent() for _ in turn["tool_calls"]]
        )


def _share_span_content(content: SharedSpanContent) -> None:
    context = getattr(get_current_span(), "_context", None)
    if context is not None:
        context["sharedContent"] = content


def _turn_root_output(turn: dict[str, Any]) -> Any:
    def finalize(output: Any) -> Any:
        if turn.get("failure"):
            raise StreamFinalizationError(turn["failure"], output)
        return output

    return finalize


def _recorded_arguments_by_tool(
    tool_results: list[dict[str, Any]],
    unchosen_arguments: Mapping[str, list[str]] | None,
) -> dict[str, list[str]]:
    recorded: dict[str, list[str]] = {}
    for result in tool_results:
        recorded.setdefault(str(result.get("name")), []).append(
            comparable_arguments(_chosen_arguments(result, unchosen_arguments))
        )
    return recorded


def _answered_by_placeholder(
    tool_call: dict[str, Any],
    recorded: Mapping[str, list[str]],
    mock_tools: MockTools,
    unchosen_arguments: Mapping[str, list[str]] | None,
) -> bool:
    placeholder = placeholder_text_when_unrecorded(
        mock_tools, str(tool_call.get("name"))
    )
    return (
        placeholder is not None
        and tool_call.get("output") == placeholder()
        and comparable_arguments(_chosen_arguments(tool_call, unchosen_arguments))
        not in recorded.get(str(tool_call.get("name")), [])
    )


def _with_other_arguments(
    calls: Sequence[tuple[Mapping[str, Any], dict[str, Any]]],
    recorded: Sequence[dict[str, Any]],
    mock_tools: MockTools,
    unchosen_arguments: Mapping[str, list[str]] | None,
    used: set[int],
) -> list[dict[str, Any] | None]:
    def arguments_of(call: dict[str, Any]) -> str:
        return comparable_arguments(_chosen_arguments(call, unchosen_arguments))

    found: list[dict[str, Any] | None] = []
    for invocation, call in calls:
        name = str(call.get("name"))
        found.append(None)
        if (
            fallback_for_tool(mock_tools, name) != NEXT_RECORDED
            or invocation.get("type", "custom") not in _MOCKED_TOOL_TYPES
        ):
            continue
        of_tool = [i for i, r in enumerate(recorded) if r.get("name") == name]
        called_with = arguments_of(call)
        same = [i for i in of_tool if arguments_of(recorded[i]) == called_with]
        if same:
            used.add(next((i for i in same if i not in used), same[-1]))
            continue
        answer = parse_json(call.get("output"))
        following = next((i for i in of_tool if i not in used), None)
        if following is not None and _same_json(
            parse_json(recorded[following].get("output")), answer
        ):
            used.add(following)
            found[-1] = recorded[following]
    return found


def _next_results(
    recorded: Sequence[dict[str, Any]],
    earlier_messages: list[dict[str, Any]],
    mock_tools: MockTools,
    unchosen_arguments: Mapping[str, list[str]] | None,
) -> dict[str, dict[str, Any]]:
    used: set[int] = set()
    _with_other_arguments(
        _answered_tool_calls(earlier_messages),
        recorded,
        mock_tools,
        unchosen_arguments,
        used,
    )
    results: dict[str, dict[str, Any]] = {}
    for index, result in enumerate(recorded):
        name = str(result.get("name"))
        if index not in used and fallback_for_tool(mock_tools, name) == NEXT_RECORDED:
            results.setdefault(name, result)
    return results


def _could_match(recorded: Any, called: Any) -> bool:
    if isinstance(recorded, Mapping) and isinstance(called, Mapping):
        return all(
            name in called and _could_match(value, called[name])
            for name, value in recorded.items()
        )
    if isinstance(recorded, list) and isinstance(called, list):
        return all(any(_could_match(r, c) for c in called) for r in recorded)
    return str(recorded).casefold() == str(called).casefold()


def answered_by_a_mock(
    tool_call: Mapping[str, Any], tool_mocks: Sequence[Mapping[str, Any]]
) -> bool:
    return any(
        mock.get("tool_name") == tool_call.get("name")
        and _could_match(
            mock["input_match_rule"].get("args") or {},
            tool_call.get("arguments") or {},
        )
        and _same_json(parse_json(mock["output"]), parse_json(tool_call.get("output")))
        for mock in tool_mocks
    )


def _reached_the_live_tool(
    invocation: Mapping[str, Any],
    tool_call: Mapping[str, Any],
    mock_tools: MockTools,
    tool_mocks: Sequence[Mapping[str, Any]],
) -> bool:
    return (
        mock_tools == RECORDED_OR_LIVE
        and invocation.get("type", "custom") in _MOCKED_TOOL_TYPES
        and not answered_by_a_mock(tool_call, tool_mocks)
    )


def refuse_unrecorded_tool_calls(
    produced: list[dict[str, Any]],
    tool_results: list[dict[str, Any]],
    mock_tools: MockTools = True,
    unchosen_arguments: Mapping[str, list[str]] | None = None,
    tool_mocks: Sequence[Mapping[str, Any]] = (),
    earlier_messages: list[dict[str, Any]] | None = None,
) -> None:
    recorded = _recorded_arguments_by_tool(tool_results, unchosen_arguments)
    used: set[int] = set()
    _with_other_arguments(
        _answered_tool_calls(earlier_messages or []),
        tool_results,
        mock_tools,
        unchosen_arguments,
        used,
    )
    calls = _answered_tool_calls(produced)
    next_answers = _with_other_arguments(
        calls, tool_results, mock_tools, unchosen_arguments, used
    )
    for (m, tool_call), next_answer in zip(calls, next_answers):
        name = str(m.get("name") or "a tool")
        answer = tool_call["output"]
        arguments = _chosen_arguments({**tool_call, "name": name}, unchosen_arguments)
        got_another_calls_result = (
            answer != UNRECORDED_TOOL_OUTPUT
            and name in recorded
            and mocks_tool(mock_tools, name)
            and m.get("type", "custom") in _MOCKED_TOOL_TYPES
            and comparable_arguments(arguments) not in recorded[name]
            and next_answer is None
            and not _answered_by_placeholder(
                {**tool_call, "name": name}, recorded, mock_tools, unchosen_arguments
            )
            and not _reached_the_live_tool(m, tool_call, mock_tools, tool_mocks)
        )
        if answer != UNRECORDED_TOOL_OUTPUT and not got_another_calls_result:
            continue
        misled = (
            " Retell answered it with another recorded call's result, so this "
            "reply cannot be used."
            if got_another_calls_result
            else ""
        )
        if misled and fallback_for_tool(mock_tools, name) == NEXT_RECORDED:
            misled = (
                " Retell answered it with a recorded result an earlier call already "
                "used, or one recorded for a later call, so this reply cannot be "
                "used. Retell can hold one next "
                "recorded result per tool at a time."
            )
        raise RuntimeError(
            f'No recorded Retell tool result for "{name}" with the arguments '
            f"{shown_arguments(arguments)}. "
            f"{recorded_calls_description(recorded.get(name, []))}{misled} "
            "The live tool was not run."
        )


def results_not_yet_given(
    tool_results: list[dict[str, Any]],
    earlier_calls: list[dict[str, Any]],
    unchosen_arguments: Mapping[str, list[str]] | None = None,
) -> list[dict[str, Any]]:
    def identity(call: dict[str, Any]) -> tuple[Any, str]:
        return (
            call.get("name"),
            comparable_arguments(_chosen_arguments(call, unchosen_arguments)),
        )

    left = [(identity(result), result) for result in tool_results]
    for call in earlier_calls:
        called = identity(call)
        same = [index for index, (recorded, _) in enumerate(left) if recorded == called]
        if len(same) > 1:
            del left[same[0]]
    return [result for _, result in left]


class _CallStart(NamedTuple):
    index: int
    conversation: list[dict[str, Any]]
    recorded: list[dict[str, Any]]
    recorded_after: list[dict[str, Any]]


def _caller_words(caller_turn: Mapping[str, Any]) -> str:
    return " ".join(
        str(m.get("content") or "") for m in caller_turn.get("messages") or []
    )


def _call_start(
    state: Mapping[str, Any], key: str, start_turn_index: int | None
) -> _CallStart:
    caller_turns = state.get("caller_turns") or []
    opening = state.get("opening") or []
    if start_turn_index is not None and start_turn_index >= len(caller_turns):
        raise ValueError(
            f"This call cannot run from turn {start_turn_index}: turns count "
            f"from 0 and it has {len(caller_turns)}."
        )
    if not start_turn_index:
        first_words = caller_turns[0].get("messages") or [] if caller_turns else []
        return _CallStart(0, [*opening, *first_words], [], [])
    messages = state.get("messages_after_opening")
    if not isinstance(messages, list):
        raise RuntimeError(
            f'This "{key}" trace does not hold the recorded conversation that a '
            f"run from turn {start_turn_index} starts from: record_call recorded "
            "it with an SDK version before start_turn_index, or the call was too "
            "large. Recording the call again updates the same trace. Without "
            "start_turn_index it still runs from the start."
        )
    through = caller_turns[start_turn_index]["messages_through"]
    recorded = messages[:through]
    return _CallStart(
        start_turn_index, [*opening, *recorded], recorded, messages[through:]
    )


class _AgentSettings(NamedTuple):
    agent_zone: str
    other_zones: list[str]
    response_variables: dict[str, dict[str, str]]
    argument_variables: dict[str, dict[str, str]]
    unchosen_arguments: dict[str, list[str]]
    response_engine: dict[str, Any] | None = None
    uses_mcp: bool = False
    outcome_tools: Sequence[str] = ()


_UNREAD_AGENT = _AgentSettings(DEFAULT_TIME_ZONE, [], {}, {}, {})


def _uses_mcp(value: Any) -> bool:
    if isinstance(value, Mapping):
        return (
            bool(value.get("mcps"))
            or value.get("type") == "mcp"
            or any(_uses_mcp(v) for v in value.values())
        )
    return isinstance(value, list) and any(_uses_mcp(v) for v in value)


def _simulated_engine(engine: Mapping[str, Any]) -> dict[str, Any] | None:
    id_field = {
        "retell-llm": "llm_id",
        "conversation-flow": "conversation_flow_id",
    }.get(str(engine.get("type")))
    if id_field is None:
        return None
    fields = ("type", id_field, "version")
    return {f: engine[f] for f in fields if engine.get(f) is not None}


def _replayed_call_output(
    conversation: list[dict[str, Any]], call_ended: bool
) -> dict[str, Any]:
    output: dict[str, Any] = {
        "messages": conversation,
        "tool_calls": _recorded_tool_results(conversation),
        "call_ended": call_ended,
    }
    final_node = _where_the_agent_was(conversation).get("current_node_id")
    if final_node:
        output["final_node_id"] = final_node
    return output


def _recorded_results(
    state: Mapping[str, Any], settings: _AgentSettings
) -> list[dict[str, Any]]:
    return with_left_out_fields_filled(
        state.get("tool_results") or [],
        settings.response_variables,
        settings.argument_variables,
        state.get("collected_dynamic_variables"),
    )


def _name_tool_on_trace(key: str, name: str) -> None:
    active = _active_span_context()
    if active is not None:
        record_tool_name(active["trace_id"], key, name)


def _replay_target(
    state: Mapping[str, Any],
    key: str,
    agent_version: int | str | None,
    agent_id: str | None,
) -> tuple[str, int | str | None]:
    target = agent_id or state.get("agent_id")
    if not target:
        raise ValueError(
            f'The recorded "{key}" trace has no agent_id, so Bitfab cannot '
            "tell Retell which agent to run."
        )
    version = (
        agent_version
        if agent_version is not None or agent_id is not None
        else state.get("agent_version")
    )
    return str(target), version


@contextmanager
def _keeping_what_retell_answered(mock_tools: MockTools) -> Iterator[None]:
    replay_context = _replay_context.get()
    if replay_context is None or not (
        mock_tools == RECORDED_OR_PLACEHOLDER or isinstance(mock_tools, ToolFallbacks)
    ):
        yield
        return
    token = _replay_context.set({**replay_context, "mock_strategy": "marked"})
    try:
        yield
    finally:
        _replay_context.reset(token)


@contextmanager
def _span_mocks_off() -> Iterator[None]:
    replay_context = _replay_context.get()
    if replay_context is None:
        yield
        return
    unmocked = {
        k: v
        for k, v in replay_context.items()
        if k not in ("mock_tree", "mock_overrides")
    }
    token = _replay_context.set(unmocked)
    try:
        yield
    finally:
        _replay_context.reset(token)


async def _settled(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


class BitfabRetellIntegration:
    """Experimental recording and running single turns again for Retell.ai voice agents.

    Get one with ``client.get_retell_integration(trace_function_key)``. This
    API may change before it is stable.
    """

    def __init__(
        self,
        *,
        client: Any,
        trace_function_key: str,
        retell_client: Any = None,
        mock_tools_on_replay: MockToolsOnReplay = False,
        trace_each_turn: bool = False,
    ) -> None:
        self._client = client
        self._trace_function_key = trace_function_key
        self._retell_client = retell_client
        self._mock_tools_on_replay = checked_mock_tools(mock_tools_on_replay)
        self._trace_each_turn = trace_each_turn
        self.call_trace_function_key = call_trace_function_key(trace_function_key)
        """The key ``record_call`` records each whole call under."""
        self._settings_by_agent: dict[tuple[str, str | None], _AgentSettings] = {}

    def record_call(self, call: Any) -> int:
        """Record a finished call as one trace holding each agent turn.

        ``call`` is a call object (``retell.call.retrieve(call_id)``) or a
        ``call_ended`` / ``call_analyzed`` webhook payload. The trace goes
        under ``call_trace_function_key(trace_function_key)``: its input is
        the variables the call started with, its output is
        :func:`call_record`'s, and it holds a ``turn <n>`` span for each turn
        with that turn's tool calls beneath it.

        With ``trace_each_turn=True`` on the integration, each turn is also a trace
        of its own under the integration's key, which ``run_turn`` needs: a
        runnable root ``agent`` span whose input is what the caller said
        and whose output is the agent's reply messages, tool calls, and
        whether the caller interrupted it, with a ``function`` span beneath it
        for each tool call holding its arguments and result (marked failed
        when Retell says the tool failed). The conversation before the turn,
        the agent id and version, the dynamic variables as they stood when
        the caller spoke, and the call's tool results are kept on the root for
        scenario runs. The same conversation, up to the caller's words the turn
        answers and nothing after, is on the root as a readable
        ``transcript`` context: one ``{"role", "text"}`` line for each thing
        the agent or the caller said and for each tool call, for people
        reading the trace and for the judge. When the agent stores calls without PII, the scrubbed
        transcript is recorded. A turn in which the agent ended or
        transferred the call carries ``retell.call_ended`` trace metadata. The turns of one call share
        the call id as their session id, and each trace is named for its call
        and turn. The variables
        Retell fills in itself (``call_id``, ``direction``, and
        ``user_number`` unless the agent stores no PII) are recorded with the
        call's own, and each turn records when the caller spoke, so a scenario run
        sees the same ``current_time``. Recording the same call again (both its ``call_ended`` and
        ``call_analyzed`` webhooks, or a webhook Retell retried) updates the
        turns already recorded instead of adding new ones. A call that ended
        on an error marks its last turn failed,
        and a caller's words the agent never answered before the error become
        that last turn. The call never joins the trace of a traced function that
        calls this, such as a webhook handler. Retell is never called. Nothing is sent when client
        capture is off. Returns the number of turns recorded.

        The call's trace records the tokens its model was sent, added up from
        ``llm_token_usage``, with the model and its cost when ``call_cost``
        lists them. Retell counts input tokens only, so no output tokens are
        recorded. Each turn's own trace records its share when the transcript
        shows which model requests were the turn's. A custom LLM or realtime
        model call has no counts, and none are recorded.

        Never raises, so the webhook handler that calls it keeps running: a
        value that is not a call or webhook payload, a payload it cannot
        read, or a turn it fails to record logs one ``bitfab:`` warning per
        trace function key and records what it can. Transcript entries that
        are not objects are skipped. Sending happens in the background, so
        Bitfab being unreachable never reaches the caller either.
        """
        try:
            data = _unwrap_call(call)
            has_transcript = bool(transcript_of(data))
            if not has_transcript:
                warn_once(
                    f"retell-call-without-transcript:{self._trace_function_key}",
                    "A Retell call passed to record_call has no transcript, so it "
                    "recorded no turns. An agent that keeps only basic attributes "
                    "stores none after the call ends: record calls from the "
                    "call_analyzed webhook, which always carries the transcript.",
                )
            turns = call_to_turns(data)
        except Exception as error:
            self._warn_recording_failed(error)
            return 0
        contents = [_TurnContent.of(turn) for turn in turns]
        trace_each_turn = (
            sum(
                self._recorded(self._record_turn_once, turn, content)
                for turn, content in zip(turns, contents)
            )
            if self._trace_each_turn
            else 0
        )
        in_call_trace = (
            self._recorded(self._record_call_once, data, turns, contents)
            if has_transcript
            else 0
        )
        return trace_each_turn if self._trace_each_turn else in_call_trace

    def _recorded(self, record: Callable[..., int], *args: Any) -> int:
        try:
            return contextvars.Context().run(record, *args)
        except Exception as error:
            self._warn_recording_failed(error)
            return 0

    def _warn_recording_failed(self, error: Exception) -> None:
        warn_once(
            f"retell-record-call-failed:{self._trace_function_key}",
            f'Bitfab could not record a Retell call under "{self._trace_function_key}" '
            f"({type(error).__name__}: {error}), so some or all of its turns are "
            "missing. record_call never raises, so the code that called it keeps "
            "running.",
        )

    def _record_call_once(
        self,
        data: dict[str, Any],
        turns: list[dict[str, Any]],
        contents: list[_TurnContent],
    ) -> int:
        call_id = data.get("call_id")
        if not isinstance(call_id, str) or not call_id:
            return self._record_whole_call(data, turns, contents)
        trace_id = stable_uuid(
            "retell-call",
            self._client.api_key or "",
            self._trace_function_key,
            call_id,
        )
        with stable_ids(trace_id):
            return self._record_whole_call(data, turns, contents)

    def _record_whole_call(
        self,
        data: dict[str, Any],
        turns: list[dict[str, Any]],
        contents: list[_TurnContent],
    ) -> int:
        key = call_trace_function_key(self._trace_function_key)
        record = call_record(data)
        recorded: list[int] = []
        failure = next((t["failure"] for t in turns if t.get("failure")), None)

        @self._client._integration_span(
            key,
            name=key,
            type="agent",
            finalize=_turn_root_output({"failure": failure}),
            instrumentation=INSTRUMENTATION,
        )
        def whole_call(_started_with: dict[str, Any]) -> dict[str, Any]:
            _label_call_trace(data, record, turns)
            usage = call_usage_context(data)
            if usage is not None:
                get_current_span().add_context(usage)
            self._record_whole_call_state(data)
            for turn, content in zip(turns, contents):
                try:
                    self._record_turn_span(key, turn, content)
                    recorded.append(turn["index"])
                except Exception as error:
                    self._warn_recording_failed(error)
            return record["output"]

        whole_call(record["input"])
        return len(recorded)

    def _record_whole_call_state(self, data: dict[str, Any]) -> None:
        state = whole_call_state(data)
        if serialized_bytes(state) > HISTORY_BUDGET_BYTES:
            state = _without_recorded_conversation(state)
        if serialized_bytes(state) > HISTORY_BUDGET_BYTES:
            state = _without_replies(state)
        if serialized_bytes(state) > HISTORY_BUDGET_BYTES:
            warn_once(
                f"retell-whole-call-too-large:{self._trace_function_key}",
                f'A Retell call recorded under "{self.call_trace_function_key}" is '
                "more than one span can carry, so Bitfab did not record what a "
                "run of the whole call needs, and it cannot run as a whole call. "
                + (
                    "Its turns still run one at a time."
                    if self._trace_each_turn
                    else "To run its turns one at a time, pass "
                    f'get_retell_integration("{self._trace_function_key}", '
                    "trace_each_turn=True) and record the call again."
                ),
            )
            return
        get_current_span().add_context(
            create_integration_fixture_context(
                whole_call_fixture_name(self._trace_function_key), state
            )
        )

    def _record_turn_span(
        self, key: str, turn: dict[str, Any], content: _TurnContent
    ) -> None:
        @self._client._integration_span(
            key,
            name=f"turn {turn['index']}",
            type="agent",
            capture_when="nested",
            finalize=_turn_root_output(turn),
            instrumentation=INSTRUMENTATION,
        )
        def call_turn(_user_input: str) -> dict[str, Any]:
            _share_span_content(content.turn)
            for tool_call, shared in zip(turn["tool_calls"], content.tool_calls):
                self._record_tool_call(tool_call, key, shared_content=shared)
            return turn["output"]

        call_turn(turn["user_input"])

    def _record_turn_once(self, turn: dict[str, Any], content: _TurnContent) -> int:
        call_id = turn["state"].get("call_id")
        if not isinstance(call_id, str) or not call_id:
            return self._record_turn(turn, content)
        trace_id = stable_uuid(
            "retell",
            self._client.api_key or "",
            self._trace_function_key,
            call_id,
            str(turn["index"]),
        )
        with stable_ids(trace_id):
            return self._record_turn(turn, content)

    def _record_turn(self, turn: dict[str, Any], content: _TurnContent) -> int:
        key = self._trace_function_key

        @self._client._integration_span(
            key,
            name=key,
            type="agent",
            finalize=_turn_root_output(turn),
            instrumentation=INSTRUMENTATION,
        )
        def turn_root(_user_input: str) -> dict[str, Any]:
            _share_span_content(content.turn)
            _label_trace(turn)
            _record_state(key, turn)
            if turn.get("input_tokens"):
                get_current_span().add_context(
                    {"provider": INSTRUMENTATION, "inputTokens": turn["input_tokens"]}
                )
            for tool_call, shared in zip(turn["tool_calls"], content.tool_calls):
                self._record_tool_call(tool_call, shared_content=shared)
            return turn["output"]

        turn_root(turn["user_input"])
        return 1

    def _record_tool_call(
        self,
        tool_call: dict[str, Any],
        key: str | None = None,
        span_metadata: dict[str, bool] | None = None,
        span_context: dict[str, Any] | None = None,
        shared_content: SharedSpanContent | None = None,
    ) -> None:
        name = str(tool_call.get("name") or "tool")

        def finalize(output: Any) -> Any:
            if tool_call.get("successful") is False:
                raise StreamFinalizationError(f'The tool "{name}" failed', output)
            return output

        @self._client._integration_span(
            key or self._trace_function_key,
            name=name,
            type="function",
            capture_when="nested",
            finalize=finalize,
            instrumentation=INSTRUMENTATION,
        )
        def recorded_tool_call(_arguments: Any) -> Any:
            if shared_content is not None:
                _share_span_content(shared_content)
            if span_metadata:
                get_current_span().set_metadata(span_metadata)
            if span_context:
                get_current_span().add_context(span_context)
            return tool_call.get("output", "")

        recorded_tool_call(tool_call.get("arguments"))

    def _record_knowledge_base(
        self, user_input: str, retrieved: list[Any], key: str | None = None
    ) -> None:
        @self._client._integration_span(
            key or self._trace_function_key,
            name=KNOWLEDGE_BASE_SPAN,
            type="custom",
            capture_when="nested",
            instrumentation=INSTRUMENTATION,
        )
        def knowledge_base(_query: str) -> list[Any]:
            return retrieved

        knowledge_base(user_input)

    def _retell(self) -> Any:
        if self._retell_client is not None:
            return self._retell_client
        try:
            from retell import Retell
        except ImportError as e:
            raise ImportError(
                "Running a Retell turn needs retell-sdk: "
                "pip install 'bitfab-py[retell]', or pass retell_client= to "
                "get_retell_integration."
            ) from e
        api_key = os.environ.get("RETELL_API_KEY")
        if not api_key:
            raise RuntimeError(
                "Set RETELL_API_KEY, or pass retell_client= to get_retell_integration."
            )
        self._retell_client = Retell(api_key=api_key)
        return self._retell_client

    async def _agent_settings(
        self,
        agent_id: str,
        version: int | str | None,
        *,
        reread_unread: bool = False,
    ) -> _AgentSettings:
        cache_key = (agent_id, None if version is None else str(version))
        cached = self._settings_by_agent.get(cache_key)
        if cached is not None and not (reread_unread and cached is _UNREAD_AGENT):
            return cached
        try:
            retell = self._retell()
            versioned = {} if version is None else {"version": version}
            agent = _as_dict(
                await _settled(retell.agent.retrieve(agent_id, **versioned))
            )
            engine = _as_dict(agent.get("response_engine") or {})
            engine_version = (
                {} if engine.get("version") is None else {"version": engine["version"]}
            )
            if engine.get("type") == "retell-llm":
                prompt = await _settled(
                    retell.llm.retrieve(engine["llm_id"], **engine_version)
                )
            elif engine.get("type") == "conversation-flow":
                prompt = await _settled(
                    retell.conversation_flow.retrieve(
                        engine["conversation_flow_id"], **engine_version
                    )
                )
            else:
                prompt = {}
            text = json.dumps(_as_dict(prompt), default=str)
            readable = json.loads(text)
            settings = _AgentSettings(
                str(agent.get("timezone") or DEFAULT_TIME_ZONE),
                sorted(set(_ZONE_VARIABLE.findall(text))),
                _response_variables_by_tool(readable),
                argument_variables_by_tool(readable),
                unchosen_arguments_by_tool(readable),
                _simulated_engine(engine),
                _uses_mcp(readable),
                _outcome_tool_names(readable),
            )
        except Exception as error:
            warn_once(
                f"retell-replay-time-zone:{self._trace_function_key}",
                f"Bitfab could not read the Retell agent {agent_id} to find its "
                f"time zone ({error}), so turns being run again read current_time in "
                f"{DEFAULT_TIME_ZONE}, Retell's default.",
            )
            warn_once(
                f"retell-replay-response-variables:{self._trace_function_key}",
                f"Bitfab could not read the Retell agent {agent_id} to find the "
                f"variables its tools set from their responses ({error}), so "
                "turns being run again see only the variables the call started with and "
                "those the agent extracted.",
            )
            settings = _UNREAD_AGENT
        self._settings_by_agent[cache_key] = settings
        return settings

    async def _settings_for(
        self, state: dict[str, Any], agent_id: str, version: int | str | None
    ) -> _AgentSettings:
        needs_agent = (
            isinstance(state.get("timestamp"), int)
            or sandbox_active(DATETIME_SANDBOX_NAME)
            or bool(state.get("tool_results"))
            or bool(state.get("tool_arguments_after_caller"))
            or any(
                m.get("role") in ("tool_call_result", "tool_call_invocation")
                for m in state.get("messages") or []
            )
        )
        if not needs_agent:
            return _UNREAD_AGENT
        return await self._agent_settings(agent_id, version)

    def _replayed_variables(
        self, state: dict[str, Any], settings: _AgentSettings
    ) -> dict[str, str]:
        recorded = state.get("timestamp")
        recorded = recorded if isinstance(recorded, int) else None
        clock = replay_clock_at(recorded)
        timestamp = recorded if clock is None else clock
        replayed_time = (
            time_variables(timestamp, settings.agent_zone, settings.other_zones)
            if isinstance(timestamp, int)
            else {}
        )
        return {
            **replayed_time,
            **(state.get("dynamic_variables") or {}),
            **variables_set_during_call(
                state.get("messages") or [],
                settings.response_variables,
                settings.argument_variables,
            ),
            **variables_passed_later(
                state, settings.response_variables, settings.argument_variables
            ),
        }

    def _mock_tools(self) -> MockTools:
        strategy = (_replay_context.get() or {}).get("mock_strategy")
        if strategy == "none":
            return False
        setting = self._mock_tools_on_replay
        if isinstance(setting, ToolFallbacks):
            if strategy == "all":
                return replace(setting, mocks_every_tool=True)
            return setting if setting.by_name else False
        if strategy == "all" and setting != RECORDED_OR_PLACEHOLDER:
            return True
        return setting

    def _fixture(self, method: str, replayed_key: str, fixture: str) -> Any:
        replay_context = _replay_context.get()
        if replay_context is None:
            raise RuntimeError(
                f"The function {method}() returns runs only inside a scenario run: pass "
                f'it to client.run_scenarios("{replayed_key}", ...).'
            )
        return (replay_context.get(INTEGRATION_FIXTURES_KEY) or {}).get(fixture)

    def _recorded_whole_call(self) -> dict[str, Any]:
        key = self.call_trace_function_key
        state = self._fixture(
            "run_call", key, whole_call_fixture_name(self._trace_function_key)
        )
        if not isinstance(state, dict):
            raise RuntimeError(
                f'This "{key}" trace has no recorded state for a whole-call '
                "run: record_call did not record it, recorded it with an SDK "
                "version before whole calls could be run, or the call was too large. "
                "Recording the call again updates the same trace."
            )
        return state

    def _recorded_state(self) -> dict[str, Any]:
        state = self._fixture(
            "run_turn",
            self._trace_function_key,
            call_fixture_name(self._trace_function_key),
        )
        if not isinstance(state, dict):
            raise RuntimeError(
                f'This "{self._trace_function_key}" trace has no recorded Retell '
                "call state, so record_call did not record it and it cannot "
                "run through Retell."
            )
        if state.get("droppedMessages"):
            warn_once(
                f"retell-replay-conversation-trimmed:{self._trace_function_key}",
                f'A "{self._trace_function_key}" turn being run again had a conversation '
                "too large to record in full, so it runs with only the most "
                f"recent {len(state.get('messages') or [])} messages.",
            )
        return state

    def _playground_request(
        self,
        messages: list[dict[str, Any]],
        position: Mapping[str, Any],
        tool_results: list[dict[str, Any]],
        next_results: Mapping[str, dict[str, Any]],
        settings: _AgentSettings,
        agent_version: int | str | None,
        dynamic_variables: dict[str, str],
    ) -> dict[str, Any]:
        request: dict[str, Any] = {
            "messages": messages,
            "dynamic_variables": dynamic_variables,
        }
        mocks = tool_mocks_for(
            tool_results,
            self._mock_tools(),
            settings.unchosen_arguments,
            settings.outcome_tools,
            next_results,
        )
        if mocks:
            request["tool_mocks"] = mocks
        if agent_version is not None:
            request["version"] = agent_version
        for field in ("current_node_id", "current_state"):
            if position.get(field):
                request[field] = position[field]
        return request

    async def _completion(
        self, agent_id: str, request: dict[str, Any]
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        response = await _settled(
            self._retell().playground.completion(agent_id, **request)
        )
        answer = _as_dict(response)
        messages = answer.get("messages")
        if not isinstance(messages, list):
            raise RuntimeError(
                f"Retell's playground answered agent {agent_id} without a messages "
                "list, so there is no reply to record. Rerunning the scenario run usually "
                "works."
            )
        return [_as_dict(m) for m in messages], answer

    def _record_replayed_reply(
        self,
        user_input: str,
        produced: list[dict[str, Any]],
        answer: Mapping[str, Any],
        recorded_tools: list[dict[str, Any]],
        unchosen_arguments: Mapping[str, list[str]],
        tool_mocks: list[dict[str, Any]],
        earlier_messages: list[dict[str, Any]],
        key: str | None = None,
    ) -> None:
        mock_tools = self._mock_tools()
        recorded = _recorded_arguments_by_tool(recorded_tools, unchosen_arguments)
        used: set[int] = set()
        _with_other_arguments(
            _answered_tool_calls(earlier_messages),
            recorded_tools,
            mock_tools,
            unchosen_arguments,
            used,
        )
        calls = _answered_tool_calls(produced)
        next_answers = _with_other_arguments(
            calls, recorded_tools, mock_tools, unchosen_arguments, used
        )
        with _keeping_what_retell_answered(mock_tools):
            retrieved = answer.get("knowledge_base_retrieved_contents")
            if retrieved:
                self._record_knowledge_base(user_input, list(retrieved), key)
            for (invocation, tool_call), next_answer in zip(calls, next_answers):
                name = str(tool_call.get("name"))
                called_with = _chosen_arguments(tool_call, unchosen_arguments)
                span_metadata: dict[str, bool] = {}
                span_context: dict[str, Any] = {}
                if next_answer is not None:
                    _name_tool_on_trace(NEXT_RECORDED_TOOLS_KEY, name)
                    span_metadata[NEXT_RECORDED_SPAN_KEY] = True
                    span_context = {
                        "recordedArguments": _chosen_arguments(
                            next_answer, unchosen_arguments
                        ),
                        "replayedArguments": called_with,
                    }
                if _answered_by_placeholder(
                    tool_call, recorded, mock_tools, unchosen_arguments
                ):
                    _name_tool_on_trace(UNRECORDED_TOOLS_KEY, name)
                    span_metadata[PLACEHOLDER_SPAN_KEY] = True
                    if fallback_for_tool(mock_tools, name) is not None:
                        distinct = list(dict.fromkeys(recorded.get(name, [])))
                        span_context = {
                            "unmatchedRecordedArguments": [
                                json.loads(text)
                                for text in distinct[:MAX_RECORDED_CALLS_SHOWN]
                            ],
                            "replayedArguments": called_with,
                        }
                if _reached_the_live_tool(
                    invocation, tool_call, mock_tools, tool_mocks
                ):
                    _name_tool_on_trace(LIVE_TOOLS_KEY, name)
                    span_metadata[LIVE_TOOL_SPAN_KEY] = True
                self._record_tool_call(
                    tool_call,
                    key,
                    span_metadata=span_metadata,
                    span_context=span_context,
                )
        refuse_unrecorded_tool_calls(
            produced,
            recorded_tools,
            mock_tools,
            unchosen_arguments,
            tool_mocks,
            earlier_messages,
        )

    def run_turn(
        self,
        *,
        agent_version: int | str | None = None,
        agent_id: str | None = None,
    ) -> Callable[[str], Awaitable[dict[str, Any]]]:
        """Build the function that runs one recorded turn.

        It runs turns recorded with ``trace_each_turn=True`` on the integration,
        which gives each turn a trace of its own. Without it a call is one
        trace: run it with ``run_call``.

        Pass what it returns to ``client.run_scenarios(trace_function_key, ...)`` or
        register it in a ``ScenarioRegistry``. For each recorded turn it sends
        the conversation recorded before the turn, plus the caller's words,
        to Retell's playground completion, which runs the agent for one reply
        and saves nothing. Tool calls reach the real tool unless
        ``mock_tools_on_replay`` mocks them, which returns their recorded
        results instead (``client.run_scenarios(..., mock="all")`` mocks every tool
        regardless); a mocked tool call whose arguments match no recorded call fails the
        scenario run (under ``"recorded-or-placeholder"`` it gets a placeholder
        result instead, named in the run trace's
        ``bitfab.unrecorded_tools`` metadata, with ``bitfab.placeholder``
        metadata on its span; under ``"recorded-or-live"`` it reaches the live
        tool, named in ``bitfab.live_tools``, with ``bitfab.live_tool`` on its
        span). A call Retell answered with another call's
        result, because it has that call's arguments and more, always fails
        the item. When
        the agent ends or transfers the call, the run trace's
        ``retell.call_ended`` metadata is true, and the knowledge base
        passages Retell retrieved for the turn are recorded as a
        ``knowledge_base`` span. The turn runs at the time the caller spoke:
        ``current_time`` and ``current_calendar`` are filled in as they read
        then, in the agent's time zone and in every other zone its prompt
        names (``current_time_America/New_York``). The variables the agent's
        tools set from their responses (``response_variables``) before the
        turn are set again from the recorded tool results, in order, over the
        variables the call started with, as Retell does live; a failed tool
        result sets none. A variable a tool set from a response field the
        recording leaves out (one kept from the agent) is read back from the
        tool calls that pass it on through a fixed ``"const": "{{variable}}"``
        argument, so a ledger such as ``call_state`` reaches the turn's tool
        calls as it stood live (for turns recorded by this SDK version or
        later): from the first later tool call passing it before a result
        that could set it, else from the value the finished call collected
        (``collected_dynamic_variables``). Mocked tool results get that field
        back, filled from the next tool call that passed the variable, so a
        turn that calls several tools updates the variable between them as the
        live call did. Both cost one read of the agent and its prompt or
        conversation flow per agent version, of ``agent_id`` when given.
        The run's trace carries the same ``transcript`` context as the turn
        it runs, and, like it, the call id as its session id, the name
        "Retell call <call id>, turn <n>" (for turns recorded by this SDK
        version or later), and the ``retell.call_id``, ``retell.turn_index``,
        ``retell.agent_id``, and ``retell.agent_version`` metadata, naming the
        agent and version it ran. The transcript is never sent to Retell.
        Works with a
        ``retell.Retell`` or ``retell.AsyncRetell`` client.

        Args:
            agent_version: The agent version to run, such as a draft holding a
                prompt change: a version number or a tag such as ``"prod"``.
                Omitted, each turn runs at the version that took its call.
            agent_id: The agent to run, such as a copy of the live agent kept
                for testing. Omitted, each turn runs on the agent that took
                its call. A version names a version of this agent.

        Returns:
            An async function taking the recorded caller input and returning
            the reply messages, tool calls, and ``interrupted`` (always False,
            since a scenario run has no caller to interrupt).
        """
        integration = self
        key = self._trace_function_key

        async def replay_turn(user_input: str) -> dict[str, Any]:
            state = integration._recorded_state()
            target, version = _replay_target(state, key, agent_version, agent_id)
            _label_replay_trace(state, target, version)
            get_current_span().add_context(
                transcript_context(
                    state.get("messages") or [], state.get("droppedMessages") or 0
                )
            )
            settings = await integration._settings_for(state, target, version)
            caller = {
                "role": state.get("caller_role") or "user",
                "content": user_input,
            }
            recorded_tools = _recorded_results(state, settings)
            earlier_messages = state.get("messages") or []
            request = integration._playground_request(
                [*(state.get("messages") or []), caller],
                state,
                recorded_tools,
                _next_results(
                    recorded_tools,
                    earlier_messages,
                    integration._mock_tools(),
                    settings.unchosen_arguments,
                ),
                settings,
                version,
                integration._replayed_variables(state, settings),
            )
            produced, answer = await integration._completion(target, request)
            integration._record_replayed_reply(
                user_input,
                produced,
                answer,
                recorded_tools,
                settings.unchosen_arguments,
                request.get("tool_mocks", []),
                earlier_messages,
            )
            if answer.get("call_ended"):
                get_current_trace().set_metadata({CALL_ENDED_KEY: True})
            return _output_of(produced)

        replay_turn.__name__ = "run_turn"
        replay_turn._bitfab_trace_function_key = key  # type: ignore[attr-defined]
        if not self._trace_each_turn:
            replay_turn._bitfab_nothing_to_replay = (  # type: ignore[attr-defined]
                "A Retell turn is recorded inside its call's trace and cannot be "
                f'run again on its own. Pass get_retell_integration("{key}", '
                "trace_each_turn=True) and record the call again to give each turn a "
                "trace of its own, or run the whole call with run_call()."
            )
        return replay_turn

    def run_call(
        self,
        *,
        agent_version: int | str | None = None,
        agent_id: str | None = None,
        start_turn_index: int | None = None,
        simulated_caller: bool | SimulatedCaller = False,
        simulated_caller_model: str | None = None,
        simulated_caller_prompt: SimulatedCallerPrompt | None = None,
        simulated_caller_prompt_notes: str | None = None,
        max_caller_turns: int | None = None,
    ) -> Callable[[Any], Awaitable[dict[str, Any]]]:
        """Build the function that runs a whole recorded call, turn by turn.

        Pass what it returns to
        ``client.run_scenarios(integration.call_trace_function_key, ...)`` with the ids
        of whole-call traces, or register it in a ``ScenarioRegistry``. The caller is
        the recording: the call starts from the recorded opening (tool calls before the
        session, then whatever the agent did before the caller first spoke), and each
        recorded turn sends the caller's recorded words after everything the scenario
        run itself said and did in the turns before, through Retell's playground
        completion. Each turn starts from the node or state the scenario run left
        the agent on, at the time the caller spoke then, with the variables
        the call started with plus those the run's own tool results and
        extractions set. Tool calls reach the real tool unless
        ``mock_tools_on_replay`` mocks them. A mocked one is answered from
        every tool result the call recorded, as for :meth:`run_turn`, and one
        with no recording fails the scenario run at that turn unless
        ``mock_tools_on_replay`` is ``"recorded-or-placeholder"`` or ``"recorded-or-live"``.

        When the scenario run ends or transfers the call before the recorded
        caller is done, it stops there and the run trace's
        ``retell.unplayed_turns`` metadata counts the caller turns left
        unsent. When the recorded call ended and the scenario run did not, it stops
        once the recorded caller turns run out. The caller's words never
        change to fit what the scenario run said, unless ``simulated_caller`` is
        set.

        With ``start_turn_index``, the turns before it are sent as recorded
        and the agent runs from that turn on, starting where the live call
        was: the recorded conversation with its tool calls, the node or state
        the agent was on, the time, and the variables as they stood then.

        Each turn is a ``turn <n>`` span under the root with its tool calls
        and knowledge base passages beneath it. The run's trace has the call
        id as its session id, the name "Retell call <call id>", and the
        ``retell.call_id``, ``retell.agent_id``, ``retell.agent_version``,
        ``retell.direction``, ``retell.turn_count`` (turns played),
        ``retell.call_ended``, ``bitfab.unrecorded_tools``, and
        ``bitfab.live_tools`` metadata. Only calls recorded by this SDK
        version or later can be run again; recording an older call again makes it
        runnable.

        Args:
            agent_version: The agent version to run, as for :meth:`run_turn`.
                Omitted, the call runs at the version that took it.
            agent_id: The agent to run, as for :meth:`run_turn`. Omitted, the
                call runs on the agent that took it.
            start_turn_index: The first turn the agent runs, numbered from 0
                as in ``retell.turn_index`` and the ``turn <n>`` spans.
                Omitted, the call runs from its start. The run's trace
                has it as ``retell.start_turn_index`` metadata, and the
                recorded turns before it are ``turn <n>`` spans with
                ``retell.recorded_turn`` metadata, not counted in
                ``retell.turn_count``. A call with no such turn fails its
                scenario run, as does a call recorded before this option
                existed (record it again). Not with ``simulated_caller=True``.
            simulated_caller: Have Retell's simulation testing play the
                caller, so the caller answers what the agent says in this run
                instead of repeating the recorded lines. The simulated caller
                is given everything said on the recorded call, starts with
                the caller's first recorded line, and says it doesn't know
                when asked for something the recording has no answer for. The
                call starts from the agent's own greeting, runs until the
                agent ends or transfers it or Retell stops it for going in
                circles (``retell.simulation_stopped`` metadata), and is
                marked with ``retell.simulated_caller`` metadata. Tool calls
                are still answered from the recording. Retell always runs MCP
                tools for real in a simulation, so an agent that has any is
                refused unless tools are left unmocked. Retell bills the
                simulated caller's turns to your account.

                Or pass your own function, sync or async, to play the caller
                yourself: ``my_caller(conversation, recorded_call)``. It is
                called each time it is the caller's turn and returns the
                caller's next line, or ``None`` to hang up. ``conversation``
                is what was said aloud in the scenario run so far, oldest first, as
                ``{"role", "content"}`` with role ``agent``, ``user`` (the
                caller) or ``transfer_target``. It starts with the recorded
                greeting, and is empty when the caller speaks first.
                ``recorded_call`` has the recorded call's ``call_id``,
                ``dynamic_variables``, ``messages`` (in the same shape),
                ``tool_calls``, and ``next_line``: what the recorded caller
                said at the turn with this number, as one string, or ``None``
                once they have no more lines. Returning ``next_line`` every
                time repeats the recorded caller; it is picked by turn number
                only, so it may not answer what the agent now says. With
                ``start_turn_index`` above 0, the starting turn keeps the
                recorded caller's words and your function is first called for
                the turn after it. Several runs can go at the same time, so keep no
                state between calls. An exception, or a return value that is
                neither a line nor ``None``, fails the scenario run, as does
                hanging up before saying anything. Turns run through the
                playground as recorded lines do, each at the time of the
                recorded caller turn with the same number, then at the last
                one's. The run's trace has the function's name as
                ``retell.simulated_caller_function`` metadata, what ended the
                call as ``retell.ended_by`` (``agent``, ``user`` when the
                function hung up, or ``turn_limit``), and a
                ``simulated_caller`` span for each call to the function.
            simulated_caller_model: The model that plays the caller, one of
                the models Retell offers, such as ``"gpt-4.1"``. Omitted,
                Retell picks it. Smaller models tend to repeat recorded lines
                that no longer fit. Only with
                ``simulated_caller=True``, not with your own function.
            simulated_caller_prompt: Adds to or replaces what Retell's
                simulated caller is told. Your function, sync or async, is
                called once for each scenario run as
                ``my_prompt(default_prompt, recorded_call)`` and returns the
                whole prompt. ``default_prompt`` is the one Bitfab wrote from
                this call: the caller's recorded lines with the questions they
                answered, then the rules for playing the caller.
                ``recorded_call`` is what a ``simulated_caller`` function gets,
                without ``next_line``. Return the default prompt with your text
                after it to add to it, or leave the default prompt out to
                replace it. A replaced prompt has none of our rules, and does
                not get our later fixes to them. An exception, or a return
                value that is not text or is empty, fails the scenario run
                before anything is sent to Retell. Only with
                ``simulated_caller=True``, not with your own function.
            simulated_caller_prompt_notes: Notes added to the default prompt of
                Retell's simulated caller, such as
                ``"You can only do mornings."``. The caller is told they win
                over its recorded lines. The same notes go to every call, and
                the prompt keeps our later fixes. Only with
                ``simulated_caller=True``, and not together with
                ``simulated_caller_prompt``, whose function returns the whole
                prompt.
            max_caller_turns: How many caller turns the agent answers before
                the scenario run stops the call, when your own function plays the
                caller. Recorded turns before ``start_turn_index`` don't
                count, and the starting turn does. Omitted, 30, or enough to
                repeat the rest of the recorded call when that is more. Only
                with a function as ``simulated_caller``.

        Returns:
            An async function taking the recorded whole-call input and
            returning ``messages`` (the whole new conversation),
            ``tool_calls`` (each tool call with its result), ``call_ended``,
            and ``final_node_id`` when the scenario run ended on a node.

        Raises:
            ValueError: When ``simulated_caller_model`` or
                ``simulated_caller_prompt`` is given without
                ``simulated_caller=True``, when ``simulated_caller_prompt`` is
                not a function, when ``simulated_caller_prompt_notes`` is
                empty, not text, or given without ``simulated_caller=True`` or
                with ``simulated_caller_prompt``, when ``start_turn_index`` is given
                with ``simulated_caller=True`` or is not a whole number from
                0, when ``max_caller_turns`` is given without a function or is
                below 1, or when ``simulated_caller`` is neither a bool nor a
                function.
        """
        _check_caller_prompt(simulated_caller, simulated_caller_prompt)
        _check_caller_prompt_notes(
            simulated_caller, simulated_caller_prompt, simulated_caller_prompt_notes
        )
        turn_limit = _checked_max_caller_turns(
            simulated_caller, simulated_caller_model, max_caller_turns
        )
        caller_function = simulated_caller if callable(simulated_caller) else None
        if start_turn_index is not None:
            if (
                not isinstance(start_turn_index, int)
                or isinstance(start_turn_index, bool)
                or start_turn_index < 0
            ):
                raise ValueError(
                    "run_call() takes start_turn_index as a whole number from 0, "
                    f"got {start_turn_index!r}."
                )
            if simulated_caller is True:
                raise ValueError(
                    "run_call() cannot take start_turn_index with "
                    "simulated_caller=True: Retell's simulation always starts a "
                    "call from its beginning. Leave out one of the two."
                )
        integration = self
        key = self.call_trace_function_key

        async def replay_call(started_with: Any) -> dict[str, Any]:
            state = integration._recorded_whole_call()
            target, version = _replay_target(state, key, agent_version, agent_id)
            caller_turns = list(state.get("caller_turns") or [])
            played = 0
            call_ended = False
            _label_replay_call_trace(state, target, version)
            if simulated_caller is True:
                return await integration._replay_with_simulated_caller(
                    state,
                    target,
                    version,
                    simulated_caller_model,
                    simulated_caller_prompt,
                    simulated_caller_prompt_notes,
                )
            if caller_function is not None:
                get_current_trace().set_metadata(
                    {
                        SIMULATED_CALLER_KEY: True,
                        SIMULATED_CALLER_FUNCTION_KEY: _function_name(caller_function),
                    }
                )
            if start_turn_index is not None:
                get_current_trace().set_metadata(
                    {START_TURN_INDEX_KEY: start_turn_index}
                )
            start = _call_start(state, key, start_turn_index)
            if caller_function is not None and start.index == 0:
                start = start._replace(conversation=state.get("opening") or [])
            conversation = list(start.conversation)
            integration._record_turns_before(start, caller_turns)
            recorded_turns_left = len(caller_turns) - start.index
            turns_to_play = (
                recorded_turns_left
                if caller_function is None
                else turn_limit
                or max(DEFAULT_MAX_CALLER_TURNS, recorded_turns_left + 1)
            )
            ended_by: str | None = None
            try:
                variables = await integration._variables_at_start(
                    start, state, target, version
                )
                while played < turns_to_play and not call_ended:
                    index = start.index + played
                    words_already_in = played == 0 and (
                        caller_function is None or start.index > 0
                    )
                    if caller_function is None or words_already_in:
                        caller_turn = caller_turns[index]
                    else:
                        line = await integration._next_caller_line(
                            caller_function, conversation, state, index
                        )
                        if line is None:
                            ended_by = "user"
                            break
                        caller_turn = {
                            "messages": [{"role": "user", "content": line}],
                            "timestamp": _time_of_caller_turn(
                                state, index, started_with
                            ),
                        }
                    if not words_already_in:
                        conversation.extend(caller_turn.get("messages") or [])
                    turn = await integration._replay_call_turn(
                        index,
                        caller_turn,
                        conversation,
                        {**state, "dynamic_variables": variables},
                        start,
                        target,
                        version,
                    )
                    conversation.extend(turn["replied"])
                    played += 1
                    call_ended = turn["call_ended"] or _ended_the_call(turn["replied"])
                    if call_ended:
                        ended_by = "agent"
                    elif played == turns_to_play:
                        ended_by = "turn_limit"
            finally:
                metadata: dict[str, Any] = {"retell.turn_count": played}
                if call_ended:
                    metadata[CALL_ENDED_KEY] = True
                if caller_function is None and played < turns_to_play:
                    metadata["retell.unplayed_turns"] = turns_to_play - played
                if caller_function is not None and ended_by is not None:
                    metadata[ENDED_BY_KEY] = ended_by
                get_current_trace().set_metadata(metadata)
            if caller_function is not None and played == 0:
                raise RuntimeError(
                    f"The simulated caller {_function_name(caller_function)} hung "
                    "up before saying anything, so the agent had nothing to answer."
                )
            return _replayed_call_output(conversation, call_ended)

        replay_call.__name__ = "run_call"
        replay_call._bitfab_trace_function_key = key  # type: ignore[attr-defined]
        return replay_call

    async def _variables_at_start(
        self,
        start: _CallStart,
        state: Mapping[str, Any],
        target: str,
        version: int | str | None,
    ) -> dict[str, str]:
        if start.index == 0:
            return state.get("dynamic_variables") or {}
        later_arguments, later_results = _tool_calls_after_caller(start.recorded_after)
        state_at_start: dict[str, Any] = {
            "messages": start.conversation,
            "dynamic_variables": state.get("dynamic_variables") or {},
            "collected_dynamic_variables": state.get("collected_dynamic_variables"),
            "tool_arguments_after_caller": later_arguments,
            "tool_results_after_caller": later_results,
        }
        settings = await self._settings_for(state_at_start, target, version)
        return self._replayed_variables(state_at_start, settings)

    def _record_turns_before(
        self, start: _CallStart, caller_turns: list[dict[str, Any]]
    ) -> None:
        bounds = _turn_bounds(start.recorded, False)
        for index, (first, end, _) in enumerate(bounds):
            self._record_turn_before(
                index, caller_turns[index], start.recorded[first:end]
            )

    def _record_turn_before(
        self,
        index: int,
        caller_turn: Mapping[str, Any],
        produced: list[dict[str, Any]],
    ) -> None:
        key = self.call_trace_function_key

        @self._client._integration_span(
            key,
            name=f"turn {index}",
            type="agent",
            capture_when="nested",
            instrumentation=INSTRUMENTATION,
        )
        def recorded_turn(_user_input: str) -> dict[str, Any]:
            get_current_span().set_metadata({RECORDED_TURN_KEY: True})
            for tool_call in _recorded_tool_results(produced):
                self._record_tool_call(tool_call, key)
            return {
                **_output_of(produced),
                "interrupted": bool(caller_turn.get("interrupted")),
            }

        with _span_mocks_off():
            recorded_turn(_caller_words(caller_turn))

    async def _next_caller_line(
        self,
        caller_function: SimulatedCaller,
        conversation: list[dict[str, Any]],
        state: Mapping[str, Any],
        index: int,
    ) -> str | None:
        @self._client._integration_span(
            self.call_trace_function_key,
            name=SIMULATED_CALLER_SPAN,
            type="custom",
            capture_when="nested",
            instrumentation=INSTRUMENTATION,
        )
        async def simulated_caller(said: list[dict[str, Any]]) -> str | None:
            line = await _settled(
                caller_function(
                    copy.deepcopy(said), recorded_call_for_caller(state, index)
                )
            )
            if line is None or (isinstance(line, str) and line.strip()):
                return line
            raise ValueError(
                f"The simulated caller {_function_name(caller_function)} must "
                "return the caller's next line as text, or None to hang up, got "
                f"{line!r}."
            )

        with _span_mocks_off():
            return await simulated_caller(said_aloud(conversation))

    async def _replay_call_turn(
        self,
        index: int,
        caller_turn: Mapping[str, Any],
        conversation: list[dict[str, Any]],
        state: Mapping[str, Any],
        start: _CallStart,
        target: str,
        version: int | str | None,
    ) -> dict[str, Any]:
        recorded_tools = state.get("tool_results") or []
        replayed_from = len(start.conversation) if start.index else 0
        turn_state: dict[str, Any] = {
            "messages": conversation[replayed_from:],
            "dynamic_variables": state.get("dynamic_variables") or {},
            "tool_results": recorded_tools,
        }
        if isinstance(caller_turn.get("timestamp"), int):
            turn_state["timestamp"] = caller_turn["timestamp"]
        settings = await self._settings_for(turn_state, target, version)
        recorded_results = _recorded_results(state, settings)
        earlier_messages = list(conversation)
        request = self._playground_request(
            earlier_messages,
            _where_the_agent_was(conversation),
            results_not_yet_given(
                recorded_results,
                _recorded_tool_results(conversation),
                settings.unchosen_arguments,
            ),
            _next_results(
                recorded_results,
                earlier_messages,
                self._mock_tools(),
                settings.unchosen_arguments,
            ),
            settings,
            version,
            self._replayed_variables(turn_state, settings),
        )
        produced, answer = await self._completion(target, request)
        self._record_replayed_call_turn(
            index,
            _caller_words(caller_turn),
            produced,
            answer,
            recorded_results,
            settings.unchosen_arguments,
            request.get("tool_mocks", []),
            earlier_messages,
        )
        return {
            "replied": _playground_messages(produced),
            "call_ended": bool(answer.get("call_ended")),
        }

    def _record_replayed_call_turn(
        self,
        index: int,
        caller_words: str,
        produced: list[dict[str, Any]],
        answer: Mapping[str, Any],
        recorded_tools: list[dict[str, Any]],
        unchosen_arguments: Mapping[str, list[str]],
        tool_mocks: list[dict[str, Any]],
        earlier_messages: list[dict[str, Any]],
    ) -> None:
        key = self.call_trace_function_key

        @self._client._integration_span(
            key,
            name=f"turn {index}",
            type="agent",
            capture_when="nested",
            instrumentation=INSTRUMENTATION,
        )
        def replayed_turn(_user_input: str) -> dict[str, Any]:
            self._record_replayed_reply(
                caller_words,
                produced,
                answer,
                recorded_tools,
                unchosen_arguments,
                tool_mocks,
                earlier_messages,
                key,
            )
            return _output_of(produced)

        with _span_mocks_off():
            replayed_turn(caller_words)

    async def _replay_with_simulated_caller(
        self,
        state: dict[str, Any],
        target: str,
        version: int | str | None,
        caller_model: str | None,
        prompt_function: SimulatedCallerPrompt | None,
        notes: str | None,
    ) -> dict[str, Any]:
        trace = get_current_trace()
        trace.set_metadata({SIMULATED_CALLER_KEY: True})
        run, tests, settings, tool_mocks = await self._simulated_run(
            state, target, version, caller_model, prompt_function, notes
        )
        snapshot = await self._transcript_snapshot(tests, run)
        explanation = str(run.get("result_explanation") or "no reason given")
        failed = run.get("status") == "error"
        stopped_in_a_loop = _stopped_for_looping(run)
        entries, messages = _call_messages(
            {"transcript_with_tool_calls": snapshot.get("transcript")}
        )
        said_count = len(messages)
        messages = (
            without_restarted_call(messages)
            if stopped_in_a_loop
            else without_call_started_over(messages)
        )
        entries = entries[: len(messages)]
        caller_restarted = not stopped_in_a_loop and len(messages) < said_count
        call_ended = (
            bool(snapshot.get("callEnded")) and not caller_restarted
        ) or _ended_the_call(messages)
        recorded_tools = _recorded_results(state, settings)
        played = 0
        heard_through = -1
        try:
            for start, end, caller_index in _turn_bounds(messages, True):
                caller_lines = messages[heard_through + 1 : caller_index + 1]
                self._record_replayed_call_turn(
                    played,
                    " ".join(_spoken_by("user", caller_lines)),
                    entries[start:end],
                    {},
                    recorded_tools,
                    settings.unchosen_arguments,
                    tool_mocks,
                    entries[:start],
                )
                heard_through = caller_index
                played += 1
        finally:
            metadata: dict[str, Any] = {"retell.turn_count": played}
            if call_ended:
                metadata[CALL_ENDED_KEY] = True
            if stopped_in_a_loop:
                metadata[SIMULATION_STOPPED_KEY] = explanation
            elif caller_restarted:
                metadata[SIMULATION_STOPPED_KEY] = _CALLER_RESTARTED
            trace.set_metadata(metadata)
        if failed and not stopped_in_a_loop:
            raise RuntimeError(f"Retell's simulation failed: {explanation}")
        if played == 0:
            raise RuntimeError(
                "Retell's simulation ended before the simulated caller spoke: "
                f"{explanation}"
            )
        return _replayed_call_output(messages, call_ended)

    async def _transcript_snapshot(
        self, tests: Any, run: dict[str, Any]
    ) -> dict[str, Any]:
        def with_transcript(value: Any) -> dict[str, Any] | None:
            snapshot = _as_dict(value or {})
            transcript = snapshot.get("transcript")
            return snapshot if isinstance(transcript, list) and transcript else None

        snapshot = with_transcript(run.get("transcript_snapshot"))
        if snapshot is not None:
            return snapshot
        job_id = run.get("test_case_job_id")
        if job_id and callable(getattr(tests, "get_test_run", None)):
            fetched = _as_dict(await _settled(tests.get_test_run(job_id)))
            snapshot = with_transcript(fetched.get("transcript_snapshot"))
            if snapshot is not None:
                return snapshot
        if run.get("status") == "error" and not _stopped_for_looping(run):
            return {}
        raise RuntimeError(
            f"Retell finished simulation run {job_id or '(no id)'} (status "
            f"{run.get('status')}) but returned no transcript, so there is "
            "nothing to record. Running the scenario again usually works."
        )

    async def _simulated_run(
        self,
        state: dict[str, Any],
        target: str,
        version: int | str | None,
        caller_model: str | None,
        prompt_function: SimulatedCallerPrompt | None,
        notes: str | None,
    ) -> tuple[dict[str, Any], Any, _AgentSettings, list[dict[str, Any]]]:
        caller_turns = state.get("caller_turns") or []
        if not any(_spoken_by("user", t["messages"]) for t in caller_turns):
            raise ValueError(
                "The recorded caller never spoke, so there is no caller to simulate."
            )
        caller_prompt = await _chosen_caller_prompt(state, prompt_function, notes)
        settings = await self._agent_settings(target, version, reread_unread=True)
        if settings.response_engine is None:
            raise RuntimeError(
                f"Retell cannot simulate a call to agent {target}: it needs an "
                "agent Bitfab can read that runs on a Retell LLM or a "
                "conversation flow."
            )
        mock_tools = self._mock_tools()
        if settings.uses_mcp and mock_tools is not False:
            raise RuntimeError(
                f"The Retell agent {target} has MCP tools, which Retell's "
                "simulation always runs for real, so Bitfab cannot answer them "
                "from the recording. Run without simulated_caller, or pass "
                "mock_tools_on_replay=False to run every tool for real."
            )
        first_turn: dict[str, Any] = {
            "messages": state.get("opening") or [],
            "dynamic_variables": state.get("dynamic_variables") or {},
            "timestamp": caller_turns[0].get("timestamp"),
        }
        recorded_results = _recorded_results(state, settings)
        test_case: dict[str, Any] = {
            "name": f"Bitfab scenario run of {state.get('call_id') or 'a call'}",
            "response_engine": settings.response_engine,
            "user_prompt": caller_prompt,
            "metrics": [SIMULATION_METRIC],
            "dynamic_variables": self._replayed_variables(first_turn, settings),
            "tool_mocks": tool_mocks_for(
                recorded_results,
                mock_tools,
                settings.unchosen_arguments,
                settings.outcome_tools,
                _next_results(
                    recorded_results, [], mock_tools, settings.unchosen_arguments
                ),
            ),
        }
        if caller_model is not None:
            test_case["llm_model"] = caller_model
        tests = self._retell().tests
        created = _as_dict(
            await _settled(tests.create_test_case_definition(**test_case))
        )
        test_case_id = created["test_case_definition_id"]
        if created.get("llm_model"):
            get_current_trace().set_metadata(
                {"retell.simulated_caller_model": str(created["llm_model"])}
            )
        try:
            batch = _as_dict(
                await _settled(
                    tests.create_batch_test(
                        test_case_definition_ids=[test_case_id],
                        response_engine=settings.response_engine,
                    )
                )
            )
            run = await self._finished_run(tests, batch["test_case_batch_job_id"])
            return run, tests, settings, test_case["tool_mocks"]
        finally:
            await self._delete_test_case(tests, test_case_id)

    async def _finished_run(self, tests: Any, batch_id: str) -> dict[str, Any]:
        deadline = time.monotonic() + SIMULATION_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            listed = _as_dict(await _settled(tests.list_test_runs(batch_id)))
            for run in _readable_entries(listed.get("items") or []):
                if run.get("status") not in _UNFINISHED_RUN_STATUSES:
                    return run
            await asyncio.sleep(SIMULATION_POLL_SECONDS)
        raise RuntimeError(
            f"Retell's simulation {batch_id} did not finish within "
            f"{SIMULATION_TIMEOUT_SECONDS // 60} minutes."
        )

    async def _delete_test_case(self, tests: Any, test_case_id: str) -> None:
        try:
            await _settled(tests.delete_test_case_definition(test_case_id))
        except Exception as error:
            warn_once(
                f"retell-simulation-cleanup:{self._trace_function_key}",
                f"Bitfab could not delete the test case {test_case_id} it made in "
                f"Retell for a simulated call ({error}). It is safe to delete by "
                "hand.",
            )
