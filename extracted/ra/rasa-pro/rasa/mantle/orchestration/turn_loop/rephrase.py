"""Rephrase canned replies and send the text of one turn.

The orchestrator decides when a reply is due and builds one ``Rephrase`` for
the turn. This module owns deterministic reply routing, natural and confirm
rephrase, streaming and blocking emit, button-source expansion, and the
``set:`` skip notice.

``ModelCall`` owns the LLM clients, spans, and the main model call. Skipped
button content lives in ``inbound/button_skipped``; this module only speaks
it. Completed, cancelled, and error results stay on the orchestrator and are
passed in as callbacks.

Recorded rephrase prompts keep the component name ``Orchestrator`` so records
written before this module existed stay comparable. Log event names stay
``mantle.orchestrator.*`` for the same reason: existing queries keep matching.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional, Protocol

import structlog

from rasa.agents.core.cancellation import OperationCancelled
from rasa.core.channels.channel import caller_requested_streaming
from rasa.core.constants import DOMAIN_GROUND_TRUTH_METADATA_KEY
from rasa.dialogue_understanding import utils as dialogue_understanding_utils
from rasa.mantle.agent_archive.bootstrap import AgentBootstrap
from rasa.mantle.content.responses import ResponseButton, has_deliverable_body
from rasa.mantle.hooks.exceptions import HookExecutionError
from rasa.mantle.llm.client import LLMClient, format_messages_as_transcript
from rasa.mantle.orchestration.contracts import PromptConstructorProtocol
from rasa.mantle.orchestration.inbound.button_skipped import (
    answer_skipped_button_tap,
    with_button_title,
)
from rasa.mantle.orchestration.skill_executor import SkillExecutor
from rasa.mantle.orchestration.turn_loop.model_call import (
    HookedLlmCompletion,
    MainLlmCallFailed,
    ModelCall,
)
from rasa.mantle.orchestration.turn_result import (
    AgentResponse,
    ConfirmRephrase,
    NaturalRephrase,
    ResponseMode,
    TurnResult,
    rephrase_kind_label,
)
from rasa.mantle.prompts.constructor import PromptContext
from rasa.mantle.prompts.messages import LlmMessage
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.state.turn import IncomingTurn
from rasa.mantle.turn_context import current_turn_context
from rasa.mantle.turn_context.response_metadata import ResponseSource
from rasa.shared.nlu.constants import (
    CONFIRM_REPHRASE_PROMPT_NAME,
    KEY_LATENCY_MS,
    PROMPTS,
    REPHRASE_PROMPT_NAME,
)
from rasa.shared.providers.llm.llm_response import LLMResponse
from rasa.tracing.engine_token_usage import (
    CALL_TYPE_CONFIRM_REPHRASE,
    CALL_TYPE_REPHRASE,
)
from rasa.tracing.genai import semconv as genai_semconv

structlogger = structlog.get_logger()


# Tags identifying where a turn completed, recorded on the
# ``mantle.turn.completed`` log line for observability.
_SOURCE_PHASE_RESPONSE_WAIT = "phase_response_wait"
_SOURCE_REPHRASE_TEXT = "rephrase_text"
_SOURCE_CONFIRM_REPHRASE_TEXT = "confirm_rephrase_text"
_SOURCE_CONFIRM_REPHRASE_FALLBACK = "confirm_rephrase_fallback"
_SOURCE_REPHRASE_FALLBACK = "rephrase_fallback"
_SOURCE_SKIP_SET_MEMORY_BUTTON = "skip_set_memory_button"

# The metadata of a ProtoJSON event is JSON inside JSON, so one character of a
# prompt takes up to 14 bytes on the wire (an emoji is two escaped surrogates).
# This keeps a rephrased event under Kafka's default `message.max.bytes` of 1 MB.
_MAX_RECORDED_PROMPT_CHARS = 60_000

_RECORDED_RESPONSE_FIELDS = frozenset({"model", "usage", KEY_LATENCY_MS})

# Prompt records named this component before rephrasing left the orchestrator.
# A class-name lookup would change it and split the recorded history.
_RECORDED_COMPONENT_NAME = "Orchestrator"


class _FinishTurn(Protocol):
    def __call__(self, result: TurnResult, *, source: str) -> TurnResult: ...


class _EmitQueuedVerbatim(Protocol):
    async def __call__(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        llm_client: LLMClient,
        iteration: int,
        *,
        prepare: Optional[Callable[[AgentResponse], AgentResponse]] = None,
    ) -> Optional[TurnResult]: ...


@dataclass(frozen=True)
class OrchestratorCallbacks:
    """Orchestrator callables for queued replies and finishing the turn."""

    emit_queued_verbatim_responses: _EmitQueuedVerbatim
    """Send queued outcome and trigger replies without ending the turn."""
    cancelled_result: Callable[[int], TurnResult]
    """Finish the turn because it was cancelled."""
    completed_or_cancelled: _FinishTurn
    """Finish the turn, unless cancellation landed while emitting."""


def _bounded_transcript(messages: list[LlmMessage]) -> str:
    """Render *messages* as a transcript, keeping only the end when it is too long.

    The end holds the latest turns and the rephrase instruction.
    """
    transcript = format_messages_as_transcript(messages)
    if len(transcript) <= _MAX_RECORDED_PROMPT_CHARS:
        return transcript
    truncated_chars = len(transcript) - _MAX_RECORDED_PROMPT_CHARS
    structlogger.debug(
        "mantle.orchestrator.recorded_prompt_truncated",
        prompt_chars=len(transcript),
        kept_chars=_MAX_RECORDED_PROMPT_CHARS,
    )
    return (
        f"[{truncated_chars} earlier characters truncated]\n"
        f"{transcript[-_MAX_RECORDED_PROMPT_CHARS:]}"
    )


def _recorded_response_metadata(response: LLMResponse) -> dict[str, Any]:
    """Return the model, token usage, and latency of *response*, without content."""
    return {
        key: value
        for key, value in response.to_dict().items()
        if key in _RECORDED_RESPONSE_FIELDS
    }


def _skip_rephrase_for_custom_only(text: str, custom: Mapping[str, Any] | None) -> bool:
    """Return whether a rephrase LLM call would have no speakable text.

    Rephrase rewrites words only. A variant whose text is empty or whitespace
    and whose ``custom`` object is present is delivered verbatim so the JSON
    still reaches the channel.
    """
    return not text.strip() and custom is not None


def recorded_rephrase_metadata(
    prompt_name: str,
    completion: HookedLlmCompletion,
    original_text: str,
) -> Optional[dict[str, Any]]:
    """Return the ``prompts`` and ``domain_ground_truth`` of a rephrase.

    ``None`` unless prompts are recorded. The recorded prompt is the one
    the provider received, after request hooks. The recorded LLM response
    keeps only the model, the token usage, and the latency: the event text
    is the reply after every hook, so the record keeps no response text
    that a hook could have changed.

    ``domain_ground_truth`` holds *original_text*, the selected variant
    with memory values filled in, as the only item of a list. A CALM
    rephraser sends a list too, with every variant of the response.

    The component name is the fixed string ``Orchestrator``. These records
    were written under that name while the code lived on the orchestrator,
    and a lookup of this module's class name would split that history.
    """
    # Read at call time: `set_record_commands_and_prompts` flips the flag at
    # runtime, so a value bound at import would go stale.
    if not dialogue_understanding_utils.record_commands_and_prompts:
        return None
    return {
        PROMPTS: [
            dialogue_understanding_utils.build_prompt_record(
                _RECORDED_COMPONENT_NAME,
                prompt_name,
                _bounded_transcript(completion.request_messages),
                _recorded_response_metadata(completion.response),
            )
        ],
        DOMAIN_GROUND_TRUTH_METADATA_KEY: [original_text],
    }


class Rephrase:
    """Rephrase canned text and send replies for one turn.

    Call ``process_agent_response`` for a skill reply (WAIT, CONTINUE, or
    rephrase) and ``emit_llm_text`` for main-loop and filler text.
    ``expand_button_source``, the ``set:`` skip notice, and
    ``rephrase_and_send`` support those two entries.
    """

    def __init__(
        self,
        skill_executor: SkillExecutor,
        prompt_constructor: PromptConstructorProtocol,
        static_data: AgentBootstrap,
        model_call: ModelCall,
        callbacks: OrchestratorCallbacks,
    ) -> None:
        self._skill_executor = skill_executor
        self._prompt_constructor = prompt_constructor
        self._static_data = static_data
        self._model_call = model_call
        self._emit_queued_verbatim_responses = callbacks.emit_queued_verbatim_responses
        self._cancelled_result = callbacks.cancelled_result
        self._completed_or_cancelled = callbacks.completed_or_cancelled

    async def emit_set_memory_button_skip_notice(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        llm_client: LLMClient,
        iteration: int,
    ) -> TurnResult:
        """Tell the user a ``set:`` button tap is not actionable, then end.

        The notice text lives in ``inbound/button_skipped``. Speaking it stays
        here so the notice uses the same send path as other replies.

        The built-in skill speaks the notice. Its default reply does not
        rephrase: ``button_title`` is untrusted channel input. The raw ``set:``
        payload stays out of any later LLM prompt via ``suppress_llm_user_message``.
        """
        structlogger.debug(
            "mantle.orchestrator.set_memory_button_skip_notice",
            iteration=iteration,
        )

        async def speak(response: AgentResponse) -> Optional[TurnResult]:
            return await self.process_agent_response(
                response, tracker_handle, turn, llm_client, iteration
            )

        def add_button_title(response: AgentResponse) -> AgentResponse:
            return with_button_title(response, turn.metadata)

        async def emit_queued() -> Optional[TurnResult]:
            return await self._emit_queued_verbatim_responses(
                tracker_handle,
                turn,
                llm_client,
                iteration,
                prepare=add_button_title,
            )

        def finish_turn() -> TurnResult:
            return self._completed_or_cancelled(
                TurnResult(iteration_count=iteration),
                source=_SOURCE_SKIP_SET_MEMORY_BUTTON,
            )

        return await answer_skipped_button_tap(
            self._skill_executor,
            tracker_handle,
            turn.metadata,
            speak=speak,
            emit_queued=emit_queued,
            finish_turn=finish_turn,
        )

    async def expand_button_source(
        self,
        response: AgentResponse,
        tracker_handle: TrackerHandle,
    ) -> AgentResponse:
        """Populate ``buttons.source``, aborting if the user barges in.

        Expansion stays here because skill replies and queued verbatim sends
        both expand buttons immediately before they are sent.

        Source tools are local Python functions, but a builder may still make
        them slow. Race the lookup against the turn token so a barge-in does
        not wait for that work to finish.
        """
        return await current_turn_context().run_cancellable(
            self._skill_executor.expand_button_source(response, tracker_handle)
        )

    async def process_agent_response(
        self,
        agent_response: AgentResponse,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        llm_client: LLMClient,
        iteration: int,
    ) -> Optional[TurnResult]:
        """Handle one deterministic ``AgentResponse``.

        Three outcomes are possible:

        * ``rephrase`` set     — the canned text is reworded by the LLM before
                                 delivery (``NaturalRephrase`` or
                                 ``ConfirmRephrase``). Confirm-rephrase always
                                 ends the turn. Natural rephrase honours
                                 ``complete_delivered_step`` like verbatim
                                 delivery: ``WAIT`` returns a ``TurnResult``,
                                 ``CONTINUE`` returns ``None``. When the text
                                 has no speakable characters and ``custom`` is
                                 present, the LLM is skipped and the JSON is
                                 delivered verbatim.
        * ``mode=WAIT``           — the text is emitted verbatim and the turn ends;
                                    returns a completed ``TurnResult``.
        * ``mode=CONTINUE``       — the text is emitted verbatim but more phases or
                                    an LLM call must follow; returns ``None`` so the
                                    caller can ``continue`` the iteration loop.
        """
        try:
            agent_response = await self.expand_button_source(
                agent_response,
                tracker_handle,
            )
        except OperationCancelled:
            return self._cancelled_result(iteration)
        structlogger.debug(
            "mantle.orchestrator.pre_llm_response",
            text_preview=agent_response.text[:80],
            mode=agent_response.mode.value,
            rephrase=agent_response.rephrase is not None,
            rephrase_kind=rephrase_kind_label(agent_response.rephrase),
            has_custom=agent_response.custom is not None,
            iteration=iteration,
        )

        # Rephrase rewrites speakable text only. Custom-only variants have
        # nothing for the LLM to reword, so they stay on the verbatim send.
        skip_rephrase = _skip_rephrase_for_custom_only(
            agent_response.text, agent_response.custom
        )
        if isinstance(agent_response.rephrase, ConfirmRephrase) and not skip_rephrase:
            return await self._run_confirm_rephrase_call(
                agent_response,
                tracker_handle,
                turn,
                llm_client,
                iteration,
            )

        if isinstance(agent_response.rephrase, NaturalRephrase) and not skip_rephrase:
            return await self._run_rephrase_call(
                agent_response.text,
                tracker_handle,
                turn,
                llm_client,
                iteration,
                response_name=agent_response.response_name,
                completes_current_step=agent_response.completes_current_step,
                buttons=agent_response.buttons,
                variant_metadata=agent_response.variant_metadata,
                custom=agent_response.custom,
            )

        if has_deliverable_body(agent_response.text, agent_response.custom):
            await current_turn_context().send(
                agent_response.text,
                response_name=agent_response.response_name,
                buttons=agent_response.buttons,
                variant_metadata=agent_response.variant_metadata,
                custom=agent_response.custom,
            )

        mode = agent_response.mode
        if agent_response.completes_current_step:
            if current_turn_context().is_cancelled:
                return self._cancelled_result(iteration)
            # The executor left the frame on the producing step so the
            # message could be delivered first; complete it now (its
            # completion events land after the BotUttered) and let the
            # post-completion stack decide how the turn proceeds.
            mode = self._skill_executor.complete_delivered_step(tracker_handle)

        if mode == ResponseMode.WAIT:
            return self._completed_or_cancelled(
                TurnResult(
                    iteration_count=iteration,
                    hangup_requested=self._skill_executor.hangup_requested is True,
                ),
                source=_SOURCE_PHASE_RESPONSE_WAIT,
            )

        return None

    async def rephrase_and_send(
        self,
        text_to_rephrase: str,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        llm_client: LLMClient,
        iteration: int,
        *,
        response_name: Optional[str] = None,
        buttons: tuple[ResponseButton, ...] = (),
        variant_metadata: Optional[dict[str, Any]] = None,
        custom: Optional[dict[str, Any]] = None,
    ) -> tuple[str, Optional[TurnResult]]:
        """Ask the LLM to reword a canned response and emit the result.

        This operation does not otherwise end the turn. Callers retain control
        of WAIT versus CONTINUE behavior.

        The prompt is built via ``build_rephrase_messages`` which instructs the
        LLM to preserve meaning while rephrasing *text_to_rephrase* naturally.
        When the rephrase call fails or returns no text, the original canned
        *text_to_rephrase* is delivered verbatim so the user still hears the
        approved response. *custom* is attached to the delivered event and is
        never sent to the rephrase LLM. A custom-only utterance is delivered
        verbatim without calling the LLM.
        """
        if _skip_rephrase_for_custom_only(text_to_rephrase, custom):
            await current_turn_context().send(
                text_to_rephrase,
                response_name=response_name,
                response_source=ResponseSource.VERBATIM,
                buttons=buttons,
                variant_metadata=variant_metadata,
                custom=custom,
            )
            if current_turn_context().is_cancelled:
                return "", self._cancelled_result(iteration)
            return _SOURCE_REPHRASE_FALLBACK, None

        active_target_id = tracker_handle.active_target_id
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
        )
        messages = self._prompt_constructor.build_rephrase_messages(
            context, text_to_rephrase
        )

        # The call's chat span ends once the reworded text has been sent.
        with self._model_call.llm_response_scope():
            rephrase_completion: Optional[HookedLlmCompletion] = None
            llm_failed = False
            try:
                rephrase_completion = await self._model_call.call_with_model_hooks(
                    self._model_call.rephrase_client(llm_client),
                    messages,
                    tools=None,
                    iteration=iteration,
                    purpose=genai_semconv.LLM_PURPOSE_REPHRASE,
                    call_type=CALL_TYPE_REPHRASE,
                    allow_streaming=True,
                )
            except OperationCancelled:
                return "", self._cancelled_result(iteration)
            except HookExecutionError as exc:
                llm_failed = True
                structlogger.warning(
                    "mantle.orchestrator.rephrase_request_hook_error",
                    error_type=type(exc).__name__,
                    iteration=iteration,
                )
            except MainLlmCallFailed as exc:
                llm_failed = True
                structlogger.warning(
                    "mantle.orchestrator.rephrase_llm_error",
                    error=str(exc.cause),
                    error_type=type(exc.cause).__name__,
                    iteration=iteration,
                )

            llm_text = (
                ""
                if rephrase_completion is None or rephrase_completion.discarded
                else (rephrase_completion.text or "")
            )
            if rephrase_completion is not None and llm_text:
                structlogger.debug(
                    "mantle.orchestrator.rephrase_response",
                    original_preview=text_to_rephrase[:80],
                    rephrased_preview=llm_text[:80],
                    iteration=iteration,
                )
                await self.emit_llm_text(
                    llm_text,
                    rephrase_completion.response,
                    response_name=response_name,
                    response_source=ResponseSource.REPHRASED,
                    buttons=buttons,
                    variant_metadata=variant_metadata,
                    custom=custom,
                    streamed=rephrase_completion.streamed,
                    broker_only_metadata=recorded_rephrase_metadata(
                        REPHRASE_PROMPT_NAME, rephrase_completion, text_to_rephrase
                    ),
                )
                completion_source = _SOURCE_REPHRASE_TEXT
            else:
                if not llm_failed:
                    structlogger.warning(
                        "mantle.orchestrator.rephrase_yielded_no_text",
                        iteration=iteration,
                        has_tool_calls=bool(
                            rephrase_completion is not None
                            and rephrase_completion.response.tool_calls
                        ),
                    )
                structlogger.info(
                    "mantle.orchestrator.rephrase_fallback_to_verbatim",
                    iteration=iteration,
                )
                await current_turn_context().send(
                    text_to_rephrase,
                    response_name=response_name,
                    response_source=ResponseSource.VERBATIM,
                    buttons=buttons,
                    variant_metadata=variant_metadata,
                    custom=custom,
                )
                completion_source = _SOURCE_REPHRASE_FALLBACK

        if current_turn_context().is_cancelled:
            return "", self._cancelled_result(iteration)

        return completion_source, None

    async def emit_llm_text(
        self,
        llm_text: str,
        response: LLMResponse,
        *,
        is_filler: bool = False,
        response_name: Optional[str] = None,
        response_source: Optional[str] = None,
        buttons: tuple[ResponseButton, ...] = (),
        variant_metadata: Optional[dict[str, Any]] = None,
        custom: Optional[dict[str, Any]] = None,
        streamed: bool = True,
        broker_only_metadata: Optional[Mapping[str, Any]] = None,
    ) -> bool:
        """Deliver LLM text to the user and tracker (streamed or blocking).

        After streamed text, buttons are emitted separately without repeating
        the text so streaming channels can render the authored actions.
        ``custom`` follows that second emit as a custom-only ``send_response``
        so the JSON is not spoken or posted as another copy of the text.

        Pass ``streamed=False`` when the completion was fetched with streaming
        disabled (for example a ``modify_model_response`` or ``modify_tool_call``
        modifier forced buffering): no tokens reached the user, so text is sent
        in full via :meth:`MessageTurnContext.send`.

        Returns ``True`` when an outgoing hook rejected the text, so the caller
        can stop the turn instead of acting on a reply the user never received.
        """
        ctx = current_turn_context()
        if streamed and caller_requested_streaming(ctx.output_channel):
            # Streaming provides first-token and total-generation timings.
            return await ctx.record_streamed_message(
                llm_text,
                is_filler=is_filler,
                llm_time_to_first_token_ms=response.llm_time_to_first_token_ms,
                llm_total_time_ms=response.latency_ms,
                response_name=response_name,
                response_source=response_source,
                buttons=buttons,
                variant_metadata=variant_metadata,
                custom=custom,
                broker_only_metadata=broker_only_metadata,
            )
        # Non-streaming (or buffered on a streaming channel) provides only
        # total-generation timing.
        return await ctx.send(
            llm_text,
            is_filler=is_filler,
            response_name=response_name,
            response_source=response_source,
            llm_total_time_ms=response.latency_ms,
            buttons=buttons,
            variant_metadata=variant_metadata,
            custom=custom,
            broker_only_metadata=broker_only_metadata,
        )

    async def _run_rephrase_call(
        self,
        text_to_rephrase: str,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        llm_client: LLMClient,
        iteration: int,
        *,
        response_name: Optional[str] = None,
        completes_current_step: bool = False,
        buttons: tuple[ResponseButton, ...] = (),
        variant_metadata: Optional[dict[str, Any]] = None,
        custom: Optional[dict[str, Any]] = None,
    ) -> Optional[TurnResult]:
        """Reword and emit a canned response, then wait or continue.

        Delivery is delegated to :meth:`rephrase_and_send`; this wrapper
        preserves the response's terminal behavior unless completing its
        producing step reveals more work.

        When ``completes_current_step`` is ``True``, the producing step is
        advanced after delivery and the residual stack decides whether the
        turn waits or continues, matching the verbatim path.
        """
        completion_source, cancelled_result = await self.rephrase_and_send(
            text_to_rephrase,
            tracker_handle,
            turn,
            llm_client,
            iteration,
            response_name=response_name,
            buttons=buttons,
            variant_metadata=variant_metadata,
            custom=custom,
        )
        if cancelled_result is not None:
            return cancelled_result

        mode = ResponseMode.WAIT
        if completes_current_step:
            mode = self._skill_executor.complete_delivered_step(tracker_handle)

        if mode == ResponseMode.CONTINUE:
            return None

        return self._completed_or_cancelled(
            TurnResult(iteration_count=iteration + 1),
            source=completion_source,
        )

    async def _run_confirm_rephrase_call(
        self,
        agent_response: AgentResponse,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        llm_client: LLMClient,
        iteration: int,
    ) -> TurnResult:
        """Rephrase a filled collect ask as a confirmation question.

        On LLM failure or empty output, falls back to the canned ask text so
        the confirmation gate is preserved.
        """
        active_target_id = tracker_handle.active_target_id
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
        )
        confirm = agent_response.rephrase
        if not isinstance(confirm, ConfirmRephrase):
            raise TypeError("confirm-rephrase call requires ConfirmRephrase payload")
        messages = self._prompt_constructor.build_confirm_rephrase_messages(
            context,
            agent_response.text,
            field_name=confirm.field,
            value=confirm.value,
            field_description=confirm.field_description,
        )

        # The call's chat span ends once the question has been sent.
        with self._model_call.llm_response_scope():
            try:
                confirm_completion = await self._model_call.call_with_model_hooks(
                    self._model_call.rephrase_client(llm_client),
                    messages,
                    tools=None,
                    iteration=iteration,
                    purpose=genai_semconv.LLM_PURPOSE_CONFIRM_REPHRASE,
                    call_type=CALL_TYPE_CONFIRM_REPHRASE,
                    allow_streaming=True,
                )
            except (OperationCancelled, HookExecutionError, MainLlmCallFailed) as exc:
                cause = exc.cause if isinstance(exc, MainLlmCallFailed) else exc
                structlogger.warning(
                    "mantle.orchestrator.confirm_rephrase_failed",
                    iteration=iteration,
                    error_type=type(cause).__name__,
                )
                await current_turn_context().send(
                    agent_response.text,
                    response_name=agent_response.response_name,
                    response_source=ResponseSource.VERBATIM,
                    buttons=agent_response.buttons,
                    variant_metadata=agent_response.variant_metadata,
                    custom=agent_response.custom,
                )
                return self._completed_or_cancelled(
                    TurnResult(iteration_count=iteration + 1),
                    source=_SOURCE_CONFIRM_REPHRASE_FALLBACK,
                )

            response = confirm_completion.response
            llm_text = (
                "" if confirm_completion.discarded else (confirm_completion.text or "")
            )
            if not llm_text:
                structlogger.warning(
                    "mantle.orchestrator.confirm_rephrase_yielded_no_text",
                    iteration=iteration,
                    has_tool_calls=bool(response and response.tool_calls),
                )
                await current_turn_context().send(
                    agent_response.text,
                    response_name=agent_response.response_name,
                    response_source=ResponseSource.VERBATIM,
                    buttons=agent_response.buttons,
                    variant_metadata=agent_response.variant_metadata,
                    custom=agent_response.custom,
                )
                return self._completed_or_cancelled(
                    TurnResult(iteration_count=iteration + 1),
                    source=_SOURCE_CONFIRM_REPHRASE_FALLBACK,
                )

            structlogger.debug(
                "mantle.orchestrator.confirm_rephrase_response",
                original_preview=agent_response.text[:80],
                rephrased_preview=llm_text[:80],
                iteration=iteration,
            )
            await self.emit_llm_text(
                llm_text,
                response,
                response_name=agent_response.response_name,
                response_source=ResponseSource.REPHRASED,
                buttons=agent_response.buttons,
                variant_metadata=agent_response.variant_metadata,
                custom=agent_response.custom,
                streamed=confirm_completion.streamed,
                broker_only_metadata=recorded_rephrase_metadata(
                    CONFIRM_REPHRASE_PROMPT_NAME,
                    confirm_completion,
                    agent_response.text,
                ),
            )
            return self._completed_or_cancelled(
                TurnResult(iteration_count=iteration + 1),
                source=_SOURCE_CONFIRM_REPHRASE_TEXT,
            )
