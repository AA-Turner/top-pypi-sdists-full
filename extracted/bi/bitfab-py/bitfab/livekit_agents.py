from __future__ import annotations

import asyncio
import contextlib
import contextvars
import functools
import inspect
import json
import logging
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Union

from google.protobuf import json_format
from livekit.agents import Agent, AgentSession, RunContext, ToolError, get_job_context
from livekit.agents import llm as lk_llm
from livekit.agents.metrics import LLMMetrics
from livekit.agents.simulation import SimulationContext
from livekit.agents.testing import fake_job_context
from livekit.agents.types import ATTRIBUTE_SIMULATOR_DISPATCH
from livekit.agents.voice.events import CloseReason
from livekit.agents.voice.run_result import (
    ChatMessageEvent,
    FunctionCallEvent,
    RunResult,
    mock_tools,
)
from livekit.protocol import agent_simulation

from bitfab import subtree
from bitfab.cache_write_tokens import cache_write_tokens
from bitfab.client import (
    CurrentSpan,
    _active_trace_function_key,
    _enclosing_trace_function_keys,
    _get_span_stack,
    _span_stack,
    _trace_root_span_context,
    get_current_span,
    get_current_trace,
)
from bitfab.constants import INTEGRATION_FIXTURES_KEY, _replay_context
from bitfab.function_signature import RUNS_ELSEWHERE_ATTRIBUTE
from bitfab.http import flush_traces
from bitfab.integration_fixture import (
    create_integration_fixture_context,
    has_integration_fixture,
)
from bitfab.livekit_import import (
    HANDOFF_MARKER,
    CallInputs,
    ImportedCall,
    ImportedToolCall,
    ImportedTurn,
    call_inputs,
    call_output,
    checked_agent_expectations,
    checked_call_direction,
    content_hash,
    job_metadata_text,
    read_report,
    recorded_tool_error,
    tool_recording,
)
from bitfab.livekit_redaction import LiveKitRedactor
from bitfab.livekit_simulate import (
    MAX_CONCURRENT_SCENARIOS,
    REPLAY_USERDATA_KEY,
    AdaptScenario,
    SimulationMode,
    build_livekit_simulate_launcher,
    recorded_call_scenario,
    sandbox_settings_for_job,
)
from bitfab.livekit_usage import realtime_usage_context
from bitfab.livekit_verdicts import given_expectations
from bitfab.mock_matching import MATCHER, answers_from_recording, model_arguments
from bitfab.mock_override import SpanNodeMeta
from bitfab.redact_text import RedactedError
from bitfab.replay import (
    ReplayConcurrency,
    ReplayItem,
    ReplayResult,
    _original_span_id,
    execute_replay_item_async,
    serialize_replay_item,
)
from bitfab.replay_failures import MissingRecordingError
from bitfab.stable_ids import stable_ids, stable_uuid
from bitfab.stream_finalization import StreamFinalizationError
from bitfab.timestamp import RecordedClock, recorded_clock
from bitfab.unrecorded_tools import (
    NEXT_RECORDED,
    RECORDED_OR_LIVE,
    MockToolsOnReplay,
    ToolFallback,
    checked_mock_tools,
    fails_when_unrecorded,
    fallback_for_tool,
    mocks_tool,
    no_recorded_result,
    placeholder_when_unrecorded,
)
from bitfab.voice_turn import (
    most_recent_within_budget,
    parse_json,
    turn_output,
    turn_trace_name,
)
from bitfab.warn_once import warn_once

INSTRUMENTATION = "livekit-agents"
_INSTRUCTIONS_ID_PREFIX = "lk.agent_task.instructions"
_RECORDER_ATTRIBUTE = "_bitfab_livekit_recorder"
_REPORTS_USAGE_ATTRIBUTE = "_bitfab_livekit_reports_usage"
_LIVEKIT_TASK_INFO = "__livekit_agents_activity_task"
USER_LATENCY_FIELDS = (
    "transcription_delay",
    "end_of_turn_delay",
    "on_user_turn_completed_delay",
)
REPLY_LATENCY_FIELDS = ("llm_node_ttft", "tts_node_ttfb", "e2e_latency")
RUN_CALL_SIMULATION_RUN_ID = "bitfab-run-call"
REPLAY_DELIVERY_TIMEOUT_SECONDS = 60.0
logger = logging.getLogger(__name__)

SIMULATED_USER_SPAN_NAME = "simulated_user"
HANG_UP_TOOL_NAME = "hang_up"
CALL_STARTED_NOTE = "(The call has connected. You speak first.)"
ENDED_BY_CLOSE_REASON = {
    CloseReason.PARTICIPANT_DISCONNECTED: "user",
    CloseReason.ERROR: "error",
}
SIMULATED_USER_PROMPT = """You are the other person in a conversation with a voice agent, in a test of that agent. Play this part:

{instructions}

Reply with only the words you say next, as you would say them aloud, with no labels, stage directions, or descriptions of tone. When the conversation is over for you, say any last words and call hang_up in the same reply. Do not hang up while you still have something to say."""

TurnScope = list[tuple[ContextVar[Any], Any]]
Builder = Callable[[], Union[Any, Awaitable[Any]]]


@dataclass
class _NodeRequests:
    model: Any
    metrics: list[Any] = field(default_factory=list)


_node_requests: ContextVar[_NodeRequests | None] = ContextVar(
    "bitfab_livekit_node_requests", default=None
)


def _current_turn_scope() -> TurnScope:
    return [
        (_span_stack, list(_get_span_stack())),
        (_enclosing_trace_function_keys, _enclosing_trace_function_keys.get()),
        (subtree._session, subtree._session.get()),
        (subtree._open, subtree._open.get()),
    ]


def history_fixture_name(trace_function_key: str) -> str:
    return f"livekit-chat:{trace_function_key}"


def _is_instructions(item: dict[str, Any]) -> bool:
    item_id = item.get("id")
    return isinstance(item_id, str) and item_id.startswith(_INSTRUCTIONS_ID_PREFIX)


def _chat_items(chat_ctx: lk_llm.ChatContext) -> list[dict[str, Any]]:
    data = chat_ctx.to_dict(
        exclude_audio=True,
        exclude_image=True,
        exclude_timestamp=True,
        exclude_metrics=True,
        exclude_config_update=True,
    )
    return [item for item in data["items"] if not _is_instructions(item)]


def _items_before(items: list[dict[str, Any]], item_id: str) -> list[dict[str, Any]]:
    for index, item in enumerate(items):
        if item.get("id") == item_id:
            return items[:index]
    return items


def _last_user_message(chat_ctx: lk_llm.ChatContext) -> lk_llm.ChatMessage | None:
    for item in reversed(chat_ctx.items):
        if getattr(item, "type", None) == "message" and item.role == "user":
            return item
        if getattr(item, "type", None) == "message" and item.role == "assistant":
            return None
    return None


def _recorded_room() -> dict[str, str] | None:
    job_context = get_job_context(required=False)
    room = job_context.job.room if job_context is not None else None
    if room is None or not room.sid:
        return None
    return {"sid": room.sid, "name": room.name}


def _job_metadata(redactor: LiveKitRedactor) -> dict[str, str]:
    job_context = get_job_context(required=False)
    if job_context is None:
        return {}
    metadata = {"livekit.job_id": job_context.job.id} if job_context.job.id else {}
    room = _recorded_room()
    if room is not None:
        metadata["livekit.room_sid"] = room["sid"]
        metadata["livekit.room_name"] = redactor.value(room["name"], "job")
    return metadata


def _room_metadata(redactor: LiveKitRedactor) -> dict[str, str]:
    if _replay_context.get() is not None:
        return {}
    return _job_metadata(redactor)


def _recorded_job() -> dict[str, Any] | None:
    job_context = get_job_context(required=False)
    if job_context is None or _replay_context.get() is not None:
        return None
    job: dict[str, Any] = {
        "id": job_context.job.id,
        "metadata": job_context.job.metadata,
    }
    room = _recorded_room()
    if room is not None:
        job["room"] = room
    return job


OUTBOUND_CALL_ATTRIBUTES = ("lk.sip.answerTime", "lk.connector.answerTime")
INBOUND_CALL_ATTRIBUTES = (
    "sip.ruleID",
    "lk.sip.inviteTime",
    "lk.connector.requestTime",
)


def _participant_call_direction(attributes: Mapping[str, Any]) -> str | None:
    if any(name in attributes for name in OUTBOUND_CALL_ATTRIBUTES):
        return "outbound"
    if any(name in attributes for name in INBOUND_CALL_ATTRIBUTES):
        return "inbound"
    return None


def _room_call_direction() -> str | None:
    job_context = get_job_context(required=False)
    if job_context is None or _replay_context.get() is not None:
        return None
    try:
        participants = list(job_context.room.remote_participants.values())
    except (AttributeError, RuntimeError):
        return None
    for participant in participants:
        attributes = getattr(participant, "attributes", None)
        if isinstance(attributes, Mapping):
            direction = _participant_call_direction(attributes)
            if direction is not None:
                return direction
    return None


def _checked_replay_userdata(value: Any) -> dict[str, Any] | None:
    try:
        plain = dict(value) if isinstance(value, Mapping) else value
        checked = json.loads(json.dumps(plain, allow_nan=False))
    except (TypeError, ValueError, RecursionError) as error:
        reason = str(error)
    else:
        if isinstance(checked, dict):
            return checked
        reason = f"expected a dict, got {type(value).__name__}"
    warn_once(
        f"livekit-replay-userdata-unusable:{reason}",
        f"Bitfab did not record the replay_userdata passed to instrument(), because "
        f"LiveKit scenarios only carry a dict of plain JSON values: {reason}. The "
        "call is recorded without it.",
    )
    return None


def _replay_assignment() -> dict[str, Any] | None:
    job_context = get_job_context(required=False)
    simulation = job_context.simulation_context() if job_context is not None else None
    if simulation is None:
        return None
    try:
        userdata = simulation.userdata()
    except ValueError:
        return None
    entry = userdata.get(REPLAY_USERDATA_KEY) if isinstance(userdata, dict) else None
    path = entry.get("assignment") if isinstance(entry, dict) else None
    if not isinstance(path, str):
        return None
    try:
        assignment = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        warn_once(
            f"livekit-replay-assignment-unreadable:{path}",
            f"This LiveKit simulation asked Bitfab to run a recorded call from "
            f"{path}, but that file could not be read, so the call is recorded as "
            "a new call instead. Run the agent on the machine that started the "
            "run, which is what lk agent simulate does when you pass it the "
            "agent's entrypoint.",
        )
        return None
    return assignment if isinstance(assignment, dict) else None


def _write_replay_result(path: str, serialized: str) -> None:
    result_path = Path(path)
    partial_path = result_path.with_name(f"{result_path.name}.partial")
    partial_path.write_text(serialized, encoding="utf-8")
    partial_path.replace(result_path)


def _simulation_metadata(redactor: LiveKitRedactor) -> dict[str, str]:
    job_context = get_job_context(required=False)
    simulation = job_context.simulation_context() if job_context is not None else None
    if simulation is None:
        return {}
    run_id = simulation.simulation_run_id
    values = {
        "livekit.simulation_run_id": (
            "" if run_id == RUN_CALL_SIMULATION_RUN_ID else run_id
        ),
        "livekit.scenario_id": simulation.scenario.id,
        "livekit.scenario_label": redactor.value(simulation.scenario.label, "scenario"),
    }
    return {name: value for name, value in values.items() if value}


def _recorded_scenario() -> dict[str, Any] | None:
    job_context = get_job_context(required=False)
    simulation = job_context.simulation_context() if job_context is not None else None
    if simulation is None:
        return None
    scenario = simulation.scenario
    values: dict[str, Any] = {
        "id": scenario.id,
        "label": scenario.label,
        "instructions": scenario.instructions,
        "agent_expectations": given_expectations(scenario.agent_expectations),
        "tags": dict(scenario.tags),
        "userdata": simulation.userdata(),
    }
    return {name: value for name, value in values.items() if value}


def _agent_name(agent: Agent) -> str:
    cls = type(agent)
    return f"{cls.__module__}.{cls.__qualname__}"


def _usage_context(model: Any, usage: Any) -> dict[str, Any] | None:
    if usage is None:
        return None
    context = {
        "provider": getattr(model, "provider", None),
        "model": getattr(model, "model", None),
        "inputTokens": getattr(usage, "prompt_tokens", None),
        "outputTokens": getattr(usage, "completion_tokens", None),
        "cachedInputTokens": getattr(usage, "prompt_cached_tokens", None) or None,
        **cache_write_tokens(getattr(usage, "cache_creation_tokens", None)),
    }
    return {key: value for key, value in context.items() if value is not None}


def _has_tokens(metrics: Any) -> bool:
    return bool(metrics.prompt_tokens or metrics.completion_tokens)


def _metrics_context(metrics: Any) -> dict[str, Any]:
    metadata = metrics.metadata
    context = {
        "provider": getattr(metadata, "model_provider", None),
        "model": getattr(metadata, "model_name", None),
    }
    if _has_tokens(metrics):
        context |= _metrics_tokens(metrics)
    return {key: value for key, value in context.items() if value is not None}


def _metrics_tokens(metrics: Any) -> dict[str, Any]:
    return {
        "inputTokens": metrics.prompt_tokens,
        "outputTokens": metrics.completion_tokens,
        "cachedInputTokens": metrics.prompt_cached_tokens or None,
        **cache_write_tokens(getattr(metrics, "cache_creation_tokens", None)),
    }


def _note_metrics(metrics: Any) -> None:
    requests = _node_requests.get()
    if (
        requests is not None
        and isinstance(metrics, LLMMetrics)
        and not any(noted is metrics for noted in requests.metrics)
    ):
        requests.metrics.append(metrics)


def _report_usage_to_node(model: Any) -> None:
    if not isinstance(model, lk_llm.LLM) or hasattr(model, _REPORTS_USAGE_ATTRIBUTE):
        return
    original = model.chat

    @functools.wraps(original)
    def chat(*args: Any, **kwargs: Any) -> Any:
        requests = _node_requests.get()
        if requests is None or requests.model is not model:
            return original(*args, **kwargs)
        with subtree.framework_llm_call():
            return original(*args, **kwargs)

    model.chat = chat  # type: ignore[method-assign]
    model.on("metrics_collected", _note_metrics)
    setattr(model, _REPORTS_USAGE_ATTRIBUTE, True)


async def _node_stream(
    requests: _NodeRequests, start: Callable[[], Any]
) -> AsyncIterator[Any]:
    async def started() -> AsyncIterator[Any]:
        async with contextlib.aclosing(_as_stream(start())) as chunks:
            async for chunk in chunks:
                yield chunk

    stream = started()
    try:
        while True:
            token = _node_requests.set(requests)
            try:
                chunk = await stream.__anext__()
            except StopAsyncIteration:
                return
            finally:
                _node_requests.reset(token)
            yield chunk
    finally:
        token = _node_requests.set(requests)
        try:
            await stream.aclose()
        finally:
            _node_requests.reset(token)


def _add_contexts(contexts: list[dict[str, Any]]) -> None:
    span = get_current_span()
    for context in contexts:
        span.add_context(context)


async def _as_stream(value: Any) -> AsyncIterator[Any]:
    if inspect.isawaitable(value):
        value = await value
    if value is None:
        return
    if isinstance(value, (str, lk_llm.ChatChunk)):
        yield value
        return
    try:
        async for chunk in value:
            yield chunk
    finally:
        close = getattr(value, "aclose", None)
        if close is not None:
            await close()


async def _call_tool(tool: Any, args: tuple[Any, ...], kwargs: dict[str, Any]) -> Any:
    result = tool(*args, **kwargs)
    if inspect.isawaitable(result):
        return await result
    return result


async def _built(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


def _tool_arguments(
    signature: inspect.Signature, args: tuple[Any, ...], kwargs: dict[str, Any]
) -> dict[str, Any]:
    bound = signature.bind_partial(*args, **kwargs)
    return {
        name: value
        for name, value in bound.arguments.items()
        if not isinstance(value, RunContext)
    }


def _arguments_the_model_sent(tool_name: str) -> dict[str, Any] | None:
    task = asyncio.current_task()
    info = getattr(task, _LIVEKIT_TASK_INFO, None)
    function_call = getattr(info, "function_call", None)
    if getattr(function_call, "name", None) != tool_name:
        return None
    arguments = parse_json(getattr(function_call, "arguments", None))
    return arguments if isinstance(arguments, dict) else None


def _recorded_chunk(recorded: Any) -> lk_llm.ChatChunk:
    value = recorded if isinstance(recorded, dict) else {}
    text = value.get("text")
    calls = value.get("toolCalls")
    tool_calls = [
        lk_llm.FunctionToolCall(
            name=str(call.get("name") or ""),
            arguments=(
                call["arguments"]
                if isinstance(call.get("arguments"), str)
                else json.dumps(call.get("arguments") or {})
            ),
            call_id=f"bitfab-replay-{uuid.uuid4()}",
        )
        for call in (calls if isinstance(calls, list) else [])
        if isinstance(call, dict)
    ]
    return lk_llm.ChatChunk(
        id="bitfab-replay",
        delta=lk_llm.ChoiceDelta(
            role="assistant",
            content=text if isinstance(text, str) else "",
            tool_calls=tool_calls,
        ),
    )


async def _replayed_stream(result: Awaitable[Any]) -> AsyncIterator[Any]:
    value = await result
    if isinstance(value, list):
        for chunk in value:
            yield chunk
        return
    yield _recorded_chunk(value)


async def _with_original_errors(stream: AsyncIterator[Any]) -> AsyncIterator[Any]:
    original: BaseException | None = None
    async with contextlib.aclosing(stream) as chunks:
        try:
            async for chunk in chunks:
                yield chunk
        except RedactedError as stand_in:
            original = stand_in.original
    if original is not None:
        raise original


def _encode_tool_output(value: Any) -> Any:
    if isinstance(value, Agent):
        return {HANDOFF_MARKER: _agent_name(value)}
    if isinstance(value, tuple) and len(value) == 2 and isinstance(value[0], Agent):
        return {HANDOFF_MARKER: _agent_name(value[0]), "result": value[1]}
    return value


def _is_handoff(value: Any) -> bool:
    return isinstance(value, dict) and HANDOFF_MARKER in value


def _describe_failure(error: Any) -> str:
    cause = getattr(error, "error", None) or error
    return str(cause) or type(cause).__name__


def run_result_output(result: RunResult) -> dict[str, Any]:
    messages: list[str] = []
    tool_calls: list[dict[str, Any]] = []
    interrupted = False
    for event in result.events:
        if isinstance(event, ChatMessageEvent) and event.item.role == "assistant":
            messages.append(event.item.text_content or "")
            interrupted = interrupted or bool(event.item.interrupted)
        elif isinstance(event, FunctionCallEvent):
            tool_calls.append(
                {
                    "name": event.item.name,
                    "arguments": parse_json(event.item.arguments),
                }
            )
    return turn_output(messages, tool_calls, interrupted)


@dataclass
class _Turn:
    index: int
    done: asyncio.Future[None]
    scope: TurnScope | None = None
    task: asyncio.Task[Any] | None = None
    messages: list[str] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    interrupted: bool = False
    labels: Any = None
    span: Any = None
    root: dict[str, Any] | None = None
    history_recorded: bool = False
    latency: dict[str, float] = field(default_factory=dict)
    failure: str | None = None

    def record_latency(self, item: Any, fields: tuple[str, ...]) -> None:
        metrics = getattr(item, "metrics", None) or {}
        fresh = {
            f"livekit.{name}": round(float(metrics[name]), 3)
            for name in fields
            if isinstance(metrics.get(name), (int, float))
            and f"livekit.{name}" not in self.latency
        }
        if not fresh or self.labels is None:
            return
        self.latency.update(fresh)
        self.labels.set_metadata(fresh)

    def output(self) -> dict[str, Any]:
        return turn_output(self.messages, self.tool_calls, self.interrupted)

    def recorded_output(self, redactor: LiveKitRedactor) -> dict[str, Any]:
        output = redactor.turn_output(self.output())
        if self.failure is not None:
            raise StreamFinalizationError(f"The turn failed: {self.failure}", output)
        return output

    def finish(self) -> None:
        if not self.done.done():
            self.done.set_result(None)


@dataclass
class _Call:
    done: asyncio.Future[None]
    task: asyncio.Task[Any] | None = None
    transcript: list[dict[str, str]] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    turn_tasks: list[asyncio.Task[Any]] = field(default_factory=list)
    ended_by: str = "agent"
    direction: str | None = None
    span: Any = None

    def output(self) -> dict[str, Any]:
        output: dict[str, Any] = {
            "transcript": list(self.transcript),
            "toolCalls": list(self.tool_calls),
            "endedBy": self.ended_by,
        }
        if self.direction is not None:
            output["callDirection"] = self.direction
        return output

    def note_direction(self) -> None:
        if self.direction is None:
            self.direction = _room_call_direction()

    def finish(self, ended_by: str) -> None:
        if not self.done.done():
            self.ended_by = ended_by
            self.done.set_result(None)


def _owns_trace(trace_function_key: str | None) -> bool:
    return (
        _replay_context.get() is not None
        or _active_trace_function_key() == trace_function_key
    )


class _SessionRecorder:
    def __init__(self, integration: BitfabLiveKitIntegration, session: AgentSession):
        self._integration = integration
        self._session = session
        self._turn: _Turn | None = None
        self._call: _Call | None = None
        self._turn_count = 0
        self._seen_user_messages: set[str] = set()
        self._tool_hooks: dict[type, dict[str, Callable[..., Any]]] = {}
        self._conversation_id: str | None = None
        self.replay_errors: list[BaseException] = []
        self.replay_user_turn_pending = False
        self.live_tools = False
        self.replays_call = False
        self.replay_userdata: dict[str, Any] | None = None
        self._replay_span: Any = None
        self.redactor = LiveKitRedactor(integration._redact)
        session.on("conversation_item_added", self._on_item_added)
        session.on("function_tools_executed", self._on_tools_executed)
        session.on("error", self._on_error)
        session.on("close", self._on_close)
        super(AgentSession, session).on("metrics_collected", self._on_metrics)
        self._wrap_session_methods()

    @property
    def _key(self) -> str:
        return self._integration._trace_function_key

    @property
    def _span_key(self) -> str:
        call_key = self._integration._call_key
        if self.replays_call or _active_trace_function_key() == call_key:
            return call_key
        return self._key

    @property
    def _client(self) -> Any:
        return self._integration._client

    def _wrap_session_methods(self) -> None:
        session = self._session
        original_start = session.start
        original_update_agent = session.update_agent

        async def start(*args: Any, **kwargs: Any) -> Any:
            agent = kwargs.get("agent", args[0] if args else None)
            if isinstance(agent, Agent):
                self.instrument_agent(agent)
                if _replay_context.get() is not None:
                    self._replay_span = get_current_span()
                assignment = self._call_replay_assignment()
                if assignment is not None:
                    await self._open_replayed_call(assignment)
                elif self._records_call():
                    await self._open_call(agent)
            return await original_start(*args, **kwargs)

        def update_agent(agent: Agent) -> None:
            self.instrument_agent(agent)
            original_update_agent(agent)

        original_aclose = session.aclose

        async def aclose() -> None:
            await original_aclose()
            await self.wait_for_call()

        session.start = start  # type: ignore[method-assign]
        session.update_agent = update_agent  # type: ignore[method-assign]
        session.aclose = aclose  # type: ignore[method-assign]

    async def wait_for_call(self) -> None:
        call = self._call
        if call is None or call.task is None:
            return
        self.finish_turn()
        call.finish("agent")
        await asyncio.gather(call.task, return_exceptions=True)

    def instrument_agent(self, agent: Agent) -> None:
        if agent.__dict__.get(_RECORDER_ATTRIBUTE) is self:
            return
        original = agent.__dict__.get("llm_node") or agent.llm_node

        def llm_node(
            chat_ctx: lk_llm.ChatContext, tools: list[Any], model_settings: Any
        ) -> AsyncIterator[Any]:
            return self._llm_node(agent, original, chat_ctx, tools, model_settings)

        agent.llm_node = llm_node  # type: ignore[method-assign]
        agent.__dict__[_RECORDER_ATTRIBUTE] = self
        self._hook_tools(agent, list(agent.tools))

    def _hook_tools(self, agent: Agent, tools: list[Any]) -> None:
        cls = type(agent)
        hooks = self._tool_hooks.setdefault(cls, {})
        function_tools = lk_llm.ToolContext(tools).function_tools
        missing = {
            name: tool for name, tool in function_tools.items() if name not in hooks
        }
        if not missing:
            return
        for name, tool in missing.items():
            hooks[name] = self._tool_hook(name, tool)
        mock_tools(cls, dict(hooks), session=self._session)

    def _tool_hook(self, name: str, tool: Any) -> Callable[..., Any]:
        signature = inspect.signature(tool)

        async def hook(*args: Any, **kwargs: Any) -> Any:
            return await self._run_tool(name, tool, signature, args, kwargs)

        hook.__signature__ = signature  # type: ignore[attr-defined]
        hook.__name__ = name
        return hook

    def _current_tool(self, name: str, fallback: Any) -> Any:
        agent = self._session.current_agent
        return lk_llm.ToolContext(list(agent.tools)).function_tools.get(name, fallback)

    async def _run_tool(
        self,
        name: str,
        fallback_tool: Any,
        signature: inspect.Signature,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
    ) -> Any:
        tool = self._current_tool(name, fallback_tool)
        if self._client._should_record():
            self._adopt_turn_scope()
        if _active_trace_function_key() is None or not self._client._should_record():
            return await _call_tool(tool, args, kwargs)
        should_mock = not self.live_tools and self._integration._should_mock(name)
        arguments = _arguments_the_model_sent(name)
        if arguments is None:
            arguments = model_arguments(_tool_arguments(signature, args, kwargs))
        arguments = self.redactor.arguments(name, arguments)
        try:
            if not self.live_tools:
                await self._integration._assert_replay_tool_call_is_safe(
                    name,
                    should_mock,
                    arguments,
                    self._span_key if self.replays_call else None,
                )
        except Exception as error:
            self.replay_errors.append(error)
            raise

        @self._client._integration_span(
            self._span_key,
            name=name,
            type="function",
            capture_when="nested",
            mock_on_replay=should_mock,
            finalize=lambda value: self.redactor.result(
                name, _encode_tool_output(value)
            ),
            instrumentation=INSTRUMENTATION,
            placeholder_when_unrecorded=self._integration._placeholder_when_unrecorded(
                name
            ),
            runs_when_unrecorded=self._integration._runs_when_unrecorded(),
            tool_fallback=self._integration._tool_fallback(name),
            match_arguments=True,
        )
        async def execute(_arguments: dict[str, Any]) -> Any:
            try:
                return await _call_tool(tool, args, kwargs)
            except Exception as error:
                stand_in = self.redactor.error(error, name)
                if stand_in is None:
                    raise
                raise stand_in from None

        try:
            value = await execute(arguments)
        except MissingRecordingError as error:
            self.replay_errors.append(error)
            raise
        except RedactedError as stand_in:
            tool_error = stand_in.original
        else:
            tool_error = None
        if tool_error is not None:
            raise tool_error
        if _is_handoff(value):
            return await _call_tool(tool, args, kwargs)
        error = recorded_tool_error(value)
        if error is not None:
            raise ToolError(error)
        return value

    async def _llm_node(
        self,
        agent: Agent,
        original: Callable[..., Any],
        chat_ctx: lk_llm.ChatContext,
        tools: list[Any],
        model_settings: Any,
    ) -> AsyncIterator[Any]:
        self._hook_tools(agent, tools)
        if self.replay_user_turn_pending:
            self.replay_user_turn_pending = False
            if not await self._run_user_turn_completed(agent, chat_ctx):
                return
        items: list[dict[str, Any]] | None = None
        if self._client._should_record():
            items = await self._enter_turn(agent, chat_ctx)
        if _active_trace_function_key() is None:
            async for chunk in _as_stream(original(chat_ctx, tools, model_settings)):
                yield chunk
            return
        async for chunk in self._recorded_llm_call(
            agent,
            original,
            chat_ctx,
            tools,
            model_settings,
            _chat_items(chat_ctx) if items is None else items,
        ):
            yield chunk

    async def _run_user_turn_completed(
        self, agent: Agent, chat_ctx: lk_llm.ChatContext
    ) -> bool:
        user_message = _last_user_message(chat_ctx)
        if user_message is None:
            return True
        turn_ctx = chat_ctx.copy()
        turn_ctx.items = [item for item in turn_ctx.items if item.id != user_message.id]
        try:
            await agent.on_user_turn_completed(turn_ctx, new_message=user_message)
        except lk_llm.StopResponse:
            return False
        chat_ctx.items[:] = [*turn_ctx.items, user_message]
        return True

    def _recorded_llm_call(
        self,
        agent: Agent,
        original: Callable[..., Any],
        chat_ctx: lk_llm.ChatContext,
        tools: list[Any],
        model_settings: Any,
        items: list[dict[str, Any]],
    ) -> AsyncIterator[Any]:
        text: list[str] = []
        tool_calls: list[dict[str, Any]] = []
        usage: list[Any] = []
        model = agent.llm if isinstance(agent.llm, lk_llm.LLM) else self._session.llm
        _report_usage_to_node(model)
        requests = _NodeRequests(model)

        def finalize(_chunks: Any) -> dict[str, Any]:
            return {
                "text": self.redactor.value("".join(text), "message"),
                "toolCalls": self.redactor.tool_calls(tool_calls),
            }

        def record_chunk(chunk: Any) -> None:
            if isinstance(chunk, str):
                text.append(chunk)
                return
            if not isinstance(chunk, lk_llm.ChatChunk):
                return
            if chunk.usage is not None:
                usage.append(chunk.usage)
            if chunk.delta is None:
                return
            text.append(chunk.delta.content or "")
            tool_calls.extend(
                {"name": call.name, "arguments": parse_json(call.arguments)}
                for call in chunk.delta.tool_calls
            )

        def usage_contexts() -> list[dict[str, Any]]:
            streamed = _usage_context(model, usage[-1] if usage else None)
            if streamed and not any(map(_has_tokens, requests.metrics)):
                return [streamed]
            return [_metrics_context(metrics) for metrics in requests.metrics]

        async def stream_original() -> AsyncIterator[Any]:
            try:
                async with contextlib.aclosing(
                    _node_stream(
                        requests, lambda: original(chat_ctx, tools, model_settings)
                    )
                ) as chunks:
                    async for chunk in chunks:
                        record_chunk(chunk)
                        yield chunk
            except Exception as error:
                self.note_failure(error)
                stand_in = self.redactor.error(error)
                if stand_in is None:
                    raise
                raise stand_in from None
            finally:
                _add_contexts(usage_contexts())

        llm_span = self._client._integration_span(
            self._span_key,
            name=f"{type(agent).__name__}.llm_node",
            type="llm",
            finalize=finalize,
            instrumentation=INSTRUMENTATION,
        )

        @llm_span
        async def llm_call(_request: dict[str, Any]) -> AsyncIterator[Any]:
            async with contextlib.aclosing(stream_original()) as chunks:
                async for chunk in chunks:
                    yield chunk

        @llm_span
        async def replayed_llm_call(_request: dict[str, Any]) -> list[Any]:
            return [chunk async for chunk in stream_original()]

        request = {
            "chatContext": self.redactor.history(items),
            "tools": sorted(lk_llm.ToolContext(tools).function_tools),
        }
        if _replay_context.get() is None:
            return _with_original_errors(llm_call(request))
        return _with_original_errors(_replayed_stream(replayed_llm_call(request)))

    async def _enter_turn(
        self, agent: Agent, chat_ctx: lk_llm.ChatContext
    ) -> list[dict[str, Any]] | None:
        if _active_trace_function_key() == self._key:
            return None
        items: list[dict[str, Any]] | None = None
        user_message = _last_user_message(chat_ctx)
        if user_message is not None and user_message.id not in self._seen_user_messages:
            self._seen_user_messages.add(user_message.id)
            self.finish_turn()
            self._turn = await self._open_turn(agent, chat_ctx, user_message)
            items = _chat_items(chat_ctx)
            self._record_history(
                agent, self._turn, _items_before(items, user_message.id)
            )
            self._turn.record_latency(user_message, USER_LATENCY_FIELDS)
        self._adopt_turn_scope()
        return items

    def _adopt_turn_scope(self) -> None:
        if _active_trace_function_key() == self._key:
            return
        turn = self._turn
        if turn is None or turn.scope is None:
            return
        for variable, value in turn.scope:
            variable.set(value)

    def _conversation(self) -> str:
        if self._conversation_id is None:
            try:
                self._conversation_id = get_job_context().job.id
            except RuntimeError:
                self._conversation_id = str(uuid.uuid4())
        return self._conversation_id

    async def _open_turn(
        self,
        agent: Agent,
        chat_ctx: lk_llm.ChatContext,
        user_message: lk_llm.ChatMessage,
    ) -> _Turn:
        loop = asyncio.get_running_loop()
        turn = _Turn(index=self._turn_count, done=loop.create_future())
        self._turn_count += 1
        scope_ready: asyncio.Future[TurnScope] = loop.create_future()

        @self._client._integration_span(
            self._integration._call_key if self.replays_call else self._key,
            name=self._key,
            type="agent",
            finalize=lambda _value: turn.recorded_output(self.redactor),
            instrumentation=INSTRUMENTATION,
            nests_as_own_trace=True,
            own_trace=self._integration._trace_each_turn,
            waits_for_simulation_plan=False,
        )
        async def turn_root(_user_input: str) -> None:
            self._record_root(agent, turn)
            scope_ready.set_result(_current_turn_scope())
            try:
                await turn.done
            finally:
                if not turn.history_recorded:
                    items = _chat_items(chat_ctx)
                    self._record_history(
                        agent, turn, _items_before(items, user_message.id)
                    )

        user_text = self.redactor.value(user_message.text_content or "", "message")
        turn.task = loop.create_task(turn_root(user_text))
        if self._call is not None:
            self._call.turn_tasks.append(turn.task)
        await asyncio.wait(
            {scope_ready, turn.task}, return_when=asyncio.FIRST_COMPLETED
        )
        if scope_ready.done():
            turn.scope = scope_ready.result()
        return turn

    def _record_root(self, agent: Agent, turn: _Turn) -> None:
        owns_trace = _owns_trace(self._key)
        turn.span = get_current_span()
        turn.labels = get_current_trace() if owns_trace else turn.span
        turn.root = _trace_root_span_context() if owns_trace else None
        if owns_trace and _replay_context.get() is None:
            trace = get_current_trace()
            trace.set_session_id(self._conversation())
            trace.set_name(
                turn_trace_name(
                    "LiveKit conversation", self._conversation(), turn.index
                )
            )
        turn.labels.set_metadata(
            {
                "livekit.conversation_id": self._conversation(),
                "livekit.turn_index": turn.index,
                "livekit.agent": _agent_name(agent),
                **_simulation_metadata(self.redactor),
                **_room_metadata(self.redactor),
            }
        )

    def _record_history(
        self, agent: Agent, turn: _Turn, history: list[dict[str, Any]]
    ) -> None:
        turn.history_recorded = True
        root = turn.root
        name = history_fixture_name(self._key)
        if root is None or has_integration_fixture(root, name):
            return
        kept, dropped = most_recent_within_budget(self.redactor.history(history))
        if dropped:
            warn_once(
                f"livekit-conversation-too-large:{self._key}",
                f'The conversation before a "{self._key}" turn is more than one '
                f"span can carry, so Bitfab recorded only its most recent "
                f"{len(kept)} of {len(history)} items. A scenario run of that turn "
                "starts from those.",
            )
        value: dict[str, Any] = {"items": kept, "agent": _agent_name(agent)}
        if dropped:
            value["droppedItems"] = dropped
        job = self.redactor.job(_recorded_job())
        if job is not None:
            value["job"] = job
        CurrentSpan(root).add_context(create_integration_fixture_context(name, value))

    def _records_call(self) -> bool:
        key = self._integration._call_trace_function_key
        return (
            key is not None
            and self._call is None
            and _replay_context.get() is None
            and _active_trace_function_key() != key
        )

    def _call_replay_assignment(self) -> dict[str, Any] | None:
        if (
            self._integration._call_trace_function_key is None
            or self._call is not None
            or _replay_context.get() is not None
        ):
            return None
        return _replay_assignment()

    async def _open_replayed_call(self, assignment: dict[str, Any]) -> None:
        loop = asyncio.get_running_loop()
        call = _Call(done=loop.create_future())
        call.note_direction()
        self._call = call
        self.replays_call = True
        self.live_tools = _original_span_id(assignment["server_item"]) is None
        simulation_job = _job_metadata(self.redactor)
        started_path = assignment.get("started_path")
        if isinstance(started_path, str):
            Path(started_path).touch()
        scope_ready: asyncio.Future[contextvars.Context] = loop.create_future()

        async def replayed_call(
            *_recorded_args: Any, **_recorded_kwargs: Any
        ) -> dict[str, Any]:
            call.span = get_current_span()
            get_current_trace().set_metadata(simulation_job)
            scope_ready.set_result(contextvars.copy_context())
            await call.done
            await asyncio.gather(*call.turn_tasks, return_exceptions=True)
            if self.replay_errors:
                raise self.replay_errors[0]
            return self.redactor.call_output(call.output())

        replay = loop.create_task(self._replay_call(replayed_call, assignment))
        call.task = replay
        with contextlib.suppress(RuntimeError):
            get_job_context().add_shutdown_callback(self.wait_for_call)
        await asyncio.wait({scope_ready, replay}, return_when=asyncio.FIRST_COMPLETED)
        if not scope_ready.done():
            failure = replay.exception()
            reason = failure or replay.result()["error"]
            message = (
                "Bitfab could not start the scenario run of this call, so the call was "
                f"not run: {reason}"
            )
            with contextlib.suppress(Exception):
                get_job_context().shutdown(
                    reason="Bitfab could not start the scenario run"
                )
            if failure is not None:
                raise RuntimeError(message)
            logger.error(message)
            raise asyncio.CancelledError(message)
        for variable, value in scope_ready.result().items():
            variable.set(value)

    async def _replay_call(
        self,
        replayed_call: Callable[..., Awaitable[dict[str, Any]]],
        assignment: dict[str, Any],
    ) -> ReplayItem:
        item = await execute_replay_item_async(
            self._client,
            replayed_call,
            trace_function_key=self._integration._call_trace_function_key,
            experiment_id=assignment["experiment_id"],
            server_item=assignment["server_item"],
            replayed_trace_id=assignment["replayed_trace_id"],
            attempt=assignment.get("attempt", 0),
            mock=assignment.get("mock", "marked"),
            db_branch=assignment.get("db_branch"),
            sandboxes=assignment.get("sandboxes"),
            sandbox_modes=assignment.get("sandbox_modes"),
            delivery_timeout=REPLAY_DELIVERY_TIMEOUT_SECONDS,
        )
        await asyncio.to_thread(flush_traces, REPLAY_DELIVERY_TIMEOUT_SECONDS)
        result_path = assignment.get("result_path")
        if isinstance(result_path, str):
            _write_replay_result(result_path, serialize_replay_item(item))
        return item

    async def _open_call(self, agent: Agent) -> None:
        loop = asyncio.get_running_loop()
        call = _Call(done=loop.create_future())
        self._call = call
        key = self._integration._call_trace_function_key
        scope_ready: asyncio.Future[TurnScope] = loop.create_future()

        @self._client._integration_span(
            key,
            name=key,
            type="agent",
            finalize=lambda _value: self.redactor.call_output(call.output()),
            instrumentation=INSTRUMENTATION,
            nests_as_own_trace=True,
            own_trace=False,
            waits_for_simulation_plan=False,
        )
        async def call_root(
            _scenario: dict[str, Any] | None, _job: dict[str, Any] | None
        ) -> None:
            call.span = get_current_span()
            owns_trace = _owns_trace(key)
            if owns_trace:
                trace = get_current_trace()
                trace.set_session_id(self._conversation())
                trace.set_name(f"LiveKit conversation {self._conversation()}")
            labels = get_current_trace() if owns_trace else call.span
            labels.set_metadata(
                {
                    "livekit.conversation_id": self._conversation(),
                    "livekit.agent": _agent_name(agent),
                    **_simulation_metadata(self.redactor),
                    **_room_metadata(self.redactor),
                }
            )
            scope_ready.set_result(_current_turn_scope())
            await call.done
            await asyncio.gather(*call.turn_tasks, return_exceptions=True)

        scenario = _recorded_scenario()
        job = _recorded_job()
        if job is not None and scenario is None and self.replay_userdata:
            job["replay_userdata"] = self.replay_userdata
        call.task = loop.create_task(
            call_root(self.redactor.scenario(scenario), self.redactor.job(job))
        )
        with contextlib.suppress(RuntimeError):
            get_job_context().add_shutdown_callback(self.wait_for_call)
        await asyncio.wait(
            {scope_ready, call.task}, return_when=asyncio.FIRST_COMPLETED
        )
        if scope_ready.done() and subtree.SUPPORTED:
            for variable, value in scope_ready.result():
                variable.set(value)

    def finish_turn(self) -> None:
        if self._turn is not None:
            self._turn.finish()
            self._turn = None

    def _on_item_added(self, event: Any) -> None:
        item = event.item
        if getattr(item, "type", None) != "message":
            return
        self._log_call_line(item)
        turn = self._turn
        if turn is None:
            return
        if item.role == "assistant":
            turn.messages.append(item.text_content or "")
            turn.interrupted = turn.interrupted or bool(item.interrupted)
            turn.record_latency(item, REPLY_LATENCY_FIELDS)

    def _log_call_line(self, item: Any) -> None:
        call = self._call
        text = item.text_content or ""
        if call is None or not text or item.role not in ("user", "assistant"):
            return
        role = "user" if item.role == "user" else "agent"
        call.transcript.append({"role": role, "text": text})
        call.note_direction()

    def _on_tools_executed(self, event: Any) -> None:
        tool_calls = [
            {"name": call.name, "arguments": parse_json(call.arguments)}
            for call in event.function_calls
        ]
        if self._call is not None:
            self._call.tool_calls.extend(tool_calls)
        if self._turn is not None:
            self._turn.tool_calls.extend(tool_calls)

    def _on_metrics(self, event: Any) -> None:
        context = realtime_usage_context(getattr(event, "metrics", None))
        if context is None:
            return
        spans = [
            self._turn.span if self._turn is not None else None,
            self._call.span if self._call is not None else None,
            self._replay_span,
        ]
        span = next((span for span in spans if span is not None), None)
        if span is not None:
            span.add_context(context)

    def _on_error(self, event: Any) -> None:
        error = getattr(event, "error", None)
        if getattr(error, "recoverable", False):
            return
        self.note_failure(error)

    def note_failure(self, error: Any) -> None:
        description = self.redactor.value(_describe_failure(error), "error")
        if _replay_context.get() is not None:
            self.replay_errors.append(RuntimeError(f"The turn failed: {description}"))
            return
        if self._turn is not None and self._turn.failure is None:
            self._turn.failure = description

    def _on_close(self, event: Any) -> None:
        self.finish_turn()
        if self._call is not None:
            reason = getattr(event, "reason", None)
            self._call.finish(ENDED_BY_CLOSE_REASON.get(reason, "agent"))


class BitfabLiveKitIntegration:
    """Experimental tracing and running single turns again for LiveKit Agents voice agents.

    This API may change before it is stable.
    """

    def __init__(
        self,
        *,
        client: Any,
        trace_function_key: str,
        mock_tools_on_replay: MockToolsOnReplay = False,
        call_trace_function_key: str | None = None,
        trace_each_turn: bool = False,
        redact: Callable[..., str] | None = None,
    ) -> None:
        self._client = client
        self._redact = redact
        self._trace_function_key = trace_function_key
        self._mock_tools_on_replay = checked_mock_tools(mock_tools_on_replay)
        self._call_trace_function_key = call_trace_function_key
        self._trace_each_turn = trace_each_turn

    def instrument(
        self,
        session: AgentSession,
        *,
        replay_userdata: Mapping[str, Any] | None = None,
    ) -> AgentSession:
        """Trace an ``AgentSession`` and return the same session.

        Call it before ``session.start(agent, room=...)``. Each user turn
        becomes one trace under this integration's key: a runnable root
        ``agent`` span whose input is what the user said and whose output is
        the agent's reply messages and tool calls, with one ``llm`` span per
        LLM call and one ``function`` span per tool call beneath it. The
        conversation before the turn is recorded on the root, so a scenario run
        starts from the same history. Replies with no user input of their own
        (``say()``, the reply after a handoff) join the open turn; a greeting
        before the first user turn is not recorded.

        With ``call_trace_function_key`` set, the whole call is also one trace
        under that key, opened by ``session.start`` and closed when the session
        closes. Its input is the LiveKit simulation scenario (``None`` outside
        a simulation) and the job's ID and dispatch metadata; its output is
        the call's ``transcript``, the agent's ``toolCalls``, and ``endedBy``
        (``user`` when the caller left, ``error`` when the session failed,
        ``agent`` otherwise). The call's trace holds each turn with its LLM and
        tool calls, and with ``trace_each_turn=True`` each turn is also its own
        trace.

        Instrumenting the same session twice returns it unchanged, apart from
        taking the second call's ``replay_userdata`` when it passes one.

        Args:
            session: The session to trace.
            replay_userdata: What your agent would read from
                ``simulation_context().userdata()`` to run this same call in a
                LiveKit simulation: its task, the time the call started, and
                anything your setup code looked up before the conversation.
                ``replay_calls`` puts it in the scenario it runs for this call.
                A dict of plain JSON values, copied when you pass it. Never put
                credentials in it: it is stored on the call's trace and sent to
                LiveKit during a scenario run. Recorded only on real calls, with
                ``call_trace_function_key`` set and inside a LiveKit job. A
                value that is not plain JSON is left out with a warning.

        Raises:
            TypeError: If ``session`` is not a LiveKit ``AgentSession``.
        """
        if not isinstance(session, AgentSession):
            raise TypeError(
                "get_livekit_integration().instrument() takes a LiveKit "
                f"AgentSession from livekit-agents, got {type(session).__name__}."
            )
        if session.__dict__.get(_RECORDER_ATTRIBUTE) is None:
            session.__dict__[_RECORDER_ATTRIBUTE] = _SessionRecorder(self, session)
        if replay_userdata is not None:
            recorder: _SessionRecorder = session.__dict__[_RECORDER_ATTRIBUTE]
            recorder.replay_userdata = _checked_replay_userdata(replay_userdata)
        return session

    def run_turn(
        self,
        *,
        build_session: Builder,
        build_agent: Builder,
    ) -> Callable[[str], Awaitable[dict[str, Any]]]:
        """Build the scenario registry entry point that runs one recorded turn.

        Register what it returns in a ``ScenarioRegistry`` under this
        integration's key. For each recorded turn it builds a session and an
        agent with your own builders (the ones production uses), restores the
        conversation recorded before the turn, starts the session with no room
        or audio, and runs the user's words through ``session.run``, so your
        agent's current instructions, tools, ``llm_node`` and LLM produce a new
        reply. Tool calls run live unless ``mock_tools_on_replay`` mocks them,
        which returns their recorded results without running; a mocked tool
        call with no recording fails the scenario run, unless
        ``mock_tools_on_replay`` is ``"recorded-or-placeholder"``, which answers
        it with a placeholder result, or ``"recorded-or-live"``, which runs the
        live tool, or a mapping that picks an answer for that tool. The agent's ``on_enter`` does not run
        during a scenario run. A turn recorded inside a LiveKit job runs inside a
        stand-in job with the recorded job ID and dispatch metadata, so
        builders that read ``get_job_context().job.metadata`` get the same call
        setup as production.

        Args:
            build_session: Returns the ``AgentSession`` (or an awaitable of one)
                configured as in production. Called once per turn that is run.
            build_agent: Returns the ``Agent`` (or an awaitable of one) the turn
                starts with. Called once per turn that is run.

        Returns:
            An async function taking the recorded user input and returning the
            reply messages, tool calls, and whether the reply was interrupted.
        """
        integration = self

        async def replay_turn(user_input: str) -> dict[str, Any]:
            job = integration._replayed_job()
            if job is None:
                return await run_recorded_turn(user_input)
            with fake_job_context(
                job_id=job.get("id") or "fake-job",
                job_metadata=job.get("metadata") or "",
            ):
                return await run_recorded_turn(user_input)

        async def run_recorded_turn(user_input: str) -> dict[str, Any]:
            session = integration.instrument(await _built(build_session()))
            agent = await _built(build_agent())
            recorder: _SessionRecorder = session.__dict__[_RECORDER_ATTRIBUTE]
            await integration._restore_history(agent)
            if _replay_context.get() is not None:
                agent.on_enter = _skip_on_enter  # type: ignore[method-assign]
            recorder.replay_user_turn_pending = True
            await session.start(agent)
            try:
                result = await session.run(
                    user_input=user_input, input_modality="audio"
                )
            except Exception as error:
                if recorder.replay_errors:
                    raise recorder.replay_errors[0] from error
                raise
            finally:
                await session.aclose()
            if recorder.replay_errors:
                raise recorder.replay_errors[0]
            return recorder.redactor.turn_output(run_result_output(result))

        replay_turn.__name__ = "run_turn"
        replay_turn._bitfab_trace_function_key = self._trace_function_key  # type: ignore[attr-defined]
        if not self._trace_each_turn:
            replay_turn._bitfab_nothing_to_replay = (  # type: ignore[attr-defined]
                "A LiveKit turn that ran inside another trace, such as its whole "
                "call's, is recorded in that trace and cannot be run again on its own. Pass "
                f'get_livekit_integration("{self._trace_function_key}", '
                "trace_each_turn=True) and record again to give each turn a trace of "
                "its own, or run the trace the turn ran in."
            )
        return replay_turn

    def run_call(
        self,
        *,
        build_session: Builder,
        build_agent: Builder,
        build_user_llm: Builder,
        max_user_turns: int = 30,
        on_simulation_end: Callable[[SimulationContext], Any] | None = None,
    ) -> Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]:
        """Build the scenario registry entry point that runs a whole simulated call.

        Register what it returns in a ``ScenarioRegistry`` under the
        integration's ``call_trace_function_key`` (its own key when that is
        not set), and seed one Bitfab scenario per LiveKit scenario
        with ``client.seed_scenario(key, kwargs={"scenario": scenario}, ...)``.
        Each run builds a session and an agent with your own builders, starts
        the session with no room (so ``on_enter`` runs and may greet), and has
        an LLM play the other person from the scenario's ``instructions``: it
        answers each agent reply until it hangs up, the agent's session closes
        (for example through LiveKit's end-call tool), or ``max_user_turns``
        is reached. The run happens inside a stand-in LiveKit job whose
        ``simulation_context()`` carries the scenario, so code that reads
        ``simulation_context().userdata()`` in a LiveKit simulation reads the
        same values here.

        Every run is a new conversation, so tools run live as your builders
        configure them and are never answered from a recording; point the
        builders at test backends. Outside a scenario run it opens its own trace
        under that key, with the agent's LLM and tool calls beneath it. With a
        ``call_trace_function_key`` and ``trace_each_turn=True`` set, each turn of
        the call is also its own trace under the integration's key.

        Args:
            build_session: Returns the ``AgentSession`` (or an awaitable of
                one) configured as in production. Called once per call.
            build_agent: Returns the ``Agent`` (or an awaitable of one) the
                call starts with. Called once per call.
            build_user_llm: Returns the LiveKit ``llm.LLM`` (or an awaitable of
                one) that plays the other person. Called once per call.
            max_user_turns: How many times the other person speaks before the
                call stops. Defaults to 30.
            on_simulation_end: The same callback LiveKit's
                ``on_simulation_end`` takes, called with the call's
                ``SimulationContext`` after the call ends. When it calls
                ``fail(reason)``, the output carries ``failedCheck`` with the
                reason.

        Returns:
            An async function taking one LiveKit scenario (``instructions``,
            and optionally ``label``, ``id``, ``agent_expectations``,
            ``tags``, and ``userdata``) and optionally the job a recorded call
            ran in (``id`` and dispatch ``metadata``, given to the stand-in
            job), and returning the call's
            ``transcript`` (``role`` ``agent`` or ``user``, and ``text``), the
            agent's ``toolCalls``, ``endedBy`` (``agent``, ``user``, or
            ``turn_limit``), and ``failedCheck`` when ``on_simulation_end``
            failed the call.

        Raises:
            ValueError: When ``max_user_turns`` is below 1, or when the
                scenario has no ``instructions``.
        """
        if max_user_turns < 1:
            raise ValueError("run_call() needs max_user_turns of 1 or more.")
        integration = self

        call_key = self._call_key

        async def simulate(
            scenario: dict[str, Any], job: dict[str, str] | None = None
        ) -> dict[str, Any]:
            job_id = (job or {}).get("id") or f"bitfab-call-{uuid.uuid4()}"
            with fake_job_context(
                job_id=job_id, job_metadata=(job or {}).get("metadata") or ""
            ) as job_context:
                job_context.job.attributes[ATTRIBUTE_SIMULATOR_DISPATCH] = (
                    _dispatch_attribute(scenario, job_id)
                )
                labels = (
                    get_current_trace() if _owns_trace(call_key) else get_current_span()
                )
                labels.set_metadata(
                    _simulation_metadata(LiveKitRedactor(integration._redact))
                )
                return await integration._simulate_call(
                    job_context.simulation_context(),
                    build_session=build_session,
                    build_agent=build_agent,
                    build_user_llm=build_user_llm,
                    max_user_turns=max_user_turns,
                    on_simulation_end=on_simulation_end,
                )

        async def call(
            scenario: dict[str, Any], job: dict[str, str] | None = None
        ) -> dict[str, Any]:
            _scenario_instructions(scenario)
            args = (scenario,) if job is None else (scenario, job)
            if _active_trace_function_key() == call_key:
                return await simulate(*args)
            redactor = LiveKitRedactor(integration._redact)
            recorded_args = (redactor.scenario(scenario), redactor.job(job))

            @integration._client._integration_span(
                call_key,
                name=call_key,
                type="agent",
                instrumentation=INSTRUMENTATION,
                nests_as_own_trace=True,
                own_trace=False,
            )
            async def traced_simulate(
                scenario: dict[str, Any], job: dict[str, str] | None = None
            ) -> dict[str, Any]:
                return await simulate(*args)

            return await traced_simulate(*recorded_args[: len(args)])

        call.__name__ = "run_call"
        call._bitfab_trace_function_key = call_key  # type: ignore[attr-defined]
        call._bitfab_nothing_to_replay = CALL_IN_ANOTHER_TRACE  # type: ignore[attr-defined]
        return call

    def replay_calls(
        self,
        *,
        entrypoint: str,
        trace_ids: list[str] | None = None,
        mode: SimulationMode = "text",
        lk_command: list[str] | None = None,
        adapt_scenario: AdaptScenario | None = None,
        max_concurrency: int | None = None,
        attempts: int = 1,
        **replay_options: Any,
    ) -> ReplayResult:
        """Run whole calls through LiveKit's own simulator, ``lk agent simulate``.

        Each item runs one LiveKit scenario against the agent at
        ``entrypoint`` on this machine. All the scenarios go into one ``lk
        agent simulate`` run, where LiveKit runs up to ``max_concurrency`` of
        them at the same time:

        - A call recorded under ``lk agent simulate`` reruns the scenario it
          ran, as recorded: instructions, expectations, tags, and userdata.
        - A Bitfab scenario seeded under the call key with
          ``seed_scenario(key, kwargs={"scenario": ...})`` runs that scenario.
        - A real call has no scenario, so Bitfab writes one from the call's
          recorded transcript each time it runs it, with nothing saved and
          no call to LiveKit: the simulated person plays the caller, or the
          party your agent called when the recorded output has
          ``callDirection`` ``outbound``, with the same facts and goals as in
          the recording. A real call in which the other party said nothing
          has nothing to build one from, so its item fails.

        A real call's scenario gets the ``replay_userdata`` its call passed to
        ``instrument()`` as ``userdata``. A scenario the call itself ran keeps
        its own ``userdata``. Every recorded call's ``userdata`` also has a
        ``bitfab`` entry with ``job_metadata`` (the job's dispatch metadata
        string) and ``started_at`` (when the call started), each left out when
        it was not recorded.

        The session that ``instrument()`` traces in that job runs as this
        run's item: it records one trace into the run's experiment.
        Tool calls run live unless ``mock_tools_on_replay`` mocks them, which
        answers those of a recorded call from the recording. A mocked tool call
        with no recording fails the item unless ``mock_tools_on_replay`` is
        ``"recorded-or-placeholder"``, ``"recorded-or-live"``, or a mapping that
        picks an answer for that tool. Seeded
        scenarios have no recording, so their tools run live. Needs the LiveKit CLI (``lk``) signed in to the
        agent's project. On Python below 3.12 the call trace does not hold the
        turns' tool calls, so there is nothing to answer them from. This API
        may change before it is stable.

        LiveKit grades each call against its scenario's ``agent_expectations``.
        Bitfab saves that text on the recorded trace as a confirmed external
        assertion, and LiveKit's pass or fail on it with LiveKit's reason, so
        it shows in the experiment. Bitfab never writes expectations itself: a
        real call has none unless ``import_call`` or ``adapt_scenario`` gave it
        some, and a scenario without any gets no assertion and no verdict. Nor
        does a seeded scenario with no trace of its own, a call that did not
        finish, or an assertion someone rejected. When a verdict
        cannot be saved, the run still finishes, with a warning.
        LiveKit grading a scenario as failed does not fail its item: an item
        fails when its call did not run to the end or raised. If ``lk`` goes 30
        minutes with no call starting or finishing, it is stopped, the calls
        that finished keep their results, and the rest fail.

        Args:
            entrypoint: Path to the agent's entrypoint file, as
                ``lk agent simulate`` takes it.
            trace_ids: The recorded call traces to run. Leave it out to
                pick items with ``scenario_ids``, ``dataset_id``, or any other
                selector ``run_scenarios`` takes.
            mode: ``"text"`` (default) or ``"audio"``, the ``lk agent
                simulate`` subcommand to run.
            lk_command: How to run the LiveKit CLI. Defaults to ``["lk"]``.
                Every ``lk`` command runs in the nearest folder at or above the
                entrypoint's that holds a ``livekit.toml``, looking no higher
                than the repository root, else in the entrypoint's folder.
            adapt_scenario: Called with each scenario before it runs and the
                recorded job (its ``id``, ``metadata``, and ``room``, or
                ``None``), returning the scenario to run. Use it to add what
                your agent reads from ``userdata`` for calls recorded without
                ``replay_userdata``, such as the call's assignment from the
                job's dispatch metadata, or to change the scenario Bitfab wrote.
                The scenario it gets already has its full ``userdata``.
            max_concurrency: How many calls run at the same time, from 1 to 20.
                Leave it out for LiveKit's default, 15. Every call runs on this
                machine, so lower it when the machine or your model provider's
                rate limit cannot keep up, most likely in ``"audio"`` mode.
                LiveKit also runs at most 30 simulations at once across a
                project, and the rest wait.
            attempts: How many times to run each call. Defaults to 1.
            **replay_options: Passed to ``client.run_scenarios``, such as
                ``scenario_ids``, ``name``, ``code_change``,
                ``experiment_group_id``, ``mock``, ``db_branch``, and
                ``sandboxes``. ``dry_run`` resolves the items without starting
                LiveKit. ``on_item_start`` is called when a call's session
                starts, not while it waits for its turn. ``adapt_inputs`` is
                called with each call's recorded inputs, ``[scenario, job]``,
                and returns them with the scenario to run, leaving the job as
                it was; pass it or ``adapt_scenario``, not both. A dry run
                leaves it out. Not accepted: ``concurrency`` and
                ``process_launcher``, because LiveKit starts the jobs, and
                ``mock_override``, ``experimental_selective_replay``, and built
                ``Sandbox`` objects, which cannot be sent to the LiveKit job.
                Set overrides and sandboxes on the ``Bitfab`` client in your
                agent. A
                ``db_branch`` is ready once the session starts, so a database
                connection your agent opened earlier does not use it.

        Returns:
            The run's result: one item per call, whose ``result`` is the
            new call's ``transcript``, ``toolCalls``, and ``endedBy``.

        Raises:
            ValueError: When no call trace function key is set, when
                ``max_concurrency`` is not between 1 and 20, or when given an
                option that is not accepted.
        """
        call_key = self._required_call_key("replay_calls()")
        selection = {} if trace_ids is None else {"trace_ids": trace_ids}
        return self._client.replay(
            call_key,
            _runs_in_livekit("replay_calls()"),
            **selection,
            **self._call_replay_options(
                "replay_calls()",
                entrypoint=entrypoint,
                mode=mode,
                lk_command=lk_command or ["lk"],
                adapt_scenario=adapt_scenario,
                max_concurrency=max_concurrency,
                attempts=attempts,
                replay_options=replay_options,
            ),
        )

    def simulate_call(
        self,
        *,
        entrypoint: str,
        mode: SimulationMode = "text",
        lk_command: list[str] | None = None,
        max_concurrency: int | None = None,
        adapt_scenario: AdaptScenario | None = None,
    ) -> Callable[..., Any]:
        """Return a scenario registry entry that runs whole calls through ``lk agent simulate``.

        Register what it returns under the call key, and the installed
        ``bitfab-run-scenarios`` command runs recorded
        calls, saved scenarios, and datasets exactly as ``replay_calls()`` does::

            registry = ScenarioRegistry().register(
                "call", client, integration.simulate_call(entrypoint="src/main.py")
            )

        ``bitfab-run-scenarios --registry r.py call`` then takes ``--trace-ids``,
        ``--scenario-ids``, ``--dataset-ids``, ``--only-with-assertions``,
        ``--attempts``, ``--resume``, ``--retry-errored``, and ``--cloud``.
        ``--concurrency`` sets how many calls LiveKit runs at once, overriding
        ``max_concurrency``. Tool calls run live unless ``mock_tools_on_replay``
        answers those of a recorded call from the recording. A registry ``adapt_inputs``
        option is called with each call's recorded inputs, ``[scenario, job]``,
        and returns them with the scenario to run, which is how a registry
        fills in ``userdata`` when a scenario runs; it may not change the job, and a
        dry run leaves it out. Calling the returned function
        directly raises: each call runs in a LiveKit job. This API may change
        before it is stable.

        Args:
            entrypoint: Path to the agent's entrypoint file, as
                ``lk agent simulate`` takes it, relative to the directory the
                command runs in.
            mode: ``"text"`` (default) or ``"audio"``.
            lk_command: How to run the LiveKit CLI. Defaults to ``["lk"]``.
                Every ``lk`` command runs in the nearest folder at or above the
                entrypoint's that holds a ``livekit.toml``, looking no higher
                than the repository root, else in the entrypoint's folder, so
                ``lk`` picks the project the way it does when you run it there.
            max_concurrency: How many calls run at the same time, from 1 to
                20. Leave it out for LiveKit's default, 15.
            adapt_scenario: Called with each scenario and the recorded job,
                returning the scenario to run, as in ``replay_calls()``. Use
                this or the registry's ``adapt_inputs``, not both.

        Returns:
            The function to register, carrying the call trace function key.

        Raises:
            ValueError: When no call trace function key is set, or when
                ``max_concurrency`` is not between 1 and 20. When it runs, for
                the same options ``replay_calls()`` refuses.
        """
        call_key = self._required_call_key("simulate_call()")
        _check_max_concurrency(max_concurrency)
        command = ["lk"] if lk_command is None else list(lk_command)

        def replay_options(options: Mapping[str, Any]) -> dict[str, Any]:
            replay_options = dict(options)
            attempts = replay_options.pop("attempts", None)
            concurrency = replay_options.pop("max_concurrency", None)
            return self._call_replay_options(
                "simulate_call()",
                entrypoint=entrypoint,
                mode=mode,
                lk_command=command,
                adapt_scenario=adapt_scenario,
                max_concurrency=(
                    max_concurrency if concurrency is None else concurrency
                ),
                attempts=1 if attempts is None else attempts,
                replay_options=replay_options,
            )

        run_in_livekit = _runs_in_livekit("simulate_call()")
        run_in_livekit._bitfab_trace_function_key = call_key  # type: ignore[attr-defined]
        run_in_livekit._bitfab_replay_options = replay_options  # type: ignore[attr-defined]
        run_in_livekit._bitfab_livekit_integration = self  # type: ignore[attr-defined]
        return run_in_livekit

    def import_call(
        self,
        report: Any,
        *,
        job_metadata: str | Mapping[str, Any] | None = None,
        replay_userdata: Mapping[str, Any] | None = None,
        call_direction: str | None = None,
        agent_expectations: str | None = None,
        name: str | None = None,
        external_id: str | None = None,
        turns: bool = False,
        inputs: CallInputs | None = None,
    ) -> str:
        """Record a LiveKit call Bitfab did not record, from its session report, as a call trace.

        The trace goes under the integration's ``call_trace_function_key`` in
        the shape ``instrument()`` records a real call, so ``simulate_call()``,
        ``replay_calls()``, and ``run_call()`` run it like any recorded call:
        the simulated scenario is written from the imported transcript, and
        every tool ``mock_tools_on_replay`` mocks is answered with the result or
        error the report holds. Its root input carries the
        job (job ID, room, ``job_metadata``, ``replay_userdata``), its output
        the transcript, ``toolCalls``, ``endedBy`` (from the report's close
        reason), and ``callDirection``, and each user turn is a span beneath it
        named after the integration's turn key. The trace starts at the
        report's first timestamp and carries ``livekit.conversation_id``,
        ``livekit.room_sid``, ``livekit.room_name``, and ``livekit.agent`` (the
        name the agent was dispatched with) as metadata, which Bitfab returns in
        the case it was sent, as it does for every recorded call. TTS markup such as
        ``<expr type="break" .../>`` is left out of the agent's lines. Nothing
        runs and no LLM is called. A call whose other party never spoke is
        imported, with a warning that it cannot be run again. Call from
        synchronous code: from inside a running event loop it raises.

        Args:
            report: A LiveKit session report as ``SessionReport.to_dict()``
                writes it (``job_id``, ``room_id``, ``room``, ``chat_history``,
                ``close_reason``, ...), the ``SessionReport`` itself, or just
                its chat history items.
            job_metadata: The job's dispatch metadata, which reports leave out:
                the string your agent reads from ``ctx.job.metadata``, or a
                dict, stored as its JSON. Omitted, the job has empty metadata.
            replay_userdata: What a scenario run hands the agent as the scenario's
                ``userdata``, as ``instrument(session, replay_userdata=)``
                records it. Must be a dict of plain JSON values; anything else
                is left out with a warning.
            call_direction: ``"outbound"`` when the agent placed the call, so a
                scenario run casts the simulated person as the party it called;
                ``"inbound"`` or omitted casts them as the caller.
            agent_expectations: What the agent should have done in this call,
                in your words. A scenario run gives it to LiveKit to grade the call
                against, and saves LiveKit's verdict on it. Omitted, LiveKit's
                grading is not saved.
            name: The trace's title. Defaults to ``LiveKit conversation <id>``,
                with the report's job ID, else its room ID.
            external_id: Your name for this call, so importing it again finds
                the same trace: unchanged when everything imported matches,
                else updated in place, keeping its assertions, verdicts, and
                datasets. Defaults to the report's room ID. Without either,
                every import adds a new trace.
            turns: Also record each user turn as its own trace under the
                integration's key, as ``instrument()`` records a real call's
                turns, so ``run_turn()`` can run one turn on its own: the turn
                starts from the conversation before it, and its tools are
                answered from the report. Each turn's trace links to its span
                in the call's trace, and importing again finds the same turn
                traces. Off by default, which records only the call's trace.
            inputs: Called with the report as a dict, returning this call's
                ``job_metadata``, ``replay_userdata``, ``call_direction``, and
                ``agent_expectations`` in a dict, with any of them left out, or None. What it returns
                wins over the arguments of the same names. One function then
                serves every call: ``bitfab-import-livekit --inputs
                module:function`` runs it on each. The integration's
                ``redact`` is applied to what it returns.

        Returns:
            The trace ID, usable with ``bitfab-run-scenarios --trace-ids``.

        Raises:
            ValueError: Without a ``call_trace_function_key``, for a report
                with no chat history, a ``call_direction`` other than
                ``"inbound"`` or ``"outbound"``, an ``agent_expectations`` that
                is not a string, a blank ``external_id``, or
                an ``inputs`` that returns anything else.
            RuntimeError: When called inside a running event loop.
        """
        return self._import_call(
            report,
            job_metadata=job_metadata,
            replay_userdata=replay_userdata,
            call_direction=call_direction,
            agent_expectations=agent_expectations,
            name=name,
            external_id=external_id,
            turns=turns,
            inputs=inputs,
        )["id"]

    def _import_call(
        self,
        report: Any,
        *,
        job_metadata: str | Mapping[str, Any] | None = None,
        replay_userdata: Mapping[str, Any] | None = None,
        call_direction: str | None = None,
        agent_expectations: str | None = None,
        name: str | None = None,
        external_id: str | None = None,
        turns: bool = False,
        inputs: CallInputs | None = None,
        unnamed_external_id: str | None = None,
    ) -> dict[str, Any]:
        call_key = self._required_call_key("import_call()")
        if external_id is not None and not external_id.strip():
            raise ValueError(
                "import_call needs an external_id with text when one is passed."
            )
        redactor = LiveKitRedactor(self._redact)
        call = redactor.imported_call(read_report(report))
        given = call_inputs(
            inputs,
            report,
            {
                "job_metadata": job_metadata,
                "replay_userdata": replay_userdata,
                "call_direction": call_direction,
                "agent_expectations": agent_expectations,
            },
        )
        direction = checked_call_direction(given["call_direction"])
        replay_userdata = given["replay_userdata"]
        external = external_id if external_id is not None else call.room_sid
        if external is None and unnamed_external_id is not None:
            external = call.job_id or unnamed_external_id
        conversation = call.job_id or call.room_sid or external or str(uuid.uuid4())
        job: dict[str, Any] = {
            "id": call.job_id or "",
            "metadata": job_metadata_text(given["job_metadata"]),
        }
        if call.room_sid is not None:
            job["room"] = {"sid": call.room_sid, "name": call.room_name or ""}
        userdata = (
            None
            if replay_userdata is None
            else _checked_replay_userdata(replay_userdata)
        )
        if userdata:
            job["replay_userdata"] = userdata
        expectations = checked_agent_expectations(given["agent_expectations"])
        if expectations:
            job["agent_expectations"] = expectations
        job = redactor.job(job)
        metadata = {
            "livekit.conversation_id": conversation,
            "livekit.agent": call.agent_name,
            "livekit.room_sid": call.room_sid,
            "livekit.room_name": call.room_name,
        }
        imported = _ImportedCallTrace(
            call=call,
            job=job,
            output=call_output(call, direction),
            name=redactor.value(name, "job") or f"LiveKit conversation {conversation}",
            conversation=conversation,
            metadata={key: value for key, value in metadata.items() if value},
        )
        replayable = recorded_call_scenario(imported.output) is not None
        if not replayable:
            warn_once(
                f"livekit-import-unreplayable:{external or conversation}",
                f"Bitfab imported LiveKit call {conversation}, but its transcript has "
                "no line from the other party, so it cannot be run again: a scenario run "
                "writes the simulated person's part from what they said. Seed a "
                "scenario for the call key to test this situation instead.",
            )
        recording = self._import_recording(imported)
        if turns:
            recording["turnTraces"] = True
        recording_hash = content_hash(recording)
        target = self._imported_target(call_key, external)
        if target.unchanged(recording_hash):
            return {
                "id": target.final_id,
                "outcome": "unchanged",
                "replayable": replayable,
                **self._unchanged_turn_ids(imported, external, turns),
            }
        turn_targets = [
            self._imported_target(
                self._trace_function_key, _turn_external_id(external, index)
            )
            for index in (range(len(call.turns)) if turns else ())
        ]
        turn_span_ids = self._record_imported_call(
            imported,
            target.record_id,
            [
                {
                    "trace_id": turn_target.final_id,
                    "trace_function_key": self._trace_function_key,
                    "span_id": stable_uuid(turn_target.record_id, "0"),
                }
                for turn_target in turn_targets
            ],
        )
        for index, turn_target in enumerate(turn_targets):
            self._record_imported_turn_trace(
                imported,
                index,
                turn_target.record_id,
                {
                    "trace_id": target.final_id,
                    "trace_function_key": call_key,
                    "span_id": turn_span_ids[index],
                },
            )
            turn_target.save(content_hash({"call": recording_hash, "turn": index}))
        saved = target.save(recording_hash)
        result: dict[str, Any] = {
            "id": saved["traceId"],
            "outcome": saved.get("outcome") or "created",
            "replayable": replayable,
        }
        if turns:
            result["turnIds"] = [turn_target.final_id for turn_target in turn_targets]
        return result

    def _imported_target(self, key: str, external: str | None) -> _ImportTarget:
        http_client = self._client.http_client
        if external is None:
            fresh = str(uuid.uuid4())
            return _ImportTarget(http_client, key, None, fresh, fresh, None)
        found = http_client.lookup_imported_trace(key, external)
        exists = bool(found.get("exists"))
        return _ImportTarget(
            http_client,
            key,
            external,
            found["traceId"],
            str(uuid.uuid4()) if exists else found["traceId"],
            found.get("contentHash") if exists else None,
        )

    def _unchanged_turn_ids(
        self, imported: _ImportedCallTrace, external: str | None, turns: bool
    ) -> dict[str, Any]:
        if not turns:
            return {}
        return {
            "turnIds": [
                self._imported_target(
                    self._trace_function_key, _turn_external_id(external, index)
                ).final_id
                for index in range(len(imported.call.turns))
            ]
        }

    def _import_recording(self, imported: _ImportedCallTrace) -> dict[str, Any]:
        call = imported.call
        usage = [call.usage, *(turn.usage for turn in call.turns)]
        return {
            **({"usage": usage} if any(usage) else {}),
            "callKey": self._call_key,
            "turnKey": self._trace_function_key,
            "name": imported.name,
            "conversation": imported.conversation,
            "metadata": imported.metadata,
            "job": imported.job,
            "output": imported.output,
            "startedAt": call.started_at,
            "endedAt": call.ended_at,
            "openingTools": [tool_recording(tool) for tool in call.opening_tool_calls],
            "turns": [
                {
                    "userText": turn.user_text,
                    "startedAt": turn.started_at,
                    "endedAt": turn.ended_at,
                    "output": turn.output(),
                    "tools": [tool_recording(tool) for tool in turn.tool_calls],
                }
                for turn in call.turns
            ],
            "mockedTools": sorted(
                {tool.name for tool in call.tool_calls if self._should_mock(tool.name)}
            ),
        }

    def _record_imported_call(
        self,
        imported: _ImportedCallTrace,
        trace_id: str,
        turn_links: list[dict[str, str]],
    ) -> list[str]:
        client = self._client
        call_key = self._call_key
        call = imported.call
        started_at = call.started_at if call.started_at is not None else time.time()
        turn_span_ids: list[str] = []
        with recorded_clock(started_at) as clock:

            @client._integration_span(
                call_key,
                name=call_key,
                type="agent",
                finalize=lambda _value: imported.output,
                instrumentation=INSTRUMENTATION,
                waits_for_simulation_plan=False,
            )
            async def call_root(
                _scenario: dict[str, Any] | None, _job: dict[str, Any] | None
            ) -> None:
                trace = get_current_trace()
                trace.set_session_id(imported.conversation)
                trace.set_name(imported.name)
                trace.set_metadata(imported.metadata)
                _add_contexts(call.usage)
                for tool in call.opening_tool_calls:
                    await self._record_imported_tool(tool, clock, call_key)
                for index, turn in enumerate(call.turns):
                    link = turn_links[index] if index < len(turn_links) else None
                    turn_span_ids.append(
                        await self._record_imported_turn(turn, clock, link)
                    )
                clock.move_to(call.ended_at)

            client._seed_trace(
                call_key,
                call_root,
                args=(None, imported.job),
                kwargs=None,
                metadata=None,
                session_id=None,
                name=None,
                sandboxes=None,
                trace_id=trace_id,
            )
        return turn_span_ids

    async def _record_imported_turn(
        self,
        turn: ImportedTurn,
        clock: RecordedClock,
        link: dict[str, str] | None,
    ) -> str:
        clock.move_to(turn.started_at)
        call_key = self._call_key

        @self._client._integration_span(
            call_key,
            name=self._trace_function_key,
            type="agent",
            finalize=lambda _value: turn.output(),
            instrumentation=INSTRUMENTATION,
        )
        async def turn_span(_user_input: str) -> str:
            span = _get_span_stack()[-1]
            if link is not None:
                span["nestedTrace"] = link
            _add_contexts(turn.usage)
            for tool in turn.tool_calls:
                await self._record_imported_tool(tool, clock, call_key)
            clock.move_to(turn.ended_at)
            return span["spanId"]

        return await turn_span(turn.user_text)

    def _record_imported_turn_trace(
        self,
        imported: _ImportedCallTrace,
        index: int,
        trace_id: str,
        enclosing: dict[str, str],
    ) -> None:
        client = self._client
        key = self._trace_function_key
        turn = imported.call.turns[index]
        kept, dropped = most_recent_within_budget(imported.call.history_before(turn))
        history: dict[str, Any] = {"items": kept, "job": imported.job}
        if dropped:
            history["droppedItems"] = dropped
        started_at = turn.started_at
        if started_at is None:
            started_at = imported.call.started_at or time.time()
        with recorded_clock(started_at) as clock, stable_ids(trace_id):

            @client._integration_span(
                key,
                name=key,
                type="agent",
                finalize=lambda _value: turn.output(),
                instrumentation=INSTRUMENTATION,
                waits_for_simulation_plan=False,
            )
            async def turn_root(_user_input: str) -> None:
                root = _trace_root_span_context()
                root["enclosingTrace"] = enclosing
                trace = get_current_trace()
                trace.set_session_id(imported.conversation)
                trace.set_name(
                    turn_trace_name(
                        "LiveKit conversation", imported.conversation, index
                    )
                )
                trace.set_metadata({**imported.metadata, "livekit.turn_index": index})
                CurrentSpan(root).add_context(
                    create_integration_fixture_context(
                        history_fixture_name(key), history
                    )
                )
                _add_contexts(turn.usage)
                for tool in turn.tool_calls:
                    await self._record_imported_tool(tool, clock, key)
                clock.move_to(turn.ended_at)

            client._seed_trace(
                key,
                turn_root,
                args=(turn.user_text,),
                kwargs=None,
                metadata=None,
                session_id=None,
                name=None,
                sandboxes=None,
                trace_id=trace_id,
            )

    async def _record_imported_tool(
        self, tool: ImportedToolCall, clock: RecordedClock, key: str
    ) -> None:
        if not tool.answered:
            return
        clock.move_to(tool.called_at)

        @self._client._integration_span(
            key,
            name=tool.name,
            type="function",
            capture_when="nested",
            mock_on_replay=self._should_mock(tool.name),
            instrumentation=INSTRUMENTATION,
        )
        async def execute(_arguments: Any) -> Any:
            clock.move_to(tool.answered_at)
            return tool.recorded_result()

        await execute(tool.arguments)

    def _required_call_key(self, caller: str) -> str:
        if self._call_trace_function_key is None:
            raise ValueError(
                f"{caller} runs whole calls, so it needs an integration made "
                "with call_trace_function_key."
            )
        return self._call_trace_function_key

    def _call_replay_options(
        self,
        caller: str,
        *,
        entrypoint: str,
        mode: SimulationMode,
        lk_command: list[str],
        adapt_scenario: AdaptScenario | None,
        max_concurrency: int | None,
        attempts: int,
        replay_options: dict[str, Any],
    ) -> dict[str, Any]:
        refused = sorted({"concurrency", "process_launcher"} & set(replay_options))
        if refused:
            raise ValueError(
                f"{caller} runs calls in jobs LiveKit starts, so it does not "
                f"take {', '.join(refused)}. Use max_concurrency and attempts."
            )
        _check_max_concurrency(max_concurrency)
        unsent = sorted(
            name
            for name in ("experimental_selective_replay", "mock_override")
            if replay_options.get(name) is not None
        )
        if unsent:
            raise ValueError(
                f"{caller} runs each call in a LiveKit job, a separate process "
                f"that {', '.join(unsent)} cannot be sent to. Use adapt_scenario or "
                "adapt_inputs to change what a call starts with, and "
                "register_mock_override() on the Bitfab client in your agent to "
                "replace what a tool returns."
            )
        adapt_inputs = replay_options.get("adapt_inputs")
        if adapt_inputs is not None and adapt_scenario is not None:
            raise ValueError(
                f"{caller} takes adapt_scenario or adapt_inputs, not both: each "
                "returns the scenario a call runs."
            )
        sandboxes = sandbox_settings_for_job(replay_options.get("sandboxes"))
        if replay_options.get("dry_run"):
            replay_options.pop("adapt_inputs", None)
            return {"attempts": attempts, **replay_options}
        return {
            "concurrency": ReplayConcurrency(primitive="process", attempts=attempts),
            "process_launcher": build_livekit_simulate_launcher(
                self._client,
                entrypoint=entrypoint,
                lk_command=lk_command,
                mode=mode,
                mock=replay_options.get("mock", "marked"),
                max_concurrency=max_concurrency,
                adapt_scenario=adapt_scenario,
                adapt_inputs=adapt_inputs,
                sandboxes=sandboxes,
                sandbox_modes=replay_options.get("sandbox_modes"),
                on_item_start=replay_options.get("on_item_start"),
                on_item_finish=replay_options.get("on_item_finish")
                or replay_options.get("on_progress"),
                redact_text=LiveKitRedactor(self._redact).value,
            ),
            **replay_options,
        }

    async def _simulate_call(
        self,
        simulation: SimulationContext,
        *,
        build_session: Builder,
        build_agent: Builder,
        build_user_llm: Builder,
        max_user_turns: int,
        on_simulation_end: Callable[[SimulationContext], Any] | None,
    ) -> dict[str, Any]:
        session = self.instrument(await _built(build_session()))
        agent = await _built(build_agent())
        user_llm = await _built(build_user_llm())
        recorder: _SessionRecorder = session.__dict__[_RECORDER_ATTRIBUTE]
        recorder.live_tools = True
        log = _CallLog()
        instructions = simulation.scenario.instructions
        ended_by = "turn_limit"
        try:
            log.add(await session.start(agent, capture_run=True))
            user_turns = 0
            while not _is_ending(session) and user_turns < max_user_turns:
                reply = await self._simulated_user_reply(
                    user_llm, instructions, log, recorder.redactor
                )
                line = reply["text"]
                if line:
                    user_turns += 1
                    log.transcript.append({"role": "user", "text": line})
                    log.add(await session.run(user_input=line, input_modality="audio"))
                if reply["hungUp"] or not line:
                    ended_by = "user"
                    break
            if ended_by != "user" and _is_ending(session):
                ended_by = "agent"
        except Exception as error:
            if recorder.replay_errors:
                raise recorder.replay_errors[0] from error
            raise
        finally:
            await session.aclose()
        if recorder.replay_errors:
            raise recorder.replay_errors[0]
        output = log.output(ended_by)
        if on_simulation_end is not None:
            await _built(on_simulation_end(simulation))
            if simulation.user_verdict is not None:
                output["failedCheck"] = simulation.user_verdict.reason
        return recorder.redactor.call_output(output)

    async def _simulated_user_reply(
        self,
        user_llm: lk_llm.LLM,
        instructions: str,
        log: _CallLog,
        redactor: LiveKitRedactor,
    ) -> dict[str, Any]:
        request = {"instructions": instructions, "transcript": list(log.transcript)}

        @self._client._integration_span(
            self._call_key,
            name=SIMULATED_USER_SPAN_NAME,
            type="llm",
            finalize=lambda reply: {
                **reply,
                "text": redactor.value(reply["text"], "message"),
            },
            instrumentation=INSTRUMENTATION,
        )
        async def simulated_user(_recorded: dict[str, Any]) -> dict[str, Any]:
            text: list[str] = []
            hung_up = False
            async with user_llm.chat(
                chat_ctx=_simulated_user_context(request),
                tools=[_hang_up_tool()],
            ) as stream:
                async for chunk in stream:
                    if chunk.delta is None:
                        continue
                    text.append(chunk.delta.content or "")
                    hung_up = hung_up or any(
                        call.name == HANG_UP_TOOL_NAME
                        for call in chunk.delta.tool_calls
                    )
            return {"text": "".join(text).strip(), "hungUp": hung_up}

        return await simulated_user(
            {
                "instructions": redactor.value(instructions, "scenario"),
                "transcript": redactor.transcript(request["transcript"]),
            }
        )

    @property
    def _call_key(self) -> str:
        return self._call_trace_function_key or self._trace_function_key

    def _recorded_fixture(self) -> Any:
        replay_context = _replay_context.get()
        if replay_context is None:
            return None
        fixtures = replay_context.get(INTEGRATION_FIXTURES_KEY) or {}
        return fixtures.get(history_fixture_name(self._trace_function_key))

    def _replayed_job(self) -> dict[str, str] | None:
        fixture = self._recorded_fixture()
        job = fixture.get("job") if isinstance(fixture, dict) else None
        return job if isinstance(job, dict) else None

    async def _restore_history(self, agent: Agent) -> None:
        if _replay_context.get() is None:
            return
        fixture = self._recorded_fixture()
        if not isinstance(fixture, dict) or not isinstance(fixture.get("items"), list):
            if fixture is not None:
                warn_once(
                    f"livekit-replay-conversation-unavailable:{self._trace_function_key}",
                    f'A "{self._trace_function_key}" turn being run again had a recorded '
                    "conversation that was too large to keep, so it runs without "
                    "the earlier turns.",
                )
            return
        if fixture.get("droppedItems"):
            warn_once(
                f"livekit-replay-conversation-trimmed:{self._trace_function_key}",
                f'A "{self._trace_function_key}" turn being run again had a conversation '
                "too large to record in full, so it runs with only the most "
                f"recent {len(fixture['items'])} items.",
            )
        if fixture.get("agent") not in (None, _agent_name(agent)):
            warn_once(
                f"livekit-replay-agent-differs:{self._trace_function_key}",
                f'A "{self._trace_function_key}" turn being run again was recorded while '
                f"{fixture['agent']} was the active agent, but build_agent returned "
                f"{_agent_name(agent)}, so the scenario run uses that agent.",
            )
        restored = lk_llm.ChatContext.from_dict({"items": fixture["items"]})
        await agent.update_chat_ctx(restored, exclude_invalid_function_calls=False)

    def _should_mock(self, tool_name: str) -> bool:
        return mocks_tool(self._mock_tools_on_replay, tool_name)

    def _tool_fallback(self, tool_name: str) -> ToolFallback | None:
        return fallback_for_tool(self._mock_tools_on_replay, tool_name)

    def _placeholder_when_unrecorded(self, tool_name: str) -> Callable[[], Any] | None:
        return placeholder_when_unrecorded(self._mock_tools_on_replay, tool_name)

    def _runs_when_unrecorded(self) -> bool:
        return self._mock_tools_on_replay == RECORDED_OR_LIVE

    def _recording_trace_function_key(self) -> str:
        session = subtree.current_session()
        return session.label if session is not None else self._trace_function_key

    async def _assert_replay_tool_call_is_safe(
        self,
        tool_name: str,
        should_mock: bool,
        arguments: dict[str, Any],
        trace_function_key: str | None = None,
    ) -> None:
        replay_context = _replay_context.get()
        if not replay_context or replay_context.get("mock_tree") is None:
            return
        trace_function_key = trace_function_key or self._recording_trace_function_key()
        recordings = MATCHER.key_for(
            replay_context,
            trace_function_key=trace_function_key,
            span_name=tool_name,
            variant_chain=self._client._current_variant_chain(),
        )
        if answers_from_recording(replay_context, should_mock):
            await MATCHER.load_recorded_arguments_async(replay_context, recordings)
        call_index, mock_entry = MATCHER.peek(
            replay_context,
            recordings,
            arguments,
            next_when_unmatched=self._tool_fallback(tool_name) == NEXT_RECORDED,
        )
        node = SpanNodeMeta(
            trace_function_key=trace_function_key,
            span_name=tool_name,
            type="function",
            original_span_id=(mock_entry.get("sourceSpanId") if mock_entry else None),
        )
        has_matching_override = any(
            subtree.unrecorded(override.match, node)
            for override in replay_context.get("mock_overrides", [])
        )
        expects_recorded_output = replay_context.get("mock_strategy") == "all" or (
            replay_context.get("mock_strategy") == "marked" and should_mock
        )
        if (
            not has_matching_override
            and expects_recorded_output
            and not mock_entry
            and fails_when_unrecorded(
                self._mock_tools_on_replay,
                tool_name,
                replay_context.get("mock_strategy"),
            )
        ):
            raise RuntimeError(
                no_recorded_result(
                    "LiveKit",
                    tool_name,
                    call_index + 1,
                    arguments,
                    MATCHER.recorded_arguments(replay_context, recordings),
                )
            )


@dataclass
class _ImportedCallTrace:
    call: ImportedCall
    job: dict[str, Any]
    output: dict[str, Any]
    name: str
    conversation: str
    metadata: dict[str, str]


@dataclass
class _ImportTarget:
    http_client: Any
    key: str
    external: str | None
    final_id: str
    record_id: str
    content_hash: str | None

    def unchanged(self, recording_hash: str) -> bool:
        return self.external is not None and self.content_hash == recording_hash

    def save(self, recording_hash: str) -> dict[str, Any]:
        if self.external is None:
            return {"traceId": self.final_id, "outcome": "created"}
        return self.http_client.save_imported_trace(
            self.key, self.external, recording_hash, self.record_id
        )


def _turn_external_id(external: str | None, index: int) -> str | None:
    return None if external is None else f"{external}:turn-{index}"


def _check_max_concurrency(max_concurrency: Any) -> None:
    if max_concurrency is not None and (
        not isinstance(max_concurrency, int)
        or isinstance(max_concurrency, bool)
        or not 1 <= max_concurrency <= MAX_CONCURRENT_SCENARIOS
    ):
        raise ValueError(
            "max_concurrency must be an integer between 1 and "
            f"{MAX_CONCURRENT_SCENARIOS}, the most LiveKit runs at once in one "
            f"simulation run (got {max_concurrency!r})."
        )


CALL_IN_ANOTHER_TRACE = (
    "A LiveKit whole call that ran inside another trace is recorded only in that "
    "trace and cannot be run again on its own. Run the trace around it, or start "
    "the session outside that trace and record again."
)


def _runs_in_livekit(caller: str) -> Callable[..., Any]:
    def run_in_livekit(*_recorded_inputs: Any) -> None:
        raise RuntimeError(
            f"{caller} runs each call in a LiveKit job, never in this process."
        )

    run_in_livekit._bitfab_nothing_to_replay = CALL_IN_ANOTHER_TRACE  # type: ignore[attr-defined]
    setattr(run_in_livekit, RUNS_ELSEWHERE_ATTRIBUTE, "a LiveKit job")
    return run_in_livekit


def _is_ending(session: AgentSession) -> bool:
    return bool(session._is_closing())


async def _skip_on_enter() -> None:
    return None


@dataclass
class _CallLog:
    transcript: list[dict[str, str]] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)

    def add(self, result: RunResult | None) -> None:
        if result is None:
            return
        for event in result.events:
            if isinstance(event, ChatMessageEvent) and event.item.role == "assistant":
                text = event.item.text_content or ""
                if text:
                    self.transcript.append({"role": "agent", "text": text})
            elif isinstance(event, FunctionCallEvent):
                self.tool_calls.append(
                    {
                        "name": event.item.name,
                        "arguments": parse_json(event.item.arguments),
                    }
                )

    def output(self, ended_by: str) -> dict[str, Any]:
        return {
            "transcript": list(self.transcript),
            "toolCalls": list(self.tool_calls),
            "endedBy": ended_by,
        }


def _scenario_instructions(scenario: Any) -> str:
    instructions = scenario.get("instructions") if isinstance(scenario, dict) else None
    if not isinstance(instructions, str) or not instructions.strip():
        raise ValueError(
            "run_call() takes a LiveKit scenario with instructions for the "
            "simulated user, the same field scenarios.yaml uses."
        )
    return instructions


def _dispatch_attribute(scenario: dict[str, Any], job_id: str) -> str:
    userdata = scenario.get("userdata")
    tags = scenario.get("tags")
    dispatch = agent_simulation.SimulationDispatch(
        simulation_run_id=RUN_CALL_SIMULATION_RUN_ID,
        job_id=job_id,
        scenario=agent_simulation.Scenario(
            id=str(scenario.get("id") or ""),
            label=str(scenario.get("label") or ""),
            instructions=_scenario_instructions(scenario),
            agent_expectations=str(scenario.get("agent_expectations") or ""),
            tags=(
                {str(key): str(value) for key, value in tags.items()}
                if isinstance(tags, dict)
                else {}
            ),
            userdata=json.dumps(userdata) if userdata else "",
        ),
    )
    return json_format.MessageToJson(dispatch)


def _simulated_user_context(request: dict[str, Any]) -> lk_llm.ChatContext:
    chat_ctx = lk_llm.ChatContext.empty()
    chat_ctx.add_message(
        role="system",
        content=SIMULATED_USER_PROMPT.format(instructions=request["instructions"]),
    )
    transcript = request["transcript"]
    if not transcript or transcript[0]["role"] == "user":
        chat_ctx.add_message(role="user", content=CALL_STARTED_NOTE)
    for line in transcript:
        chat_ctx.add_message(
            role="user" if line["role"] == "agent" else "assistant",
            content=line["text"],
        )
    return chat_ctx


async def _hang_up() -> None:
    return None


def _hang_up_tool() -> Any:
    return lk_llm.function_tool(
        _hang_up,
        name=HANG_UP_TOOL_NAME,
        description="End the conversation. Call it when you are done talking.",
    )
