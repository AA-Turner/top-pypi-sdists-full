"""Map Unified Harness GenAI operation events to Observability SDK telemetry.

`GenAITelemetrySink` is an `ObservabilitySink`: it emits agent, model, and
tool telemetry (spans today; the SDK may also emit metrics/logs) as started and
finished events arrive on separate `emit()` calls.

The Observability SDK is an optional dependency (install
`mistralai-vibe-harness[observability]`) imported lazily, so the harness
imports without it; constructing the sink without it raises `ImportError`.
It must also be configured at startup (`observability.configure(...)`) or given
an isolated `telemetry` facade, otherwise emitted operations are no-ops.
"""

import json
from types import ModuleType
from typing import TYPE_CHECKING, assert_never, cast

from ..core import protocol as core_protocol
from .completion.models import CompletionUsage
from .content_encryption import ENCRYPTED_ERROR_TEXT
from .genai import (
    AgentOperationCompleted,
    AgentOperationFailed,
    AgentOperationFinished,
    AgentOperationInterrupted,
    AgentOperationStarted,
    GenAIAgentIdentity,
    GenAIRootTraceParent,
    GenAISpanParent,
    GenAIToolOperation,
    HookOperationFinished,
    ModelOperationCancelled,
    ModelOperationCompleted,
    ModelOperationErrored,
    ModelOperationFailed,
    ModelOperationFinished,
    ModelOperationStarted,
    ToolApprovalOutcome,
    ToolOperationCancelled,
    ToolOperationCompleted,
    ToolOperationFailed,
    ToolOperationFinished,
    ToolOperationNotRun,
    ToolOperationStarted,
    TraceContext,
)
from .genai_semconv import (
    agent_output_messages,
    completion_output_messages,
    hook_reason,
    split_completion_input_messages,
    tool_definitions,
    tool_result,
)
from .logging import get_logger
from .observability import (
    CallbackWaitFinished,
    ContextCompactionFinished,
    ModelAttemptFinished,
    ModelAttemptStarted,
    ObservabilityEvent,
    SessionCommandFinished,
    ToolCategory,
    ToolRunCancelled,
    TurnFinished,
)

if TYPE_CHECKING:
    from mistralai.observability.otel import Observability, Operation
    from mistralai.observability.otel.hooks import OperationDataValue
    from mistralai.observability.otel.models import GenAiMessage as OtelGenAiMessage
    from opentelemetry.trace import Link
    from opentelemetry.util.types import AttributeValue

logger = get_logger(__name__)

_NANOS_PER_MILLI = 1_000_000
# The default of `GenAITelemetrySink(max_content_chars=...)`: the most characters a span keeps of
# a tool's arguments or result, a hook's reason, the Session inputs, or an error text. A tool, a
# hook or a program can fill these values with any size, and span redaction runs regexes over
# every character inside the Workflow task, which Temporal fails after 2 s and retries without end.
# The same number as `MAX_KEPT_TOOL_FIELD_BYTES` (the largest extra field kept on a listed tool),
# counted in characters. This one bounds redaction time: keep it if that limit grows.
# shortcut: the cap is per value, so many large values in one Workflow task still add up; move to
# a per-task budget if a worker logs TMPRL1101 with many parallel tool calls.
# shortcut: the default JWT pattern takes time quadratic in one long run of text such as
# `eyJ-eyJ-` (no linear pattern matches the same text in Python `re`). At this cap, a tool call
# whose arguments and result are both such text takes up to 1.5 s on a 2-core worker; redact
# outside the Workflow task if workers log TMPRL1101 on such text.
MAX_SPAN_CONTENT_CHARS = 32 * 1024
# Tool failure codes whose message can be the user's own text: an approval's deny reason, or
# a pre_tool_call hook's skip reason.
_CONTENT_MESSAGE_CODES = frozenset({"permission_denied", "tool_skipped"})

# The parent agent's `gen_ai.conversation.id` on a subagent's spans. GenAI
# conventions define no such attribute, so it mirrors that name in our namespace.
ATTR_MISTRAL_CONVERSATION_PARENT_ID = "mistral.conversation.parent.id"
# The Turn a span belongs to, within its `gen_ai.conversation.id`. Turn ids are
# unique only within one Session, so match it together with the conversation.
ATTR_MISTRAL_TURN_ID = "mistral.turn.id"
ATTR_MISTRAL_CONNECTOR_ID = "mistral.connector.id"
ATTR_MISTRAL_MODEL_PURPOSE = "mistral.model.purpose"
ATTR_MISTRAL_MODEL_ATTEMPT = "mistral.model.attempt"
# Set on a tool span when a replacement implementation, such as a test double,
# produced the result instead of the tool itself.
ATTR_MISTRAL_TOOL_MOCKED = "mistral.tool.mocked"
ATTR_MISTRAL_TOOL_APPROVAL = "mistral.tool.approval"
HOOK_OPERATION_NAME = "execute_hook"
ATTR_MISTRAL_HOOK_POINT = "mistral.hook.point"
ATTR_MISTRAL_HOOK_IDS = "mistral.hook.ids"
ATTR_MISTRAL_HOOK_OUTCOME = "mistral.hook.outcome"
ATTR_MISTRAL_HOOK_REASON = "mistral.hook.reason"
# The Session inputs of an agent span's Session, as one JSON object. GenAI
# conventions define no such attribute.
ATTR_MISTRAL_SESSION_INPUTS = "mistral.session.inputs"
# Whether the agent span's Turn offered the model `search_tool_functions`, read when it ended.
ATTR_MISTRAL_TOOL_DISCOVERY_OFFERED = "mistral.tool_discovery.offered"


def _load_observability_api() -> "tuple[Observability, ModuleType]":
    try:
        from mistralai.observability.otel import observability
        from mistralai.observability.otel import semconv_constants as genai
    except ImportError as exc:
        raise ImportError(
            "GenAI telemetry requires the observability extra: "
            "install 'mistralai-vibe-harness[observability]'."
        ) from exc
    return observability, genai


class GenAITelemetrySink:
    """Bridge GenAI operation events to Observability SDK operations.

    Each event arrives on its own `emit()` call, and a host may move a
    Session to another process while an agent or tool operation is open, as the
    Workflow host does on worker moves, replay, and Continue-As-New. The
    sink therefore never relies on ambient OTel context, and emits spans
    from the durable data the events carry rather than from live span handles:

    - Agent and tool spans are emitted once, complete, from their Finished
      event. The Runtime carries their serialized parent, deterministic span id,
      start-side content, and recorded timestamps on that event.
    - Model spans keep a live handle between Started and Finished because both
      run inside one completion attempt (in the Workflow host, one activity
      attempt), and are parented explicitly on the serialized agent context
      carried by the Started event.

    The local host uses the same Finished-only emission: the local Session manager
    gives each root Turn its trace parent, and subagent Turns take theirs from the
    tool call that started them. `AgentOperationStarted` and `ToolOperationStarted`
    exist for sinks that trace live; this sink ignores them.

    Parents are passed as explicit trace and span ids rather than as an OTel
    context, so SDK parent selection never depends on which span is current.
    Explicit parents are always sampled, so the sampling decision serialized on
    the turn's trace context is honoured here: events without a serialized
    parent, or whose parent is not sampled, emit nothing.
    """

    def __init__(
        self,
        *,
        include_content: bool = False,
        include_error_text: bool = True,
        max_content_chars: int = MAX_SPAN_CONTENT_CHARS,
        telemetry: "Observability | None" = None,
    ) -> None:
        default_obs, self._genai = _load_observability_api()
        self._obs: Observability = default_obs if telemetry is None else telemetry
        self._include_content: bool = include_content
        # Off for a worker whose Session content must not leave it: an error text can quote content.
        self._include_error_text: bool = include_error_text
        # Redaction time grows with it: see `MAX_SPAN_CONTENT_CHARS` before raising it.
        self._max_content_chars: int = max_content_chars
        self._model_spans: dict[str, Operation] = {}
        # Runtime-executed built-ins map to `extension`; caller-provided tools
        # map to `function` (imperfect: some provided tools call external APIs,
        # which the coarse GenAI tool-type taxonomy cannot express). The lookup
        # is strict so a newly added ToolCategory fails loud instead of being
        # silently mislabelled.
        self._tool_type_by_category: dict[ToolCategory, str] = {
            "runtime_builtin": self._genai.TOOL_TYPE_EXTENSION,
            "provided": self._genai.TOOL_TYPE_FUNCTION,
        }
        # Built-in completion config types whose name is not the GenAI
        # convention's well-known `gen_ai.provider.name` value. Other types
        # (including extensions) pass through unchanged.
        self._provider_name_by_config_type: dict[str, str] = {
            "mistral": self._genai.PROVIDER_NAME_MISTRAL_AI,
            "openai_responses": self._genai.PROVIDER_NAME_OPENAI,
            "vertex_anthropic": self._genai.PROVIDER_NAME_GCP_VERTEX_AI,
            "bedrock_anthropic": self._genai.PROVIDER_NAME_AWS_BEDROCK,
            "gemini": self._genai.PROVIDER_NAME_GCP_GEMINI,
        }

    def _error_text(self, message: str | None) -> str | None:
        if message is None:
            return None
        if not self._include_error_text:
            return ENCRYPTED_ERROR_TEXT
        return self._capped_text(message)

    def emit(self, event: ObservabilityEvent) -> None:
        match event:
            case (
                AgentOperationStarted()
                | ToolOperationStarted()
                | ToolRunCancelled()
                | ModelAttemptStarted()
                | ModelAttemptFinished()
                | SessionCommandFinished()
                | TurnFinished()
                | CallbackWaitFinished()
                | ContextCompactionFinished()
            ):
                return
            case AgentOperationFinished():
                self._emit_agent(event)
            case ModelOperationStarted():
                self._start_model(event)
            case ModelOperationFinished():
                self._finish_model(event)
            case ToolOperationFinished():
                self._emit_tool(event)
            case ToolOperationNotRun():
                self._emit_tool_span(
                    event, event.operation, duration_seconds=event.duration_seconds
                )
            case HookOperationFinished():
                self._emit_hook(event)
            case _:
                assert_never(event)

    def _emit_agent(self, event: AgentOperationFinished) -> None:
        operation_state = event.operation
        if (
            operation_state is None
            or operation_state.started_at_unix_ms is None
            or operation_state.finished_at_unix_ms is None
        ):
            return
        parent = operation_state.parent
        operation: Operation
        match parent:
            case GenAISpanParent():
                if not parent.trace_context.sampled:
                    return
                # Use the identity supplied by the span parent, if any.
                agent = parent.agent or GenAIAgentIdentity()
                operation = self._obs.agent(
                    agent.name,
                    agent_id=agent.id,
                    description=agent.description,
                    conversation_id=parent.conversation_id,
                    include_content=self._include_content,
                    trace_id=parent.trace_context.trace_id,
                    parent_span_id=parent.trace_context.span_id,
                    attributes=_span_attributes(turn_id=event.turn_id, parent=parent),
                )
                operation.start(
                    set_current_context=False,
                    span_id=operation_state.span_id,
                    start_time_unix_nano=operation_state.started_at_unix_ms * _NANOS_PER_MILLI,
                )
            case GenAIRootTraceParent():
                # The turn entry span roots the isolated GenAI trace and links to its cause.
                agent = parent.agent or GenAIAgentIdentity()
                operation = self._obs.agent(
                    agent.name,
                    agent_id=agent.id,
                    description=agent.description,
                    conversation_id=parent.conversation_id,
                    include_content=self._include_content,
                    attributes=_span_attributes(turn_id=event.turn_id),
                )
                operation.start(
                    set_current_context=False,
                    span_id=operation_state.span_id,
                    trace_id=parent.trace_id,
                    links=[] if parent.link_context is None else [_span_link(parent.link_context)],
                    start_time_unix_nano=operation_state.started_at_unix_ms * _NANOS_PER_MILLI,
                )
            case _:
                assert_never(parent)
        if self._include_content and event.session_inputs:
            operation.set_attribute(
                ATTR_MISTRAL_SESSION_INPUTS,
                _structured_attribute(self._capped_object(event.session_inputs, "session_inputs")),
            )
        operation.set_attribute(ATTR_MISTRAL_TOOL_DISCOVERY_OFFERED, event.tool_discovery_offered)
        error_type: str | None = None
        error_message: str | None = None
        match event.outcome:
            case AgentOperationCompleted() as outcome:
                output_messages = (
                    self._capped_messages(
                        agent_output_messages(outcome.output, outcome.stop_reason),
                        "output_messages",
                    )
                    if self._include_content
                    else None
                )
                finish_reasons = [outcome.stop_reason] if outcome.stop_reason else None
                if output_messages is not None or finish_reasons is not None:
                    operation.completion(
                        output_messages=output_messages, finish_reasons=finish_reasons
                    )
            case AgentOperationFailed() as outcome:
                error_type = outcome.error.code
                error_message = outcome.error.message
            case AgentOperationInterrupted():
                # Interruption is a normal terminal state, not an error.
                pass
            case _:
                assert_never(event.outcome)
        # Start and end are wall-clock reads in separate transactions; a clock
        # step back between them must not yield a negative duration.
        finished_at_unix_ms = max(
            operation_state.finished_at_unix_ms, operation_state.started_at_unix_ms
        )
        operation.end(
            error_type=error_type,
            error_message=self._error_text(error_message),
            end_time_unix_nano=finished_at_unix_ms * _NANOS_PER_MILLI,
        )

    def _start_model(self, event: ModelOperationStarted) -> None:
        parent = event.parent
        if parent is None or not parent.trace_context.sampled:
            return
        operation: Operation = self._obs.operation(
            self._genai.OPERATION_NAME_CHAT,
            model=event.model,
            provider=self._provider_name_by_config_type.get(event.provider, event.provider),
            include_content=self._include_content,
            conversation_id=parent.conversation_id,
            trace_id=parent.trace_context.trace_id,
            parent_span_id=parent.trace_context.span_id,
            attributes={
                **_span_attributes(turn_id=event.turn_id, parent=parent),
                ATTR_MISTRAL_MODEL_PURPOSE: event.purpose,
                ATTR_MISTRAL_MODEL_ATTEMPT: event.attempt,
            },
        )
        # Request attributes must be set before start(): the SDK snapshots
        # structured span attributes at start; later mutations are not flushed.
        operation.request_max_tokens = event.sampling.max_tokens
        operation.request_temperature = event.sampling.temperature
        operation.request_top_p = event.sampling.top_p
        operation.request_reasoning_level = event.sampling.reasoning_level
        operation.request_stream = event.request_stream
        operation.output_type = event.output_type
        _set_agent(operation, parent.agent)
        if self._include_content:
            if event.request.tools:
                operation.tool_definitions = tool_definitions(event.request.tools)
            instructions, input_messages = split_completion_input_messages(event.request.messages)
            if instructions is not None:
                operation.system_instructions = instructions
            operation.input_messages = input_messages
        operation.start(set_current_context=False)
        self._model_spans[_model_key(event.action_id, event.attempt)] = operation

    def _finish_model(self, event: ModelOperationFinished) -> None:
        operation = self._model_spans.pop(_model_key(event.action_id, event.attempt), None)
        if operation is None:
            return
        usage: CompletionUsage | None = None
        output_messages = None
        finish_reasons: list[str] | None = None
        error_type: str | None = None
        error_message: str | None = None
        match event.outcome:
            case ModelOperationCompleted() as outcome:
                usage = outcome.usage
                if self._include_content:
                    output_messages = completion_output_messages(outcome.response)
                finish_reasons = [outcome.response.finish_reason]
            case ModelOperationFailed() as outcome:
                usage = outcome.usage
                error_type = outcome.failure.kind
                error_message = outcome.failure.message
            case ModelOperationCancelled():
                # Cancellation is a normal terminal state, not an error.
                pass
            case ModelOperationErrored() as outcome:
                error_type = outcome.error_type
            case _:
                assert_never(event.outcome)
        if (
            event.response_id is not None
            or event.response_model is not None
            or event.time_to_first_token_seconds is not None
            or usage is not None
            or output_messages is not None
            or finish_reasons is not None
        ):
            operation.completion(
                response_id=event.response_id,
                response_model=event.response_model,
                output_messages=output_messages,
                finish_reasons=finish_reasons,
                input_tokens=usage.input_tokens if usage is not None else None,
                output_tokens=usage.output_tokens if usage is not None else None,
                cache_read_input_tokens=(usage.cache_read_tokens or None) if usage else None,
                cache_creation_input_tokens=(usage.cache_write_tokens or None) if usage else None,
                reasoning_output_tokens=(usage.reasoning_tokens or None) if usage else None,
                response_time_to_first_chunk=event.time_to_first_token_seconds,
            )
        operation.end(error_type=error_type, error_message=self._error_text(error_message))

    def _emit_tool(self, event: ToolOperationFinished) -> None:
        # A call with no duration has no span data either; the check also narrows the type.
        if event.operation is None or event.duration_seconds is None:
            return
        self._emit_tool_span(
            event,
            event.operation,
            duration_seconds=event.duration_seconds,
            approval=event.approval,
            mocked=event.mocked,
        )

    def _emit_tool_span(
        self,
        event: ToolOperationFinished | ToolOperationNotRun,
        operation_state: GenAIToolOperation,
        *,
        duration_seconds: float,
        approval: ToolApprovalOutcome | None = None,
        mocked: bool = False,
    ) -> None:
        if not operation_state.parent.trace_context.sampled:
            return
        parent = operation_state.parent
        operation: Operation = self._obs.tool(
            event.tool_name,
            call_id=event.call_id,
            tool_type=self._tool_type_by_category[event.category],
            arguments=self._capped_object(dict(operation_state.arguments), "arguments")
            if self._include_content
            else None,
            conversation_id=parent.conversation_id,
            trace_id=parent.trace_context.trace_id,
            parent_span_id=parent.trace_context.span_id,
            attributes=_span_attributes(
                turn_id=event.turn_id,
                parent=parent,
                connector_id=operation_state.connector_id,
            ),
        )
        _set_agent(operation, parent.agent)
        start_time_unix_nano = operation_state.started_at_unix_ms * _NANOS_PER_MILLI
        operation.start(
            set_current_context=False,
            span_id=operation_state.span_id,
            start_time_unix_nano=start_time_unix_nano,
        )
        if approval is not None:
            operation.set_attribute(ATTR_MISTRAL_TOOL_APPROVAL, approval)
        if mocked:
            operation.set_attributes({ATTR_MISTRAL_TOOL_MOCKED: True})
        error_type: str | None = None
        error_message: str | None = None
        match event.outcome:
            case ToolOperationCompleted() as outcome:
                self._record_tool_result(operation, outcome.result)
            case ToolOperationFailed() as outcome:
                # The GenAI convention records a result that reports an error too, such as
                # a failed command's output. A failure with no content or output has none.
                if outcome.result.content or outcome.result.structured_content is not None:
                    self._record_tool_result(operation, outcome.result)
                error_type = outcome.result.error.code
                error_message = outcome.result.error.message
                if not self._include_content and error_type in _CONTENT_MESSAGE_CODES:
                    # An approver's deny reason or a hook's skip reason is content.
                    error_message = None
            case ToolOperationCancelled():
                # Cancellation is a normal terminal state, not an error.
                pass
            case _:
                assert_never(event.outcome)
        operation.end(
            error_type=error_type,
            error_message=self._error_text(error_message),
            end_time_unix_nano=start_time_unix_nano + round(duration_seconds * 1e9),
        )

    def _emit_hook(self, event: HookOperationFinished) -> None:
        operation_state = event.operation
        parent = operation_state.parent
        if not parent.trace_context.sampled:
            return
        attributes: dict[str, AttributeValue] = {
            **_span_attributes(turn_id=event.turn_id, parent=parent),
            ATTR_MISTRAL_HOOK_POINT: event.hook,
            ATTR_MISTRAL_HOOK_IDS: event.hook_ids,
            ATTR_MISTRAL_HOOK_OUTCOME: event.outcome,
        }
        if event.tool_call_id is not None:
            attributes[self._genai.ATTR_GEN_AI_TOOL_CALL_ID] = event.tool_call_id
        if self._include_content and event.reason:
            attributes[ATTR_MISTRAL_HOOK_REASON] = _structured_attribute(
                self._capped_object(hook_reason(event.reason), "hook_reason")
            )
        operation: Operation = self._obs.operation(
            HOOK_OPERATION_NAME,
            conversation_id=parent.conversation_id,
            trace_id=parent.trace_context.trace_id,
            parent_span_id=parent.trace_context.span_id,
            attributes=attributes,
        )
        operation.span_name = f"{HOOK_OPERATION_NAME} {event.hook}"
        _set_agent(operation, parent.agent)
        start_time_unix_nano = operation_state.started_at_unix_ms * _NANOS_PER_MILLI
        operation.start(
            set_current_context=False,
            span_id=operation_state.span_id,
            start_time_unix_nano=start_time_unix_nano,
        )
        operation.end(
            error_type=event.error.code if event.error is not None else None,
            error_message=self._error_text(
                event.error.message if event.error is not None else None
            ),
            end_time_unix_nano=start_time_unix_nano + round(event.duration_seconds * 1e9),
        )

    def _record_tool_result(
        self,
        operation: "Operation",
        result: core_protocol.ToolSuccessResult | core_protocol.ToolFailureResult,
    ) -> None:
        if not self._include_content:
            return
        value = tool_result(result)
        if isinstance(value, str):
            # A tool that returns text: a cut string reaches every policy as the uncut one does.
            operation.tool_result(self._capped_text(value, "result"))
            return
        size = _json_size(value)
        if size <= self._max_content_chars:
            operation.tool_result(value)
            return
        marker = _truncation_marker("result", size)
        if result.structured_content is None:
            # The start of the text, unescaped and under the uncut value's `content` key, so the
            # default patterns and a function that masks by key find it as in the uncut value; a
            # pattern that spans lines can miss a value cut at the cap. A structured result keeps
            # none: its keys are the tool's own.
            text = "\n".join(
                block.text
                for block in result.content
                if isinstance(block, core_protocol.TextContentBlock)
            )
            if kept := self._whole_lines(text):
                marker["content"] = [{"type": "text", "content": kept}]
        operation.tool_result(marker)

    def _whole_lines(self, text: str) -> str:
        """The whole lines of ``text`` that fit in the content cap.

        A cut inside a line could split a secret, which its redaction pattern then no longer
        matches.
        """
        if len(text) <= self._max_content_chars:
            return text
        return text[: text.rfind("\n", 0, self._max_content_chars) + 1]

    def _capped_text(self, text: str, field: str = "error_text") -> str:
        """``text``, or the whole lines of it that fit in the cap and a marker."""
        if len(text) <= self._max_content_chars:
            return text
        logger.info("span_content_truncated", field=field, characters=len(text))
        return f"{self._whole_lines(text)}[truncated, {len(text)} characters in total]"

    def _capped_object[ValueT](
        self, value: ValueT, field: str
    ) -> ValueT | dict[str, "OperationDataValue"]:
        """``value``, or a ``truncated`` marker with its size when its JSON text is over the cap."""
        size = _json_size(value)
        if size <= self._max_content_chars:
            return value
        return _truncation_marker(field, size)

    def _capped_messages(
        self, messages: "list[OtelGenAiMessage]", field: str
    ) -> "list[OtelGenAiMessage]":
        if not messages or (size := _json_size(messages)) <= self._max_content_chars:
            return messages
        logger.info("span_content_truncated", field=field, characters=size)
        last = messages[-1]
        if len(messages) > 1 and _json_size([last]) <= self._max_content_chars:
            return [last]
        role, finish_reason = last.get("role", "user"), last.get("finish_reason")
        extra: dict[str, object] = (
            {"finish_reason": finish_reason} if finish_reason is not None else {}
        )

        def build(content: str) -> "list[OtelGenAiMessage]":
            return cast(
                "list[OtelGenAiMessage]",
                [{"role": role, "parts": [{"type": "text", "content": content}], **extra}],
            )

        marker = f"[truncated, {size} characters in total]"
        empty_size = _json_size(build(marker))
        if empty_size <= self._max_content_chars:
            parts = last.get("parts")
            text = "\n".join(
                c
                for p in (parts if isinstance(parts, list) else ())
                if isinstance(p, dict)
                and p.get("type") == "text"
                and isinstance(c := p.get("content"), str)
            )
            budget = self._max_content_chars - empty_size
            kept: list[str] = []
            used = 0
            for line in text.splitlines(keepends=True):
                line_size = len(json.dumps(line, ensure_ascii=False)) - 2
                if used + line_size > budget:
                    break
                kept.append(line)
                used += line_size
            return build(f"{''.join(kept)}{marker}")
        short = build("[truncated]")
        return short if _json_size(short) <= self._max_content_chars else []


def _span_link(trace_context: TraceContext) -> "Link":
    # Imported lazily so the runtime does not require OpenTelemetry unless a host traces.
    from opentelemetry.trace import Link, SpanContext, TraceFlags, TraceState

    return Link(
        SpanContext(
            trace_id=int(trace_context.trace_id, 16),
            span_id=int(trace_context.span_id, 16),
            is_remote=True,
            trace_flags=TraceFlags(
                TraceFlags.SAMPLED if trace_context.sampled else TraceFlags.DEFAULT
            ),
            trace_state=(
                TraceState.from_header([trace_context.tracestate])
                if trace_context.tracestate is not None
                else None
            ),
        )
    )


def _json_size(value: object) -> int:
    """The length of ``value``'s compact JSON text, before the span escapes non-ASCII characters.

    About the characters redaction reads, and many small items count too.
    """
    return len(json.dumps(value, separators=(",", ":"), ensure_ascii=False))


def _truncation_marker(field: str, size: int) -> dict[str, "OperationDataValue"]:
    """What a span records instead of a value whose JSON text is over the cap.

    A marker object, not cut text: a redaction policy that masks objects whole or by key would
    record cut text as is.
    """
    logger.info("span_content_truncated", field=field, characters=size)
    return {"truncated": True, "total_characters": size}


def _model_key(action_id: str, attempt: int) -> str:
    return f"model:{action_id}:{attempt}"


def _structured_attribute(value: object) -> "AttributeValue":
    """Hand the SDK a JSON-like value: it redacts each string in it, then serializes it.

    Redacting JSON text instead misses a token after an escaped line break: `\\nghp_...` has
    no word boundary before `ghp_`. The cast is there because the SDK types attributes as
    OTel values.
    """
    return cast("AttributeValue", value)


def _set_agent(operation: "Operation", agent: GenAIAgentIdentity | None) -> None:
    """Name the Turn's agent on a chat or tool span; the description stays on its agent span."""
    if agent is None:
        return
    operation.agent_id = agent.id
    operation.agent_name = agent.name


def _span_attributes(
    *,
    turn_id: str | None,
    parent: GenAISpanParent | None = None,
    connector_id: str | None = None,
) -> dict[str, str]:
    """Name the span's Turn, a subagent's parent conversation, and a connector tool's connector."""
    attributes: dict[str, str] = {}
    if turn_id is not None:
        attributes[ATTR_MISTRAL_TURN_ID] = turn_id
    if parent is not None and parent.parent_conversation_id is not None:
        attributes[ATTR_MISTRAL_CONVERSATION_PARENT_ID] = parent.parent_conversation_id
    if connector_id is not None:
        attributes[ATTR_MISTRAL_CONNECTOR_ID] = connector_id
    return attributes
