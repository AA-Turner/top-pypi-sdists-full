"""Build one AO trace per agent turn, following the Agent Trace Output Rules."""

from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Sequence, Union

from pycarlo.features.agent_adaptor import constants as c
from pycarlo.features.agent_adaptor import rules
from pycarlo.features.agent_adaptor._span import (
    CostInputs,
    SpanError,
    Trace,
    common_attributes,
    optional_count,
    optional_text,
    span_dict,
    text,
    timestamp,
)
from pycarlo.features.agent_adaptor.encoding import (
    Timestamp,
    canonical_json,
    check_utf8,
    format_timestamp,
)
from pycarlo.features.agent_adaptor.errors import TraceOutputError
from pycarlo.features.agent_adaptor.ids import validate_span_id, validate_trace_id

Message = Mapping[str, Any]
Messages = Sequence[Message]
SystemInstructions = Union[str, Sequence[Mapping[str, Any]]]


def text_message(role: str, content: str) -> Dict[str, Any]:
    """A gen_ai message with one text part: ``{"role": ..., "parts": [{"type": "text", ...}]}``."""
    if not isinstance(role, str) or not role:
        raise TraceOutputError("Message role must be a non-empty string")
    if not isinstance(content, str):
        raise TraceOutputError("Message content must be a string")
    return {"role": role, "parts": [{"type": "text", "content": content}]}


def _messages(value: Optional[Messages], name: str) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise TraceOutputError(f"{name} must be a list of messages")
    result = []
    for message in value:
        if not isinstance(message, Mapping):
            raise TraceOutputError(f"{name} must contain message objects")
        if not isinstance(message.get("role"), str) or not message["role"]:
            raise TraceOutputError(f"Every message in {name} needs a role")
        parts = message.get("parts")
        if not isinstance(parts, (list, tuple)) or any(
            not isinstance(part, Mapping) or not isinstance(part.get("type"), str) for part in parts
        ):
            raise TraceOutputError(f"Every message in {name} needs a list of typed parts")
        result.append(message)
    return _json(result, name) if result else None


def _system_instructions(value: Optional[SystemInstructions]) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        return _json([{"type": "text", "content": value}], c.SYSTEM_INSTRUCTIONS)
    if not isinstance(value, Sequence) or any(
        not isinstance(part, Mapping) or not isinstance(part.get("type"), str) for part in value
    ):
        raise TraceOutputError("system_instructions must be a string or a list of typed parts")
    return _json(list(value), c.SYSTEM_INSTRUCTIONS) if value else None


def _json(value: Any, name: str) -> str:
    try:
        result = canonical_json(value)
    except (TypeError, ValueError, RecursionError):
        # Don't chain: the original exception text can contain source content.
        raise TraceOutputError(f"{name} must be JSON-serializable") from None
    # Fail on the call that added the content, not at build().
    return check_utf8(result, name)


def _turn_text(value: Optional[str], name: str) -> Optional[str]:
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise TraceOutputError(f"{name} must be a string")
    return check_utf8(value, name)


def _payload(value: Any, name: str) -> str:
    """A tool payload as text: strings as given, anything else as canonical JSON."""
    if isinstance(value, str):
        return check_utf8(value, name)
    return _json(value, name)


@dataclass
class _Span:
    span_id: str
    parent_span_id: Optional[str]
    name: str
    start: int
    end: int
    attributes: Dict[str, Any]
    error: Optional[SpanError]


class TraceBuilder:
    """Builds one trace for one agent turn.

    Call ``root()`` first, then add child spans with ``llm_call()``, ``tool_call()``,
    ``retrieval()`` and ``step()``, then call ``build()``. Each span method returns the
    span id, to pass as ``parent`` of a nested span. ``parent`` defaults to the root.

    The builder enforces the output rules: one root and no orphans, ``end >= start``,
    root ERROR when any step errored, ``exception`` events, no model or ``gen_ai.usage.*``
    token attributes off LLM spans, no pass-through attributes in namespaces AO's readers
    interpret (see ``rules``; the helpers write the few such keys AO needs), and
    every span carries ``montecarlo.source_agent_id`` and ``montecarlo.collected_ts``, plus
    ``gen_ai.conversation.id``, ``user.id``, ``montecarlo.agent_version``,
    ``montecarlo.agent_version_alias``, ``montecarlo.user_role`` and ``montecarlo.workflow``
    when given.

    Every span method also takes ``request_type``, written as ``llm.request.type`` (the source's
    own name for the kind of span), and ``cost``, a ``CostInputs`` written as
    ``montecarlo.cost.*`` on any span kind. Both are left out when ``None``.

    ``montecarlo.collected_ts`` is the max of every ``progress_ts`` given to the builder or
    to any span, stamped on every span. It must be at or after every span's start.

    Timestamps are UTC nanoseconds (``int``) or timezone-aware datetimes. The builder reads
    no clock and draws no random numbers, so the same calls give byte-identical output.

    Every method checks its arguments and raises ``TraceOutputError`` on the call that broke
    a rule. ``build()`` raises for the rules that need the whole trace. Error messages never
    include source content. Build each turn inside its own ``try``/``except
    TraceOutputError``, so one bad record does not fail the batch. On failure, emit a
    root-only trace that marks the turn as failed (``root()`` with ``error=SpanError(...)``),
    as the Agentforce converter does.
    """

    def __init__(
        self,
        trace_id: str,
        *,
        conversation_id: Optional[str],
        source_agent_id: str,
        user_id: Optional[str] = None,
        agent_version: Optional[str] = None,
        agent_version_alias: Optional[str] = None,
        user_role: Optional[str] = None,
        workflow: Optional[str] = None,
        progress_ts: Optional[Timestamp] = None,
    ):
        """``conversation_id`` is the source's own conversation id, stable and unique within its
        agent. Pass ``None`` for a turn the source keeps outside any conversation, never a
        placeholder: AO lists that trace but builds no conversation turn from it.
        """
        self._trace_id = validate_trace_id(trace_id)
        self._common: Dict[str, Any] = common_attributes(
            conversation_id=conversation_id,
            source_agent_id=source_agent_id,
            user_id=user_id,
            agent_version=agent_version,
            agent_version_alias=agent_version_alias,
            user_role=user_role,
            workflow=workflow,
        )
        self._progress: List[int] = []
        self._add_progress(progress_ts)
        self._root_id: Optional[str] = None
        self._spans: Dict[str, _Span] = {}

    @property
    def trace_id(self) -> str:
        return self._trace_id

    def root(
        self,
        span_id: str,
        *,
        start: Timestamp,
        end: Timestamp,
        name: str = c.OPERATION_INVOKE_AGENT,
        input_messages: Optional[Messages] = None,
        output_messages: Optional[Messages] = None,
        error: Optional[SpanError] = None,
        attributes: Optional[Mapping[str, Any]] = None,
        progress_ts: Optional[Timestamp] = None,
        duration_basis: Optional[str] = None,
        request_type: Optional[str] = None,
        cost: Optional[CostInputs] = None,
        user_input: Optional[str] = None,
        reply: Optional[str] = None,
    ) -> str:
        """The turn's ``invoke_agent`` span. It never carries a model attribute.

        When the turn has no LLM span, pass the user message as ``input_messages`` and the
        agent response as ``output_messages``; AO reads the turn from the root. When LLM spans
        carry the prompts and completions, leave them off the root to avoid storing the
        content twice (they are still accepted, and AO prefers the LLM spans).
        AO takes the last ``user`` message with text as the turn's input and the last
        ``assistant`` message with text as its output; other roles and part types may be
        included. A side with no such message is accepted and reads as empty in AO, and a
        turn with no text at all is skipped when AO builds conversations (it is never filled
        in later).
        ``user_input`` and ``reply`` are the turn's text as the source recorded it, written as
        ``montecarlo.turn.user_input`` and ``montecarlo.turn.reply``. AO's turn rollup takes the
        turn's text from them ahead of the LLM spans. Pass them when the last LLM step's prompt
        or completion is not the turn's text, for example when a final step renders the answer.
        An empty string means "not recorded".
        ``error`` marks the turn itself as failed in the source.
        """
        if self._root_id is not None:
            raise TraceOutputError("A trace has exactly one root span")
        attrs = rules.extra_attributes(attributes)
        attrs[c.OPERATION_NAME] = c.OPERATION_INVOKE_AGENT
        attrs[c.INPUT_MESSAGES] = _messages(input_messages, "input_messages")
        attrs[c.OUTPUT_MESSAGES] = _messages(output_messages, "output_messages")
        attrs[c.TURN_USER_INPUT] = _turn_text(user_input, "user_input")
        attrs[c.TURN_REPLY] = _turn_text(reply, "reply")
        span_id = self._add(
            span_id,
            None,
            name,
            start,
            end,
            attrs,
            error,
            progress_ts,
            duration_basis,
            request_type,
            cost,
        )
        self._root_id = span_id
        return span_id

    def llm_call(
        self,
        span_id: str,
        *,
        start: Timestamp,
        end: Timestamp,
        model: str,
        operation: str = "chat",
        name: Optional[str] = None,
        input_messages: Optional[Messages] = None,
        output_messages: Optional[Messages] = None,
        system_instructions: Optional[SystemInstructions] = None,
        input_tokens: Optional[int] = None,
        output_tokens: Optional[int] = None,
        cache_read_input_tokens: Optional[int] = None,
        cache_creation_input_tokens: Optional[int] = None,
        parent: Optional[str] = None,
        error: Optional[SpanError] = None,
        attributes: Optional[Mapping[str, Any]] = None,
        progress_ts: Optional[Timestamp] = None,
        duration_basis: Optional[str] = None,
        request_type: Optional[str] = None,
        cost: Optional[CostInputs] = None,
    ) -> str:
        """A real model call. Only use it when the source shows one.

        Token counts are left out when ``None``. Pass ``None``, never 0, when the source
        has no count. ``input_tokens`` includes cached tokens; the cache counts say how many
        of them were read from or written to the provider's prompt cache.

        A platform whose source reports input without cache reads passes that count as is,
        so its AO token counts don't change when it moves onto an adaptor. It must then pass
        ``cost=CostInputs(new_input_tokens=...)`` as well: AO can't tell the two meanings
        apart, and cost reads would otherwise subtract the cache reads a second time. Cortex
        does this.
        """
        if operation not in c.LLM_OPERATIONS:
            raise TraceOutputError(f"operation must be one of {', '.join(c.LLM_OPERATIONS)}")
        model = text(model, "model")
        attrs = rules.extra_attributes(attributes, is_llm=True)
        attrs.update(
            {
                c.OPERATION_NAME: operation,
                c.REQUEST_MODEL: model,
                c.INPUT_MESSAGES: _messages(input_messages, "input_messages"),
                c.OUTPUT_MESSAGES: _messages(output_messages, "output_messages"),
                c.SYSTEM_INSTRUCTIONS: _system_instructions(system_instructions),
                c.INPUT_TOKENS: optional_count(input_tokens, "input_tokens"),
                c.OUTPUT_TOKENS: optional_count(output_tokens, "output_tokens"),
                c.CACHE_READ_INPUT_TOKENS: optional_count(
                    cache_read_input_tokens, "cache_read_input_tokens"
                ),
                c.CACHE_CREATION_INPUT_TOKENS: optional_count(
                    cache_creation_input_tokens, "cache_creation_input_tokens"
                ),
            }
        )
        return self._add(
            span_id,
            self._parent(parent),
            name or f"{operation} {model}",
            start,
            end,
            attrs,
            error,
            progress_ts,
            duration_basis,
            request_type,
            cost,
        )

    def tool_call(
        self,
        span_id: str,
        *,
        tool_name: str,
        start: Timestamp,
        end: Timestamp,
        arguments: Any = None,
        result: Any = None,
        call_id: Optional[str] = None,
        tool_type: Optional[str] = None,
        name: Optional[str] = None,
        parent: Optional[str] = None,
        error: Optional[SpanError] = None,
        attributes: Optional[Mapping[str, Any]] = None,
        progress_ts: Optional[Timestamp] = None,
        duration_basis: Optional[str] = None,
        request_type: Optional[str] = None,
        cost: Optional[CostInputs] = None,
    ) -> str:
        """An ``execute_tool`` span.

        ``arguments`` is written as ``gen_ai.tool.call.arguments`` and ``result`` as
        ``gen_ai.tool.call.result``, which AO's tool events read. Strings are written as given,
        other values as JSON. Either is left out when ``None`` (the source has no payload).
        Tool spans carry no ``gen_ai.input.messages`` or ``gen_ai.output.messages``, so span
        evals don't score a tool result as an answer.
        ``call_id`` becomes ``gen_ai.tool.call.id``. Empty ``call_id`` and ``tool_type``
        mean "not given".
        """
        attrs = rules.extra_attributes(attributes)
        attrs.update(self._tool_attributes(tool_name, arguments, result, call_id, tool_type))
        return self._add(
            span_id,
            self._parent(parent),
            name or f"{c.OPERATION_EXECUTE_TOOL} {tool_name}",
            start,
            end,
            attrs,
            error,
            progress_ts,
            duration_basis,
            request_type,
            cost,
        )

    def retrieval(
        self,
        span_id: str,
        *,
        tool_name: str,
        start: Timestamp,
        end: Timestamp,
        query: Any = None,
        documents: Any = None,
        data_source_id: Optional[str] = None,
        call_id: Optional[str] = None,
        name: Optional[str] = None,
        parent: Optional[str] = None,
        error: Optional[SpanError] = None,
        attributes: Optional[Mapping[str, Any]] = None,
        progress_ts: Optional[Timestamp] = None,
        duration_basis: Optional[str] = None,
        request_type: Optional[str] = None,
        cost: Optional[CostInputs] = None,
    ) -> str:
        """A retrieval (knowledge or search) step.

        Semconv 1.37.0 has no retrieval operation, so this is an ``execute_tool`` span with
        ``gen_ai.tool.type = datastore``: ``query`` is the tool call's arguments and
        ``documents`` its response, written as in ``tool_call()``. ``gen_ai.data_source.id``
        names the store; an empty ``data_source_id`` means "not given".
        """
        attrs = rules.extra_attributes(attributes)
        attrs.update(
            self._tool_attributes(tool_name, query, documents, call_id, c.TOOL_TYPE_DATASTORE)
        )
        attrs[c.DATA_SOURCE_ID] = optional_text(
            data_source_id, "data_source_id", empty_as_none=True
        )
        return self._add(
            span_id,
            self._parent(parent),
            name or f"{c.OPERATION_EXECUTE_TOOL} {tool_name}",
            start,
            end,
            attrs,
            error,
            progress_ts,
            duration_basis,
            request_type,
            cost,
        )

    def step(
        self,
        span_id: str,
        name: str,
        *,
        start: Timestamp,
        end: Timestamp,
        input_messages: Optional[Messages] = None,
        output_messages: Optional[Messages] = None,
        parent: Optional[str] = None,
        error: Optional[SpanError] = None,
        attributes: Optional[Mapping[str, Any]] = None,
        progress_ts: Optional[Timestamp] = None,
        duration_basis: Optional[str] = None,
        request_type: Optional[str] = None,
        cost: Optional[CostInputs] = None,
    ) -> str:
        """An orchestration step (routing, guardrail, state update): no operation, no model."""
        attrs = rules.extra_attributes(attributes)
        attrs[c.INPUT_MESSAGES] = _messages(input_messages, "input_messages")
        attrs[c.OUTPUT_MESSAGES] = _messages(output_messages, "output_messages")
        return self._add(
            span_id,
            self._parent(parent),
            name,
            start,
            end,
            attrs,
            error,
            progress_ts,
            duration_basis,
            request_type,
            cost,
        )

    def build(self) -> Trace:
        """Check the whole trace and return it. The builder is not changed."""
        if self._root_id is None:
            raise TraceOutputError("A trace needs a root span")
        if not self._progress:
            raise TraceOutputError("A trace needs a progress timestamp (progress_ts)")
        collected = max(self._progress)
        root = self._spans[self._root_id]
        children = sorted(
            (span for span in self._spans.values() if span is not root),
            key=lambda span: (span.start, span.span_id),
        )
        for span in children:
            self._check_reaches_root(span)
        for span in [root, *children]:
            if span.start > collected:
                raise TraceOutputError(
                    f"Span {span.span_id} starts after the trace's progress timestamp"
                )
        root_error = root.error or next(
            (span.error for span in children if span.error is not None), None
        )
        common = {**self._common, c.COLLECTED_TS: format_timestamp(collected)}
        spans = [self._otlp(root, common, root_error)]
        spans.extend(self._otlp(span, common, span.error) for span in children)
        return Trace(
            trace_id=self._trace_id, collected_ts=common[c.COLLECTED_TS], spans=tuple(spans)
        )

    def _tool_attributes(
        self,
        tool_name: str,
        arguments: Any,
        result: Any,
        call_id: Optional[str],
        tool_type: Optional[str],
    ) -> Dict[str, Any]:
        tool_name = text(tool_name, "tool_name")
        call_id = optional_text(call_id, "call_id", empty_as_none=True)
        attrs: Dict[str, Any] = {
            c.OPERATION_NAME: c.OPERATION_EXECUTE_TOOL,
            c.TOOL_NAME: tool_name,
            c.TOOL_TYPE: optional_text(tool_type, "tool_type", empty_as_none=True),
            c.TOOL_CALL_ID: call_id,
        }
        # No gen_ai.input/output.messages: they would make the spans view treat the tool
        # span as having a prompt and a completion, and span evals would then score the
        # tool result as an answer.
        if arguments is not None:
            attrs[c.TOOL_CALL_ARGUMENTS] = _payload(arguments, "arguments")
        if result is not None:
            attrs[c.TOOL_CALL_RESULT] = _payload(result, "result")
        return attrs

    def _parent(self, parent: Optional[str]) -> str:
        if self._root_id is None:
            raise TraceOutputError("Add the root span before its children")
        return self._root_id if parent is None else validate_span_id(parent, "parent")

    def _add_progress(self, value: Optional[Timestamp]) -> None:
        if value is not None:
            self._progress.append(timestamp(value, "progress_ts"))

    def _add(
        self,
        span_id: str,
        parent: Optional[str],
        name: str,
        start: Timestamp,
        end: Timestamp,
        attrs: Dict[str, Any],
        error: Optional[SpanError],
        progress_ts: Optional[Timestamp],
        duration_basis: Optional[str],
        request_type: Optional[str],
        cost: Optional[CostInputs],
    ) -> str:
        span_id = validate_span_id(span_id)
        if span_id in self._spans:
            raise TraceOutputError(f"Duplicate span id {span_id}")
        name = text(name, "name")
        start_ns, end_ns = timestamp(start, "start"), timestamp(end, "end")
        if end_ns < start_ns:
            raise TraceOutputError(f"Span {span_id} ends before it starts")
        if error is not None and not isinstance(error, SpanError):
            raise TraceOutputError("error must be a SpanError")
        if duration_basis is not None and duration_basis not in c.DURATION_BASES:
            raise TraceOutputError(f"duration_basis must be one of {', '.join(c.DURATION_BASES)}")
        attrs[c.DURATION_BASIS] = duration_basis
        attrs[c.REQUEST_TYPE] = optional_text(request_type, "request_type")
        if cost is not None:
            if not isinstance(cost, CostInputs):
                raise TraceOutputError("cost must be a CostInputs")
            attrs.update(cost.attributes())
        # Record progress last, so a rejected span leaves the builder unchanged.
        self._add_progress(progress_ts)
        self._spans[span_id] = _Span(span_id, parent, name, start_ns, end_ns, attrs, error)
        return span_id

    def _check_reaches_root(self, span: _Span) -> None:
        seen = {span.span_id}
        parent = span.parent_span_id
        while parent != self._root_id:
            if parent not in self._spans:
                raise TraceOutputError(f"Span {span.span_id} has a parent outside the trace")
            if parent in seen:
                raise TraceOutputError(f"Span {span.span_id} is in a parent cycle")
            seen.add(parent)
            parent = self._spans[parent].parent_span_id

    def _otlp(
        self, span: _Span, common: Dict[str, Any], error: Optional[SpanError]
    ) -> Dict[str, Any]:
        return span_dict(
            trace_id=self._trace_id,
            span_id=span.span_id,
            parent_span_id=span.parent_span_id,
            name=span.name,
            start=span.start,
            end=span.end,
            attributes={**span.attributes, **common},
            status={"code": c.STATUS_CODE_OK},
            error=error,
        )
