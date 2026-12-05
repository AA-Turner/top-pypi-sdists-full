"""Retell.ai voice agents: record each agent turn of a call and replay one turn.

Retell runs the agent's model on its own servers (a Retell LLM or a
conversation flow agent), so there is no function in the customer's code to
trace while a call happens. ``record_call`` reads a call once it has ended and
records each agent turn as its own trace, and ``run_turn`` produces one turn
again through Retell's stateless playground completion
(``POST /agent-playground-completion/{agent_id}``) at the recorded agent
version or at another one, such as a draft holding a prompt change.

Custom LLM agents (Retell sends each turn to the customer's own WebSocket
server) do not need this integration: trace the function that answers a
``response_required`` event with ``@client.trace`` and replay it as usual.

This API may change before it is stable.
"""

from __future__ import annotations

import contextvars
import inspect
import json
import os
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from bitfab.client import get_current_span, get_current_trace
from bitfab.constants import INTEGRATION_FIXTURES_KEY, _replay_context
from bitfab.integration_fixture import create_integration_fixture_context
from bitfab.payload_budget import MAX_SPAN_CARRIER_BYTES, byte_length
from bitfab.warn_once import warn_once

INSTRUMENTATION = "retell"
HISTORY_BUDGET_BYTES = int(MAX_SPAN_CARRIER_BYTES * 0.7)
UNRECORDED_TOOL_OUTPUT = json.dumps(
    {
        "error": (
            "This tool call was not made in the recorded call, so Bitfab "
            "replay has no result for it and did not run the real tool."
        )
    }
)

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
    """The name the call state a turn replays from is recorded under."""
    return f"retell-call:{trace_function_key}"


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


def _parse_arguments(arguments: Any) -> Any:
    if not isinstance(arguments, str):
        return arguments
    try:
        return json.loads(arguments)
    except ValueError:
        return arguments


def turn_output(
    messages: list[str], tool_calls: list[dict[str, Any]], interrupted: bool
) -> dict[str, Any]:
    """A turn's output: what the agent said, the tools it called, and whether
    the caller cut it off."""
    return {"messages": messages, "toolCalls": tool_calls, "interrupted": interrupted}


def _output_of(entries: list[Mapping[str, Any]]) -> dict[str, Any]:
    messages = [
        e["content"]
        for e in entries
        if e.get("role") == "agent" and isinstance(e.get("content"), str)
    ]
    tool_calls = [
        {"name": e.get("name"), "arguments": _parse_arguments(e.get("arguments"))}
        for e in entries
        if e.get("role") == "tool_call_invocation"
    ]
    interrupted = any(_was_interrupted(e) for e in entries if e.get("role") == "agent")
    return turn_output(messages, tool_calls, interrupted)


def _recorded_tool_results(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    invocations: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []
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
            "arguments": _parse_arguments(invocation.get("arguments")),
            "output": m.get("content", ""),
        }
        if "successful" in m:
            result["successful"] = m["successful"]
        results.append(result)
    return results


def _where_the_agent_was(history: list[dict[str, Any]]) -> dict[str, str]:
    position: dict[str, str] = {}
    for m in history:
        if m["role"] == "node_transition" and m.get("new_node_id"):
            position["current_node_id"] = m["new_node_id"]
        elif m["role"] == "state_transition" and m.get("new_state_name"):
            position["current_state"] = m["new_state_name"]
    return position


def _string_variables(variables: Any) -> dict[str, str]:
    if not isinstance(variables, Mapping):
        return {}
    return {
        str(k): v if isinstance(v, str) else json.dumps(v)
        for k, v in variables.items()
        if v is not None
    }


def most_recent_messages_within_budget(
    messages: list[dict[str, Any]], budget: int = HISTORY_BUDGET_BYTES
) -> tuple[list[dict[str, Any]], int]:
    """The most recent messages whose serialized size fits ``budget``, and
    how many older ones were left out."""
    kept: list[dict[str, Any]] = []
    used = 0
    for message in reversed(messages):
        size = byte_length(json.dumps(message, default=str))
        if used + size > budget:
            break
        kept.append(message)
        used += size
    kept.reverse()
    return kept, len(messages) - len(kept)


def _last_caller_index(messages: list[dict[str, Any]], before: int) -> int | None:
    for j in range(before - 1, -1, -1):
        if messages[j]["role"] in _CALLER_SIDE_ROLES:
            return j
    return None


def call_to_turns(call: Any) -> list[dict[str, Any]]:
    """Split a finished Retell call into the agent's turns.

    ``call`` is a call object (from ``retell.call.retrieve(call_id)`` or a
    dict of one) or a ``call_ended`` / ``call_analyzed`` webhook payload.

    A turn is everything the agent does after the caller speaks, until the
    caller speaks again: utterances, tool calls and their results, node
    moves. A stretch with no utterance and no tool call is not a turn, and
    neither is a greeting before the caller first speaks. Each turn is
    ``{"index", "user_input", "state", "output"}``: ``user_input`` is the
    caller's words the agent answered, ``state`` is what Retell needs to
    produce the turn again (the agent id and version, the dynamic variables,
    the conversation before the caller's words in playground message shape,
    the node or state the agent was on, and every tool result the call
    recorded), and ``output`` is what the agent did. Word timings and key
    presses are left out, since the playground takes neither.
    """
    data = _unwrap_call(call)
    raw_entries = (
        data.get("transcript_with_tool_calls") or data.get("transcript_object") or []
    )
    pairs = [
        (entry, message)
        for entry, message in (
            (e, _to_playground_message(e)) for e in (_as_dict(r) for r in raw_entries)
        )
        if message is not None
    ]
    messages = [message for _, message in pairs]
    tool_results = _recorded_tool_results(messages)
    dynamic_variables = _string_variables(data.get("retell_llm_dynamic_variables"))

    turns: list[dict[str, Any]] = []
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
        caller = messages[caller_index]
        state: dict[str, Any] = {
            "call_id": data.get("call_id"),
            "agent_id": data.get("agent_id"),
            "agent_version": data.get("agent_version"),
            "dynamic_variables": dynamic_variables,
            "messages": messages[:caller_index],
            **_where_the_agent_was(messages[:start]),
            "tool_results": tool_results,
        }
        if caller["role"] != "user":
            state["caller_role"] = caller["role"]
        turns.append(
            {
                "index": len(turns),
                "user_input": caller.get("content", ""),
                "state": state,
                "output": _output_of([entry for entry, _ in pairs[start:i]]),
            }
        )
    return turns


def tool_mocks_for(
    tool_results: list[dict[str, Any]],
    mock_tools: bool | list[str] | tuple[str, ...] = True,
) -> list[dict[str, Any]]:
    """Playground tool mocks that answer tool calls from the recording.

    For each mocked tool: one mock per recorded call matching its arguments,
    then one answering any arguments with that tool's first recorded result,
    or with :data:`UNRECORDED_TOOL_OUTPUT` when the call never used it.
    ``mock_tools=True`` mocks every tool and ends with a catch-all for tools
    the call never used; ``False`` returns no mocks, so every tool call
    reaches the real tool; a list or tuple mocks only the tools it names.
    """
    if mock_tools is False:
        return []
    named = None if mock_tools is True else set(mock_tools)
    mocks: list[dict[str, Any]] = []
    first_result_by_tool: dict[str, dict[str, Any]] = {}
    for result in tool_results:
        name = result.get("name")
        if not name or (named is not None and name not in named):
            continue
        first_result_by_tool.setdefault(name, result)
        if isinstance(result.get("arguments"), Mapping):
            mocks.append(
                {
                    "tool_name": name,
                    "input_match_rule": {
                        "type": "partial_match",
                        "args": result["arguments"],
                    },
                    "output": result.get("output", ""),
                }
            )
    for name, result in first_result_by_tool.items():
        mocks.append(
            {
                "tool_name": name,
                "input_match_rule": {"type": "any"},
                "output": result.get("output", ""),
            }
        )
    if named is None:
        mocks.append(
            {"input_match_rule": {"type": "any"}, "output": UNRECORDED_TOOL_OUTPUT}
        )
        return mocks
    for name in sorted(named - set(first_result_by_tool)):
        mocks.append(
            {
                "tool_name": name,
                "input_match_rule": {"type": "any"},
                "output": UNRECORDED_TOOL_OUTPUT,
            }
        )
    return mocks


def _record_state(trace_function_key: str, turn: dict[str, Any]) -> None:
    state = dict(turn["state"])
    kept, dropped = most_recent_messages_within_budget(state["messages"])
    if dropped:
        warn_once(
            f"retell-conversation-too-large:{trace_function_key}",
            f'The conversation before a "{trace_function_key}" turn is more than '
            f"one span can carry, so Bitfab recorded only its most recent "
            f"{len(kept)} of {len(state['messages'])} messages. A replay of that "
            "turn starts from those.",
        )
        state["messages"] = kept
        state["droppedMessages"] = dropped
    get_current_span().add_context(
        create_integration_fixture_context(call_fixture_name(trace_function_key), state)
    )


def _label_trace(turn: dict[str, Any]) -> None:
    trace = get_current_trace()
    state = turn["state"]
    call_id = state.get("call_id")
    metadata: dict[str, Any] = {"retell.turn_index": turn["index"]}
    if call_id:
        trace.set_session_id(str(call_id))
        trace.set_name(f"Retell call {call_id}, turn {turn['index']}")
        metadata["retell.call_id"] = str(call_id)
    if state.get("agent_id"):
        metadata["retell.agent_id"] = str(state["agent_id"])
    if state.get("agent_version") is not None:
        metadata["retell.agent_version"] = str(state["agent_version"])
    trace.set_metadata(metadata)


def _refuse_unrecorded_tool_calls(produced: list[dict[str, Any]]) -> None:
    names = {
        m.get("tool_call_id"): m.get("name")
        for m in produced
        if m.get("role") == "tool_call_invocation"
    }
    for m in produced:
        if (
            m.get("role") == "tool_call_result"
            and m.get("content") == UNRECORDED_TOOL_OUTPUT
        ):
            name = names.get(m.get("tool_call_id")) or "a tool"
            raise RuntimeError(
                f'No recorded Retell tool result for "{name}"; refusing to run '
                "the live tool during replay."
            )


class BitfabRetellIntegration:
    """Experimental recording and per-turn replay for Retell.ai voice agents.

    Get one with ``client.get_retell_integration(trace_function_key)``. This
    API may change before it is stable.
    """

    def __init__(
        self,
        *,
        client: Any,
        trace_function_key: str,
        retell_client: Any = None,
        mock_tools_on_replay: bool | list[str] | tuple[str, ...] = True,
    ) -> None:
        self._client = client
        self._trace_function_key = trace_function_key
        self._retell_client = retell_client
        self._mock_tools_on_replay = mock_tools_on_replay

    def record_call(self, call: Any) -> int:
        """Record each agent turn of a finished call as its own trace.

        ``call`` is a call object (``retell.call.retrieve(call_id)``) or a
        ``call_ended`` / ``call_analyzed`` webhook payload. Each turn is a
        replayable root ``agent`` span whose input is what the caller said
        and whose output is the agent's reply messages, tool calls, and
        whether the caller interrupted it. The conversation before the turn,
        the agent id and version, the dynamic variables, and the call's tool
        results are kept on the root for replay. The turns of one call share
        the call id as their session id, and each trace is named for its call
        and turn. Each turn is its own trace even when called inside another
        traced function. Retell is never called. Nothing is sent when client
        capture is off. Returns the number of turns recorded.
        """
        turns = call_to_turns(call)
        for turn in turns:
            contextvars.Context().run(self._record_turn, turn)
        return len(turns)

    def _record_turn(self, turn: dict[str, Any]) -> None:
        key = self._trace_function_key

        @self._client._integration_span(
            key, name=key, type="agent", instrumentation=INSTRUMENTATION
        )
        def turn_root(_user_input: str) -> dict[str, Any]:
            _label_trace(turn)
            _record_state(key, turn)
            return turn["output"]

        turn_root(turn["user_input"])

    def _retell(self) -> Any:
        if self._retell_client is not None:
            return self._retell_client
        try:
            from retell import Retell
        except ImportError as e:
            raise ImportError(
                "Replaying a Retell turn needs retell-sdk: "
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

    def _mock_tools(self) -> bool | list[str] | tuple[str, ...]:
        strategy = (_replay_context.get() or {}).get("mock_strategy")
        if strategy == "none":
            return False
        if strategy == "all":
            return True
        return self._mock_tools_on_replay

    def _recorded_state(self) -> dict[str, Any]:
        replay_context = _replay_context.get()
        if replay_context is None:
            raise RuntimeError(
                "The function run_turn() returns only runs inside a replay: pass "
                f'it to client.replay("{self._trace_function_key}", ...).'
            )
        fixtures = replay_context.get(INTEGRATION_FIXTURES_KEY) or {}
        state = fixtures.get(call_fixture_name(self._trace_function_key))
        if not isinstance(state, dict):
            raise RuntimeError(
                f'This "{self._trace_function_key}" trace has no recorded Retell '
                "call state, so record_call did not record it and it cannot "
                "replay through Retell."
            )
        if state.get("droppedMessages"):
            warn_once(
                f"retell-replay-conversation-trimmed:{self._trace_function_key}",
                f'A replayed "{self._trace_function_key}" turn had a conversation '
                "too large to record in full, so it replays with only the most "
                f"recent {len(state.get('messages') or [])} messages.",
            )
        return state

    def _playground_request(
        self, state: dict[str, Any], user_input: str, agent_version: int | str | None
    ) -> dict[str, Any]:
        caller = {"role": state.get("caller_role") or "user", "content": user_input}
        request: dict[str, Any] = {
            "messages": [*(state.get("messages") or []), caller],
            "dynamic_variables": state.get("dynamic_variables") or {},
        }
        mocks = tool_mocks_for(state.get("tool_results") or [], self._mock_tools())
        if mocks:
            request["tool_mocks"] = mocks
        version = (
            agent_version if agent_version is not None else state.get("agent_version")
        )
        if version is not None:
            request["version"] = version
        for position in ("current_node_id", "current_state"):
            if state.get(position):
                request[position] = state[position]
        return request

    def run_turn(
        self, *, agent_version: int | str | None = None
    ) -> Callable[[str], Awaitable[dict[str, Any]]]:
        """Build the function that replays one recorded turn.

        Pass what it returns to ``client.replay(trace_function_key, ...)`` or
        register it in a ``ReplayRegistry``. For each recorded turn it sends
        the conversation recorded before the turn, plus the caller's words,
        to Retell's playground completion, which runs the agent for one reply
        and saves nothing. Tool calls return their recorded results without
        reaching the real tool (configure with ``mock_tools_on_replay``;
        ``client.replay(..., mock="all")`` mocks every tool regardless); a
        mocked tool call with no recording fails the replay item. Works with a ``retell.Retell`` or
        ``retell.AsyncRetell`` client.

        Args:
            agent_version: The agent version to run, such as a draft holding a
                prompt change: a version number or a tag such as ``"prod"``.
                Omitted, each turn runs at the version that took its call.

        Returns:
            An async function taking the recorded caller input and returning
            the reply messages, tool calls, and ``interrupted`` (always False,
            since a replay has no caller to interrupt).
        """
        integration = self
        key = self._trace_function_key

        async def replay_turn(user_input: str) -> dict[str, Any]:
            state = integration._recorded_state()
            agent_id = state.get("agent_id")
            if not agent_id:
                raise ValueError(
                    f'The recorded "{key}" turn has no agent_id, so Bitfab cannot '
                    "tell Retell which agent to run."
                )
            request = integration._playground_request(state, user_input, agent_version)
            response = integration._retell().playground.completion(agent_id, **request)
            if inspect.isawaitable(response):
                response = await response
            produced = [_as_dict(m) for m in _as_dict(response).get("messages") or []]
            _refuse_unrecorded_tool_calls(produced)
            return _output_of(produced)

        replay_turn.__name__ = "run_turn"
        replay_turn._bitfab_trace_function_key = key  # type: ignore[attr-defined]
        return replay_turn
