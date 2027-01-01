"""Make the LLM calls of one turn and hold their ``chat`` spans open.

The orchestrator builds the request, calls the provider through this class,
and applies the response. Each orchestrator is created per turn, so the
rephrase client and held spans here do not outlive the turn.
"""

from __future__ import annotations

from collections.abc import Sequence
from contextlib import contextmanager
from typing import (
    Any,
    Callable,
    Dict,
    Iterator,
    List,
    Mapping,
    NamedTuple,
    Optional,
)

import structlog

from rasa.agents.core.cancellation import OperationCancelled
from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.core.channels.channel import caller_requested_streaming
from rasa.mantle.agent_archive.bootstrap import AgentBootstrap
from rasa.mantle.config.builtin_tool_constraints import (
    builtin_tool_enabled,
    knowledge_base_configured,
    knowledge_search_offered,
)
from rasa.mantle.hooks.constants import POINT_MODEL_RESPONSE, POINT_TOOL_CALL
from rasa.mantle.llm.client import (
    LLMClient,
    resolve_llm_model_name,
)
from rasa.mantle.llm.custom_tool_schemas import inactive_gated_tool_names
from rasa.mantle.llm.tool_emit import emit_litellm_tools
from rasa.mantle.llm.tool_names import TOOL_ACTIVATE, TOOL_ENTER, TOOL_LISTEN
from rasa.mantle.memory.field import MemoryField
from rasa.mantle.orchestration.contracts import PromptConstructorProtocol
from rasa.mantle.orchestration.hooks import (
    apply_model_request_hooks,
    apply_model_response_hooks,
)
from rasa.mantle.orchestration.lifecycle.paused_tasks import with_paused_task_offer
from rasa.mantle.orchestration.skill_executor import SkillExecutor
from rasa.mantle.orchestration.tool_calls.builtin.listen import listen_offered
from rasa.mantle.orchestration.tool_calls.offer_context import ToolOfferContext
from rasa.mantle.orchestration.tool_calls.offered import (
    build_llm_tools_from_offer_context,
)
from rasa.mantle.prompts.constructor import PromptContext
from rasa.mantle.prompts.messages import (
    LlmMessage,
)
from rasa.mantle.prompts.state import paused_ordered_block_target_ids
from rasa.mantle.skills import skill_retrieval
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.state.turn import IncomingTurn, IncomingTurnTrigger
from rasa.mantle.tracing import (
    LLMResponseSpan,
    start_llm_response_span,
)
from rasa.mantle.turn_context import (
    current_turn_context,
    skipped_collects_for_current_turn,
)
from rasa.shared.exceptions import InvalidConfigException
from rasa.shared.providers.llm.llm_response import LLMResponse, LLMToolCall
from rasa.tracing.engine_token_usage import (
    CALL_TYPE_MAIN_ORCHESTRATOR,
    bind_engine_call_type,
)
from rasa.tracing.genai.spans import llm_call_purpose

structlogger = structlog.get_logger()


_MAX_EMPTY_LLM_ATTEMPTS = 3
"""Max main-LLM attempts when a completion is empty (no text, no tools)."""


class HookedLlmCompletion(NamedTuple):
    """One completion after model request and response hooks.

    ``request_messages`` is the prompt the provider received, after request
    hooks. ``response`` is the raw provider response, before response hooks.
    """

    response: LLMResponse
    text: Optional[str]
    tool_calls: List[LLMToolCall]
    discarded: bool
    streamed: bool
    request_messages: List[LlmMessage]


class LLMCallInputs(NamedTuple):
    """Request inputs of one main-loop LLM call."""

    messages: List[LlmMessage]
    """Prompt messages for the call, passed on as built."""
    tools: List[AgentToolSchema]
    """Tool schemas offered to the call."""
    gated_tool_names: List[str]
    """Declared tools withheld because their gate is inactive (span only)."""


class MainLlmCallFailed(Exception):
    """Provider failure from an LLM completion.

    Lets callers map only provider failures onto a fallback while other
    exceptions propagate unchanged. Quiet calls (rephrase, confirm-rephrase)
    use the same wrapper as the main loop.
    """

    def __init__(self, cause: Exception) -> None:
        super().__init__(str(cause))
        self.cause = cause


def _is_empty_llm_response(response: LLMResponse) -> bool:
    """Return True when the completion has neither text nor tool calls."""
    return not response.response_text() and not (response.tool_calls or [])


def _agent_spoke_this_turn() -> bool:
    """Whether the agent sent a non-filler message this turn.

    False outside a turn context (for example when a call is built directly).
    """
    try:
        return bool(current_turn_context().agent_messages)
    except LookupError:
        return False


class ModelCall:
    """Build the request for, and run, the LLM calls of one turn."""

    def __init__(
        self,
        skill_executor: SkillExecutor,
        prompt_constructor: PromptConstructorProtocol,
        static_data: AgentBootstrap,
        listen_requires_reply: Callable[..., bool],
    ) -> None:
        self._skill_executor = skill_executor
        self._prompt_constructor = prompt_constructor
        self._static_data = static_data
        self._listen_requires_reply = listen_requires_reply
        # One slot per open ``llm_response_scope``: the ``chat`` span of the
        # call made in that scope, kept open until the scope has applied the
        # response.
        self._held_llm_spans: List[Optional[LLMResponseSpan]] = []
        self._rephrase_llm_client: Optional[LLMClient] = None

    def turn_client(self) -> LLMClient:
        """Return the provider client for the main loop of a turn."""
        return LLMClient.from_bootstrap(self._static_data)

    def build_llm_call(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        knowledge_searched: bool = False,
        is_first_llm_iteration: bool = True,
        retrieved_skill_ids: Optional[tuple[str, ...]] = None,
        knowledge_answered: bool = False,
    ) -> LLMCallInputs:
        """Build the prompt messages, tool schemas and gated-off tool names.

        A fresh ``PromptContext`` is constructed from the live tracker so the
        system prompt always reflects the current stack and memory state.  Tool
        schemas are derived from the active target and any builder-defined tools.

        Rephrase calls are handled separately through ``call_with_model_hooks``
        and ``rephrase_client`` and do not go through this method.
        """
        active_target_id = tracker_handle.active_target_id
        # Build prompt and gating/routing inputs from one schema-scoped view
        # (public/private/project) so the skill state shown in
        # the prompt, the routing catalogue, and the offered tools all match
        # what the SkillExecutor will actually permit at dispatch time. Using
        # raw tracker slots here would let those paths disagree on the same
        # ``session.*`` expression, surfacing state/tools/targets that then
        # block or fail.
        # Entries (field + value) feed the ``### Memory:`` listing; values are
        # derived from the same call so gating and the listing cannot drift.
        memory_entries = self._skill_executor.current_memory_entries(tracker_handle)
        memory_values = {name: entry.value for name, entry in memory_entries.items()}
        memory_values.update(tracker_handle.memory.agent_setting_values)
        # Earlier values ``set_memory`` can change. The memory notice lists them
        # by argument name.
        correctable_memory_items = self._skill_executor.find_correctable_fields(
            tracker_handle
        )

        settable_fields, settable_descriptions = (
            self._skill_executor.settable_fields_for_turn(tracker_handle)
        )
        settable_fields, settable_descriptions, extra_memory_fields = (
            self._with_paused_task_items(
                tracker_handle, settable_fields, settable_descriptions
            )
        )
        pending_tool_confirmation = (
            tracker_handle.pending_tool_confirmation_for_active_frame()
        )
        listen_requires_reply = self._listen_requires_reply(
            tracker_handle, knowledge_searched, is_voice=turn.is_voice
        )
        allowed_target_ids = skill_retrieval.startable_targets_for_retrieved_skills(
            self._static_data.skill_catalog,
            memory_values,
            active_target_id=tracker_handle.active_target_id,
            retrieved_skill_ids=retrieved_skill_ids,
            num_skills=self._static_data.agent.skill_retrieval.num_skills,
            tracker=tracker_handle.tracker,
        )
        offer_context = ToolOfferContext(
            bootstrap=self._static_data,
            memory_values=memory_values,
            mcp_runtime=self._skill_executor.mcp_runtime,
            active_target_id=tracker_handle.active_target_id,
            settable_fields=settable_fields or None,
            settable_descriptions=settable_descriptions or None,
            correctable_memory_items=correctable_memory_items,
            knowledge_available=knowledge_search_offered(
                self._static_data.agent.orchestrator.tool_constraints,
                knowledge_base_configured(self._static_data),
            ),
            knowledge_searched=knowledge_searched,
            pending_tool_confirmation=pending_tool_confirmation,
            listen_requires_reply=listen_requires_reply,
            is_voice=turn.is_voice,
            allowed_target_ids=allowed_target_ids,
            paused_block_ids=paused_ordered_block_target_ids(
                tracker_handle.tracker, self._static_data.skill_catalog
            ),
            extra_memory_fields=extra_memory_fields or None,
            has_active_collect_step=(
                self._skill_executor.active_collect_step(tracker_handle) is not None
            ),
            collect_question_already_asked=(
                self._skill_executor.lifecycle.collect_question_already_asked(
                    tracker_handle
                )
            ),
            engine_repeats_active_collect=(
                self._skill_executor.lifecycle.engine_repeats_active_collect(
                    tracker_handle
                )
            ),
            agent_spoke_this_turn=_agent_spoke_this_turn(),
            listen_enabled=builtin_tool_enabled(
                self._static_data.agent.orchestrator.tool_constraints,
                TOOL_LISTEN,
            ),
        )
        listen_available = listen_offered(offer_context)
        tools = build_llm_tools_from_offer_context(offer_context)
        # Reached only by a session-start override that is still active (the
        # bundled skill ends the turn before any model call). The opener is
        # omitted on this turn, so activate would route against a system-only
        # prompt. The following user-message turn offers it.
        if (
            turn.trigger is IncomingTurnTrigger.SESSION_START
            and turn.suppress_llm_user_message
        ):
            tools = [
                tool for tool in tools if tool.name not in (TOOL_ACTIVATE, TOOL_ENTER)
            ]

        context = PromptContext(
            tracker=tracker_handle.tracker,
            bootstrap=self._static_data,
            turn=turn,
            active_target=(
                self._static_data.skill_catalog.resolve_activation_target(
                    active_target_id
                )
                if active_target_id
                else None
            ),
            active_skill_id=tracker_handle.active_skill_id,
            memory_values=memory_values,
            memory_entries=memory_entries,
            memory_cleared_by_correction=tracker_handle.correction_in_progress,
            pending_tool_confirmation=pending_tool_confirmation,
            knowledge_searched=knowledge_searched,
            is_first_llm_iteration=is_first_llm_iteration,
            listen_available=listen_available,
            # Unset memory items only. ``set_memory`` is also offered when the only
            # arguments are earlier values, but the fill, decline, and resume
            # lines stay hidden then: they name entries that are not arguments.
            # The memory notice lists earlier values regardless of this flag.
            set_memory_available=bool(settable_fields),
            correctable_memory_items=correctable_memory_items,
            settable_field_names=tuple(settable_fields or ()),
            skipped_collects=skipped_collects_for_current_turn(),
            engine_repeats_question=self._skill_executor.lifecycle.engine_repeats_active_collect(
                tracker_handle
            ),
            allowed_target_ids=allowed_target_ids,
            activate_tool_available=any(tool.name == TOOL_ACTIVATE for tool in tools),
            enter_tool_available=any(tool.name == TOOL_ENTER for tool in tools),
            knowledge_answered=knowledge_answered,
        )
        messages = self._prompt_constructor.build_messages(context)
        # Observability metadata only: which declared tools were withheld by an
        # inactive gate for this exact call. Resolve the owning skill the same
        # way the schemas and the Inspector's tools panel do (memory_scope
        # falls back to the active target's skill when the frame carries no
        # skill_id), so the two views cannot disagree.
        scope_skill_id, _ = tracker_handle.memory_scope()
        gated_tool_names = (
            inactive_gated_tool_names(
                self._static_data.skill_catalog,
                scope_skill_id,
                active_target_id,
                memory_values,
            )
            if scope_skill_id
            else []
        )
        return LLMCallInputs(
            messages=messages, tools=tools, gated_tool_names=gated_tool_names
        )

    async def call_main_with_empty_retry(
        self,
        llm_client: LLMClient,
        messages: List[LlmMessage],
        tools: Optional[List[AgentToolSchema]],
        gated_tool_names: Optional[List[str]],
        *,
        model_settings: Optional[Dict[str, Any]] = None,
        iteration: int,
        allow_streaming: bool = True,
    ) -> LLMResponse:
        """Call the main LLM, retrying immediately on empty completions.

        Empty means neither text nor tool calls. Retries use the same messages,
        tools, and model settings and do not consume an extra turn-loop
        iteration.

        Raises:
            OperationCancelled: When cancel wins before a retry attempt.
            MainLlmCallFailed: When the provider call fails.
        """
        attempt = 0
        response = await self._call_main_llm_once(
            llm_client,
            messages,
            tools,
            gated_tool_names,
            model_settings=model_settings,
            iteration=iteration,
            allow_streaming=allow_streaming,
        )
        while _is_empty_llm_response(response):
            # Include cancel and a barge-in in ``will_retry`` so telemetry matches
            # control flow: once the user has the floor, their input comes next
            # and another attempt would only be withheld.
            will_retry = (
                attempt + 1 < _MAX_EMPTY_LLM_ATTEMPTS
                and not current_turn_context().is_cancelled
                and not current_turn_context().is_interrupted
            )
            structlogger.warning(
                "mantle.orchestrator.empty_llm_response",
                iteration=iteration,
                attempt=attempt,
                max_attempts=_MAX_EMPTY_LLM_ATTEMPTS,
                will_retry=will_retry,
            )
            if not will_retry:
                if current_turn_context().is_cancelled:
                    raise OperationCancelled()
                break
            # The empty attempt applied nothing: end its span before the
            # retry so it does not run on for the whole next call.
            self._release_held_llm_span()
            attempt += 1
            response = await self._call_main_llm_once(
                llm_client,
                messages,
                tools,
                gated_tool_names,
                model_settings=model_settings,
                iteration=iteration,
                allow_streaming=allow_streaming,
            )
        return response

    def rephrase_client(self, turn_client: LLMClient) -> LLMClient:
        """Return the rephrase client, or the turn client when no override is set.

        The default path returns ``turn_client`` so a patched
        ``LLMClient.from_bootstrap`` still serves rephrase. The override client
        is built once per turn, on the first rephrase.

        Raises:
            MainLlmCallFailed: When the override client cannot be built, so the
                rephrase and confirm-rephrase callers fall back to canned text.
        """
        config = self._static_data.rephrase_llm
        if config is None:
            return turn_client
        if self._rephrase_llm_client is None:
            try:
                self._rephrase_llm_client = LLMClient.from_llm_config(
                    config, agent_id=self._static_data.agent.id
                )
            except InvalidConfigException as exc:
                raise MainLlmCallFailed(exc) from exc
        return self._rephrase_llm_client

    async def call_with_model_hooks(
        self,
        llm_client: LLMClient,
        messages: List[LlmMessage],
        *,
        tools: Optional[List[AgentToolSchema]],
        iteration: int,
        purpose: str,
        call_type: str,
        allow_streaming: bool,
    ) -> HookedLlmCompletion:
        """Run request hooks, one completion, then response hooks.

        Quiet calls (rephrase, confirm-rephrase) share this path so a
        ``modify_model_request`` redaction runs before the provider sees the
        prompt. A request-hook crash raises ``HookExecutionError`` and does not
        call the provider.

        ``RetryModel`` from ``modify_model_response`` sets ``discarded`` and
        clears text and tool calls. It does not start another iteration.
        Response-hook crashes stay fail-open inside
        ``apply_model_response_hooks``.

        A registered response modifier, or a tool-call modifier when tools are
        offered, forces a buffered completion so rewritten text is not already
        spoken.

        Args:
            llm_client: Provider client for this turn.
            messages: Prompt built for this quiet call, before request hooks.
            tools: Tool schemas offered on this call. ``None`` for rephrase.
            iteration: Turn-loop iteration, forwarded to request hooks and
                recorded on the call's ``chat`` span.
            purpose: ``rasa.llm.purpose`` of the call's ``chat`` span, one of
                the ``LLM_PURPOSE_*`` values (``rephrase`` or
                ``confirm_rephrase``).
            call_type: Engine token-usage call type bound while the call
                runs, such as ``CALL_TYPE_REPHRASE``.
            allow_streaming: Whether this call may stream when no modifier
                forces buffering. The fill call passes ``False``.

        Returns:
            The provider response plus the post-response-hook text and tool
            calls. ``discarded`` is set when the response hook asked for a
            retry. ``streamed`` is set when tokens may already have reached
            the user.

        Raises:
            HookExecutionError: The request hook failed closed before the
                provider call.
            OperationCancelled: The turn was cancelled during the completion.
            MainLlmCallFailed: The provider call failed.
        """
        messages, model_settings = await apply_model_request_hooks(
            self._static_data.hooks,
            messages,
            tools,
            iteration=iteration,
        )
        hooks = self._static_data.hooks
        if hooks.modifier(POINT_MODEL_RESPONSE) is not None or (
            tools and hooks.modifier(POINT_TOOL_CALL) is not None
        ):
            allow_streaming = False

        # The chat span records the post-request-hook prompt, so a redaction
        # is what the trace stores.
        try:
            with bind_engine_call_type(call_type), llm_call_purpose(purpose):
                response = await self._call_llm(
                    llm_client,
                    messages,
                    tools=tools,
                    model_settings=model_settings or None,
                    allow_streaming=allow_streaming,
                    iteration=iteration,
                )
        except OperationCancelled:
            raise
        except Exception as exc:
            raise MainLlmCallFailed(exc) from exc

        hooked = await apply_model_response_hooks(
            self._static_data.hooks,
            text=response.response_text(),
            tool_calls=list(response.tool_calls or []),
            latency_ms=response.latency_ms,
        )
        if hooked.retry is not None:
            return HookedLlmCompletion(
                response=response,
                text=None,
                tool_calls=[],
                discarded=True,
                streamed=allow_streaming,
                request_messages=messages,
            )
        return HookedLlmCompletion(
            response=response,
            text=hooked.text,
            tool_calls=list(hooked.tool_calls),
            discarded=False,
            streamed=allow_streaming,
            request_messages=messages,
        )

    @contextmanager
    def llm_response_scope(self) -> Iterator[None]:
        """Keep the ``chat`` span of the call made in the block open until it exits.

        Wrap an LLM call together with the code that applies its response
        (emitting the agent message, dispatching its tool calls), so the span's
        ``rasa.event.ids`` lists the events the response produced. Events listed
        by ``execute_tool`` spans or by the ``chat`` span of a nested scope (e.g.
        a confirmation rephrase) are left out.
        """
        self._held_llm_spans.append(None)
        try:
            yield
        finally:
            held_llm_span = self._held_llm_spans.pop()
            if held_llm_span is not None:
                # A cancellation while the response was applied (tool dispatch,
                # empty-response retry) is reported as a cancelled result, not
                # raised, so the token decides how the span ends.
                held_llm_span.finish(cancelled=self._turn_is_cancelled())

    def mark_held_llm_response_dropped(self) -> None:
        """Flag the innermost held ``chat`` span as a response the user spoke over."""
        if self._held_llm_spans and self._held_llm_spans[-1] is not None:
            self._held_llm_spans[-1].mark_response_dropped()

    def _with_paused_task_items(
        self,
        tracker_handle: TrackerHandle,
        settable_fields: Optional[Sequence[str]],
        settable_descriptions: Optional[Mapping[str, Optional[str]]],
    ) -> tuple[list[str], dict[str, Optional[str]], Dict[str, MemoryField]]:
        """Add paused tasks' items to the ``set_memory`` offer.

        See
        :func:`~rasa.mantle.orchestration.lifecycle.paused_tasks.with_paused_task_offer`.
        """
        return with_paused_task_offer(
            self._static_data.skill_catalog,
            self._skill_executor.paused_task_settable_items(tracker_handle),
            settable_fields,
            settable_descriptions,
        )

    async def _call_main_llm_once(
        self,
        llm_client: LLMClient,
        messages: List[LlmMessage],
        tools: Optional[List[AgentToolSchema]],
        gated_tool_names: Optional[List[str]],
        *,
        model_settings: Optional[Dict[str, Any]] = None,
        iteration: int,
        allow_streaming: bool = True,
    ) -> LLMResponse:
        """Make a single main LLM call.

        Raises:
            OperationCancelled: When cancel wins the race for the call.
            MainLlmCallFailed: When the provider call fails.
        """
        try:
            with bind_engine_call_type(CALL_TYPE_MAIN_ORCHESTRATOR):
                response = await self._call_llm(
                    llm_client,
                    messages,
                    tools=tools,
                    gated_tool_names=gated_tool_names,
                    allow_streaming=allow_streaming,
                    model_settings=model_settings,
                    iteration=iteration,
                )
        except OperationCancelled:
            raise
        except Exception as exc:
            raise MainLlmCallFailed(exc) from exc
        return response

    async def _call_llm(
        self,
        llm_client: LLMClient,
        messages: List[LlmMessage],
        tools: Optional[List[AgentToolSchema]] = None,
        gated_tool_names: Optional[List[str]] = None,
        model_settings: Optional[Dict[str, Any]] = None,
        *,
        allow_streaming: bool = True,
        iteration: Optional[int] = None,
    ) -> LLMResponse:
        """Invoke the LLM, buffering when response or tool-call modifiers require it.

        A registered ``modify_model_response`` or ``modify_tool_call`` hook
        forces a buffered completion so hooks can rewrite or discard before
        any tokens reach the user. Callers pass ``allow_streaming=False`` in
        that case. Otherwise this streams token chunks when the channel
        supports it.

        Both paths go through ``LLMClient`` so ``mantle.llm.request`` (with
        the formatted prompt) is logged whether or not the channel streams.

        The await is raced against the turn cancellation token so call teardown
        aborts an in-flight completion instead of waiting for it to finish.
        Raises :exc:`~rasa.agents.core.cancellation.OperationCancelled` when
        cancel wins.

        ``gated_tool_names`` is not sent to the provider; it is recorded on
        the ``chat`` span (``rasa.llm.gated_tool_names``).

        Canonical ``AgentToolSchema`` tools are converted to LiteLLM/OpenAI
        JSON immediately before the provider call.

        Each call opens a ``chat`` span (*iteration* is the turn-loop index it
        records). A successful call's span stays open until the enclosing
        :meth:`llm_response_scope` has applied the response.
        """
        litellm_tools = emit_litellm_tools(tools) if tools else None
        ctx = current_turn_context()
        llm_span = start_llm_response_span(
            ctx.tracker_handle.tracker,
            request_model=resolve_llm_model_name(self._static_data.llm),
            messages=messages,
            tools=litellm_tools,
            gated_tool_names=gated_tool_names,
            iteration=iteration,
            skill_id=ctx.tracker_handle.active_skill_id,
        )
        with llm_span.activate():
            if allow_streaming and caller_requested_streaming(ctx.output_channel):
                response = await ctx.run_cancellable(
                    llm_client.acompletion_streaming(
                        messages,
                        ctx.llm_streaming_output_channel,
                        ctx.sender_id,
                        tools=litellm_tools,
                        model_settings=model_settings,
                        response_event_id=ctx.begin_streamed_response(),
                    )
                )
            else:
                response = await ctx.run_cancellable(
                    llm_client.acompletion(
                        messages, tools=litellm_tools, model_settings=model_settings
                    )
                )
        llm_span.record_response(response)
        ctx.record_llm_call_latency(response.latency_ms)
        self._hold_llm_span(llm_span)
        return response

    def _hold_llm_span(self, llm_span: LLMResponseSpan) -> None:
        """Keep *llm_span* open until the innermost response scope exits."""
        if not self._held_llm_spans:
            llm_span.finish()
            return
        self._release_held_llm_span()
        self._held_llm_spans[-1] = llm_span

    @staticmethod
    def _turn_is_cancelled() -> bool:
        """Return whether the ambient turn's cancellation token is set."""
        try:
            return current_turn_context().is_cancelled
        except LookupError:
            return False

    def _release_held_llm_span(self) -> None:
        """End the span held by the innermost response scope, if any.

        Used before an empty completion is retried in the same scope: the
        empty attempt applied nothing, so its span must not stay open.
        """
        if not self._held_llm_spans or self._held_llm_spans[-1] is None:
            return
        self._held_llm_spans[-1].finish()
        self._held_llm_spans[-1] = None
