"""Orchestrator — owns the LLM iteration loop for one turn.

Responsibilities
----------------
* Build a fresh ``PromptContext`` on **every** iteration from the live
  ``TrackerHandle`` so that the system prompt always reflects the current
  stack, memory values, and conversation history.
* Advance deterministic phases before each LLM call.
* Handle three response modes from ``SkillExecutor.advance_steps``:
    - ``WAIT``        — emit text, end turn immediately.
    - ``CONTINUE``    — emit text to tracker history, keep looping.
    - ``rephrase``    — do not emit verbatim; hand off to
                        ``Rephrase``, which asks the LLM to reword the text
                        naturally. Confirm-rephrase ends the turn.
* Call the LLM, handle the possible response shapes:
    text only              — emit, return.
    text + tool calls      — emit text, dispatch tools, continue.
    tool calls only        — dispatch tools, continue.
    listen only            — do not emit; dispatch listen; return (wait).
    listen mixed with text
    or other tools         — ignore listen; follow text / tools as above.
    neither                — retry a bounded number of times, then return error.
* Dispatch each tool call via SkillExecutor; propagate any agent response
  payloads the tool produces.
* Turn-ending results and error fallbacks are built by ``TurnResults``.
* Tool confirmation (an offered button tap, and an ask the user never
  heard) is decided in ``inbound.tool_confirmation``.

The Orchestrator contains no prompt text of its own.  Main-turn and rephrase
prompts live in ``PromptConstructor``.

Response emission
-----------------
Responses are not threaded back through a callback. A ``MessageTurnContext``
is established for the duration of the turn and exposed as an ambient
``contextvars.ContextVar``; the orchestrator emits every response with
``await current_turn_context().send(text)``. The same context carries the
per-turn cancellation token by reference, so the loop can check
``is_cancelled`` and stop execution on teardown or explicit cancellation.
In-flight LLM, tool, and skill awaits are raced against that token via
``run_cancellable``. Voice barge-in mutes delivery while execution continues;
the context consumes queued input between iterations.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import (
    Any,
    Callable,
    Dict,
    List,
    Mapping,
    Optional,
    Tuple,
)

import structlog
from pydantic import BaseModel, ConfigDict

from rasa.agents.core.cancellation import OperationCancelled
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
)
from rasa.mantle.agent_archive.bootstrap import AgentBootstrap
from rasa.mantle.builtin_skills import (
    BUILTIN_COMPLETED,
    BUILTIN_SESSION_START,
    BUILTIN_SILENCE_TIMEOUT,
    InternalErrorReason,
)
from rasa.mantle.config.agent_spec import resolve_ack_enabled
from rasa.mantle.config.builtin_tool_constraints import (
    builtin_tool_enabled,
)
from rasa.mantle.content.responses import has_deliverable_body
from rasa.mantle.hooks.constants import POINT_MODEL_RESPONSE, POINT_TOOL_CALL
from rasa.mantle.hooks.exceptions import HookExecutionError
from rasa.mantle.llm.client import (
    LLMClient,
    resolve_llm_model_name,
)
from rasa.mantle.llm.tool_names import (
    ACTIVATE_MEMORY_ITEMS,
    TOOL_ACTIVATE,
    TOOL_ENTER,
    TOOL_LISTEN,
    TOOL_SEARCH_KNOWLEDGE,
    TOOL_SET_MEMORY,
)
from rasa.mantle.memory.manager import SILENCE_TIMEOUT_COUNT_ENTRY
from rasa.mantle.memory.memory_slice import MemorySlice
from rasa.mantle.orchestration.contracts import PromptConstructorProtocol
from rasa.mantle.orchestration.custom_tools.batch_identity import (
    OUTCOME_ENGINE_REFUSAL,
    OUTCOME_RAN,
    OUTCOME_SUCCESS_NOOP,
    PreviousToolBatch,
    matching_stopping_batch,
    progress_key_for_turn,
    remember_dispatched_batch,
    stopping_outcome,
)
from rasa.mantle.orchestration.custom_tools.constraints import ResponseToolOffer
from rasa.mantle.orchestration.custom_tools.invoker import PendingInstruction
from rasa.mantle.orchestration.custom_tools.payload import (
    error_from_tool_payload as _error_from_tool_payload,
)
from rasa.mantle.orchestration.custom_tools.payload import (
    is_repeat_stopping_error,
)
from rasa.mantle.orchestration.dispatch_result import (
    STATUS_SUCCESS,
    DispatchResult,
    coerce_dispatch_result,
)
from rasa.mantle.orchestration.hooks import (
    PreflightedToolCall,
    apply_model_request_hooks,
    apply_model_response_hooks,
    apply_tool_result_hooks,
    preflight_tool_calls,
)
from rasa.mantle.orchestration.inbound.set_memory_button import (
    latest_bot_message_buttons,
)
from rasa.mantle.orchestration.inbound.skill_trigger import apply_inbound_skill_trigger
from rasa.mantle.orchestration.inbound.tool_confirmation import (
    confirmation_ask_was_delivered,
    drop_unsent_confirmation_handshake,
    resolve_offered_confirmation_button,
)
from rasa.mantle.orchestration.lifecycle.stated_fields import (
    redact_pii_in_activate_arguments,
    redact_pii_in_set_memory_arguments,
)
from rasa.mantle.orchestration.skill_executor import SkillExecutor
from rasa.mantle.orchestration.tool_calls.batch import (
    set_memory_before_first_stack_change,
    without_listen,
)
from rasa.mantle.orchestration.tool_calls.builtin.listen import (
    LISTEN_ACKNOWLEDGEMENT_ARG,
    offers_listen_with_reply,
    silent_listen_available,
)
from rasa.mantle.orchestration.tool_calls.offer_context import ToolOfferContext
from rasa.mantle.orchestration.turn_loop.internal_error import (
    consecutive_error_count,
    reset_consecutive_errors,
)
from rasa.mantle.orchestration.turn_loop.model_call import (
    MainLlmCallFailed,
    ModelCall,
)
from rasa.mantle.orchestration.turn_loop.rephrase import (
    OrchestratorCallbacks,
    Rephrase,
)
from rasa.mantle.orchestration.turn_loop.results import TurnResults
from rasa.mantle.orchestration.turn_result import (
    AgentResponse,
    NaturalRephrase,
    TurnResult,
    rephrase_kind_label,
)
from rasa.mantle.prompts.messages import (
    METADATA_TOOL_BATCH_ID,
    METADATA_TOOL_CALL_ID,
    llm_message,
    serialize_tool_result_value,
)
from rasa.mantle.prompts.system_prompt import inject_ack_reminder
from rasa.mantle.prompts.token_budget import (
    resolve_max_prompt_tokens,
    trim_history_to_budget,
)
from rasa.mantle.skills import skill_retrieval
from rasa.mantle.skills.catalog import entry_target_id_for_skill
from rasa.mantle.skills.skill_utils import lifecycle_skill_id_for_frame
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.state.turn import IncomingTurn, IncomingTurnTrigger
from rasa.mantle.tracing import (
    traced_skill_phase,
    traced_tool_execution,
)
from rasa.mantle.turn_context import (
    current_turn_context,
)
from rasa.shared.constants import ROLE_SYSTEM
from rasa.shared.core.events import (
    OrderedBlockCompleted,
    UserUttered,
    create_tool_execution_events,
)
from rasa.shared.providers.llm.llm_response import LLMResponse, LLMToolCall
from rasa.tracing.genai import semconv as genai_semconv
from rasa.tracing.genai.spans import ToolExecutionSpan
from rasa.tracing.turn import SilenceAction, record_turn_silence_decision

structlogger = structlog.get_logger()


# Tags identifying where a turn completed, recorded on the
# ``mantle.turn.completed`` log line for observability.
_SOURCE_LLM_TEXT = "llm_text"
_SOURCE_LLM_LISTEN = "llm_listen"
_SOURCE_LLM_HANGUP = "llm_hangup"
_SOURCE_EMPTY_LLM_RESPONSE = "empty_llm_response"
_SOURCE_OUTGOING_REJECTED = "outgoing_rejected"
_SOURCE_SESSION_START_FINISHED = "session_start_finished"
_SOURCE_ORDERED_BLOCK_FINISHED = "ordered_block_finished"
_SOURCE_STUCK_TOOL_REQUEST = "stuck_tool_request"


def _mcp_metadata_by_id(
    calls: List[PreflightedToolCall],
) -> Optional[Mapping[str, Mapping[str, Any]]]:
    metadata = {item.call.id: item.mcp_metadata for item in calls if item.mcp_metadata}
    return metadata or None


def _turn_progress_key(
    executor: SkillExecutor,
    tracker_handle: TrackerHandle,
) -> Optional[str]:
    """Snapshot stack, active memory, and pending confirmation."""
    return progress_key_for_turn(
        tracker_handle,
        executor.current_memory_values(tracker_handle),
        _progress_stack_signature(tracker_handle),
    )


def _extract_listen_acknowledgement(tool_calls: List[LLMToolCall]) -> Optional[str]:
    """Return the first non-blank ``acknowledgement`` on a ``listen`` call."""
    for tool_call in tool_calls:
        if tool_call.tool_name != TOOL_LISTEN:
            continue
        acknowledgement = tool_call.tool_args.get(LISTEN_ACKNOWLEDGEMENT_ARG)
        if isinstance(acknowledgement, str) and acknowledgement.strip():
            return acknowledgement.strip()
    return None


def _without_empty_set_memory(tool_calls: List[LLMToolCall]) -> List[LLMToolCall]:
    """Drop ``set_memory`` calls that name no fields.

    An empty argument map is not a write. Null values still have keys, so
    those calls stay and the executor refuses them. The count is logged
    without argument values, which can hold user text.
    """
    kept = [
        tool_call
        for tool_call in tool_calls
        if tool_call.tool_name != TOOL_SET_MEMORY or tool_call.tool_args
    ]
    dropped = len(tool_calls) - len(kept)
    if dropped:
        structlogger.info(
            "mantle.orchestrator.dropped_empty_set_memory",
            count=dropped,
        )
    return kept


def _progress_stack_signature(
    tracker_handle: TrackerHandle,
) -> Tuple[Tuple[str, Any, Any], ...]:
    """Return each frame's id, type, and step for the no-progress snapshot.

    Step id is included so a cursor move on the same frame counts as progress.
    """
    return tuple(
        (
            frame.frame_id,
            getattr(frame, "frame_type", None),
            getattr(frame, "step_id", None),
        )
        for frame in tracker_handle.stack.frames
    )


def _agent_spoke_this_turn() -> bool:
    """Whether the agent sent a non-filler message this turn.

    False outside a turn context (for example when a call is built directly).
    """
    try:
        return bool(current_turn_context().agent_messages)
    except LookupError:
        return False


class _ToolCallResult(BaseModel):
    """A tool call's result after the result hooks, as it is persisted."""

    model_config = ConfigDict(frozen=True)

    value: Any
    """Post-hook result value, recorded on the ``execute_tool`` span."""
    persisted_result: str
    """*value* serialized for the tool events."""
    arguments: Dict[str, Any]
    """Post-hook tool arguments."""
    is_error: bool
    is_hint: bool
    """Whether a result that is not an error stays in the model's history."""

    @property
    def error_message(self) -> Optional[str]:
        """Error text of a failed call; ``None`` when the call succeeded.

        Falls back to the whole result when the payload names no error message.
        """
        if not self.is_error:
            return None
        _, error_message = _error_from_tool_payload(self.persisted_result)
        return error_message or self.persisted_result


def _tool_event_metadata(
    tool_call_id: str, tool_batch_id: str, mcp_server: Optional[str]
) -> Dict[str, Any]:
    """Build the metadata stamped on a tool call's marker events."""
    metadata: Dict[str, Any] = {
        METADATA_TOOL_CALL_ID: tool_call_id,
        METADATA_TOOL_BATCH_ID: tool_batch_id,
    }
    if mcp_server is not None:
        metadata["mcp_server"] = mcp_server
    return metadata


def _silence_hangs_up(silence_count: int, max_check_ins: int) -> bool:
    """Return whether this silence timeout gets the goodbye and hangup.

    Mirrors the ``check_count`` step of the bundled ``builtin_silence_timeout``
    skill, which hangs up once the count passes the limit. The engine uses it to
    ignore silence while the skill hangs up and to label the turn in tracing. A
    builder's replacement skill may branch differently.
    """
    return silence_count > max_check_ins


class Orchestrator:
    """Coordinates one turn over prompt, phase advancement, and LLM.

    Implements ``OrchestratorProtocol``.
    """

    def __init__(
        self,
        skill_executor: SkillExecutor,
        prompt_constructor: PromptConstructorProtocol,
        static_data: AgentBootstrap,
    ) -> None:
        self._skill_executor = skill_executor
        self._lifecycle = skill_executor.lifecycle
        self._prompt_constructor = prompt_constructor
        self._static_data = static_data
        self._max_loop_iterations = static_data.agent.orchestrator.max_loop_iterations
        self._model_call = ModelCall(
            skill_executor=skill_executor,
            prompt_constructor=prompt_constructor,
            static_data=static_data,
            listen_requires_reply=self._listen_requires_reply,
        )
        # Resolved when a result is built: Rephrase finishes turns through
        # TurnResults, and the iteration-limit reply is sent through Rephrase.
        self._results = TurnResults(
            skill_executor=skill_executor,
            max_loop_iterations=self._max_loop_iterations,
            rephrase=lambda: self._rephrase,
        )
        self._rephrase = Rephrase(
            skill_executor=skill_executor,
            prompt_constructor=prompt_constructor,
            static_data=static_data,
            model_call=self._model_call,
            callbacks=OrchestratorCallbacks(
                emit_queued_verbatim_responses=self._emit_queued_verbatim_responses,
                cancelled_result=self._results.cancelled_result,
                completed_or_cancelled=self._results.completed_or_cancelled,
            ),
        )

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    async def run_turn(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
    ) -> TurnResult:
        """Execute one full user-message turn.

        A fresh ``PromptContext`` is assembled on every iteration from the
        live ``tracker_handle`` so the LLM always sees the current stack,
        slot values, and conversation history.  All prompt text (including
        the rephrase instruction) is owned by ``PromptConstructor``.

        Args:
            tracker_handle: Live state wrapper for the current tracker.
            turn: The initial user input; queued voice input may extend this turn.

        An exception that no handler below turns into a reply is answered here:
        every task on the stack is cancelled, because after an unexpected failure
        none of the stack can be trusted, and the internal error skill speaks the
        generic reply. Cancellation passes through.

        TODO(ENG-2820): Before any stack manipulation, run stale-frame cleanup
        to gracefully handle targets or steps that changed since the last turn
        on this tracker (model reload between turns).  Check the v1
        equivalent cleanup logic and reuse the same approach here.
        """
        turn_context = current_turn_context()
        errors_before_turn = consecutive_error_count(tracker_handle)
        try:
            reconsider = False
            while True:
                result = await self._iterate_turn(
                    tracker_handle, turn, reconsider=reconsider
                )
                if result is not None and (
                    turn_context.is_cancelled
                    or not await turn_context.take_pending_input()
                ):
                    # No engine-handled error this turn: the streak is over.
                    if (
                        not turn_context.is_cancelled
                        and consecutive_error_count(tracker_handle)
                        == errors_before_turn
                    ):
                        reset_consecutive_errors(tracker_handle)
                    return result
                # New user input was taken in: restart with it so per-input
                # setup (skill retrieval, executor state) reflects the new text.
                turn = turn_context.turn
                reconsider = True
        except OperationCancelled:
            raise
        except Exception as exc:
            return await self._results.uncaught_exception_result(tracker_handle, exc)

    async def _iterate_turn(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        *,
        reconsider: bool = False,
    ) -> Optional[TurnResult]:
        """Run the deterministic-phase + LLM iteration loop for one turn.

        New user input is taken in only where nothing is queued or half-handled:
        at the start of an iteration, before the prompt is built, and when an LLM
        response arrives (which is then dropped). A response the user spoke over
        ends the turn, so its tool calls never run. Tool batches and
        deterministic steps already under way finish first.

        Args:
            tracker_handle: Live state wrapper for the current tracker.
            turn: The user input this run answers.
            reconsider: Skip the first deterministic phase so the LLM answers
                newly taken-in input before further steps run.

        Returns:
            The turn result, or ``None`` when new user input was taken in and
            :meth:`run_turn` must restart with it.
        """
        llm_client = self._model_call.turn_client()

        # The ack reminder belongs on the FIRST real LLM call of the turn, which
        # is not necessarily loop iteration 0: deterministic CONTINUE responses
        # from advance_steps loop again (bumping the index) without an LLM call.
        is_first_llm_iteration = True
        # Whether the model has called search_knowledge this turn. While set, the
        # tools and prompt are trimmed to answering from the retrieved text. A
        # text-only answer clears it, so the skill's tools return on the next iteration.
        knowledge_searched = False
        # Set when a knowledge answer was just sent and the turn goes on, so the
        # next request tells the model to return to the skill. Consumed once.
        knowledge_answer_pending = False
        # Turn-local RetryModel feedback from modify_model_response or
        # modify_tool_call. Injected as an engine-only system note on the next
        # request; never persisted.
        retry_feedback: Optional[str] = None
        # Previous dispatched batch for this iteration loop only. Not stored on
        # the orchestrator: ``run_turn`` starts a new loop when new input arrives.
        previous_batch = PreviousToolBatch()

        self._skill_executor.begin_user_turn(tracker_handle)
        if turn.set_memory_button_written_key is not None:
            self._skill_executor.note_button_answered()
        if (
            turn.trigger is IncomingTurnTrigger.DTMF
            and turn.dtmf_field_name is not None
            and turn.text
        ):
            write_result = await self._skill_executor.write_dtmf_collect_value(
                tracker_handle,
                turn.dtmf_field_name,
                turn.text,
            )
            if not write_result.ok:
                # The tool's own message can echo the rejected digits.
                reason = (
                    "memory_validation_rejected"
                    if write_result.memory_validation_failed
                    else write_result.error
                )
                structlogger.warning(
                    "mantle.orchestrator.dtmf_collect_write_failed",
                    field_name=turn.dtmf_field_name,
                    memory_validation_failed=write_result.memory_validation_failed,
                    reason=reason,
                )
        self._reconcile_silence_timeout_skill(tracker_handle, turn)
        # Filled on the first model call, after a /<skill_id> command may
        # have suppressed the user line.
        # ``None`` from retrieval means the full catalogue, so a separate flag
        # records that the search already ran.
        retrieved_skill_ids: Optional[tuple[str, ...]] = None
        retrieval_done = False

        structlogger.info(
            "mantle.turn.started",
            active_target=tracker_handle.active_target_id,
            stack_depth=tracker_handle.stack_depth,
        )

        for iteration in range(self._max_loop_iterations):
            if current_turn_context().is_cancelled:
                return self._results.cancelled_result(iteration)

            if await current_turn_context().take_pending_input():
                return None

            # First iteration only. A later lap still carries the same
            # payload, and classifying it again would speak the
            # unavailable-selection notice after a successful agree cleared
            # the pending confirmation. Must run after begin_user_turn
            # (already done) and before advance_steps, which yields to the
            # model while an execute step is still paused.
            if iteration == 0:
                (
                    turn,
                    confirmation_result,
                ) = await resolve_offered_confirmation_button(
                    self._skill_executor,
                    tracker_handle,
                    turn,
                    llm_client,
                    iteration,
                    speak=self._rephrase.process_agent_response,
                    finish_turn=self._results.completed_or_cancelled,
                    emit_queued=self._emit_queued_verbatim_responses,
                )
                if confirmation_result is not None:
                    return confirmation_result
                # begin_user_turn already cleared the verbatim queue. An
                # on: activate response queued before that reset is marked
                # fired and then dropped, so the command runs here.
                if turn.trigger is IncomingTurnTrigger.USER_MESSAGE:
                    turn = await apply_inbound_skill_trigger(
                        tracker_handle=tracker_handle,
                        turn=turn,
                        skill_executor=self._skill_executor,
                        skill_catalog=self._static_data.skill_catalog,
                    )

            # Unusable ``set:`` taps: utter the packaged notice and end before
            # advance_steps so a parked collect does not re-ask or BREAK into
            # the LLM.
            if turn.skip_set_memory_button_tap:
                return await self._rephrase.emit_set_memory_button_skip_notice(
                    tracker_handle,
                    turn,
                    llm_client,
                    iteration,
                )

            # ── Step 1: Deterministic phase advancement ────────────────────
            # Run all deterministic steps (utter, noop, set_slots, end, …)
            # before involving the LLM.  Returns an AgentResponse when the
            # phase produced output that needs to be handled, or None when
            # the stack is clean and the LLM should decide what to do next.
            active_ordered_block = self._active_ordered_block(tracker_handle)
            # The phase has its own span, carrying the skill state it leaves
            # behind, so observers see the stack, conditions and tool gates
            # the next LLM call starts from.
            try:
                agent_response = None
                with traced_skill_phase(
                    tracker_handle, self._static_data.skill_catalog, iteration=iteration
                ):
                    if not reconsider:
                        agent_response = await current_turn_context().run_cancellable(
                            self._skill_executor.advance_steps(
                                tracker_handle,
                            )
                        )
                reconsider = False
            except OperationCancelled:
                return self._results.cancelled_result(iteration)
            if current_turn_context().transfer_sent:
                return self._results.completed(
                    TurnResult(iteration_count=iteration), source="transfer"
                )
            # Ordered-block execute_tool / memory writes may queue on_success,
            # on_failure, or when: utters — drain before WAIT/CONTINUE handling
            # so they are not stranded when the turn ends without LLM tools.
            queued_result = await self._emit_queued_verbatim_responses(
                tracker_handle,
                turn,
                llm_client,
                iteration,
            )
            if queued_result is not None:
                drop_unsent_confirmation_handshake(
                    self._skill_executor,
                    tracker_handle,
                    skipped_ask=agent_response,
                )
                return queued_result
            if agent_response is not None:
                result = await self._rephrase.process_agent_response(
                    agent_response,
                    tracker_handle,
                    turn,
                    llm_client,
                    iteration,
                )
                # Drop pending when this ask never reached the user: muted
                # after a barge-in, or an outgoing-text rejection that replaced
                # it with a fallback. A delivered ask stays — including one the
                # user heard before barge-in — so the next turn can resolve.
                if result is not None and not confirmation_ask_was_delivered(
                    tracker_handle, agent_response
                ):
                    drop_unsent_confirmation_handshake(
                        self._skill_executor,
                        tracker_handle,
                        skipped_ask=agent_response,
                    )
                if result is not None:
                    return result
                continue  # CONTINUE — loop again from the updated stack state

            if self._session_start_finished_without_routing(tracker_handle, turn):
                return self._results.completed_or_cancelled(
                    TurnResult(iteration_count=iteration),
                    source=_SOURCE_SESSION_START_FINISHED,
                )
            if self._ordered_block_finished_with_empty_stack(
                tracker_handle,
                active_block=active_ordered_block,
            ):
                return self._results.completed_or_cancelled(
                    TurnResult(iteration_count=iteration),
                    source=_SOURCE_ORDERED_BLOCK_FINISHED,
                )

            # ── Step 2: Build prompt and tools for the normal LLM call ────
            # A fresh PromptContext is created each iteration so the LLM
            # always sees the latest stack, memory values, and conversation
            # history rather than a snapshot from the start of the turn.
            if await current_turn_context().take_pending_input():
                return None
            if not retrieval_done:
                try:
                    retrieved_skill_ids = (
                        await skill_retrieval.retrieve_skill_ids_for_turn(
                            self._static_data,
                            tracker_handle.tracker,
                            turn,
                        )
                    )
                except skill_retrieval.SkillRetrievalSearchError as exc:
                    return await self._results.skill_retrieval_error_result(
                        exc, iteration=iteration
                    )
                retrieval_done = True
            llm_call = self._model_call.build_llm_call(
                tracker_handle,
                turn,
                knowledge_searched=knowledge_searched,
                is_first_llm_iteration=is_first_llm_iteration,
                retrieved_skill_ids=retrieved_skill_ids,
                knowledge_answered=knowledge_answer_pending,
            )
            messages = llm_call.messages
            tools = llm_call.tools
            gated_tool_names = llm_call.gated_tool_names
            knowledge_answer_pending = False

            # On the first LLM call of the turn, reinforce the acknowledgement
            # right after the user message (skipped during a collect step,
            # where the ack rule competes with collect prompting).
            if (
                is_first_llm_iteration
                and resolve_ack_enabled(
                    self._static_data.agent.fillers, is_voice=turn.is_voice
                )
                and self._skill_executor.active_collect_step(tracker_handle) is None
            ):
                messages = inject_ack_reminder(messages, self._static_data.agent)
            is_first_llm_iteration = False
            # Re-apply the token budget so the replayed tail cannot push the
            # prompt over the limit (the trim protects the tail and drops
            # history).
            messages = trim_history_to_budget(
                messages,
                max_tokens=resolve_max_prompt_tokens(self._static_data.llm),
                model_name=resolve_llm_model_name(self._static_data.llm),
            )

            # ── Step 2b: model_request hooks ───────────────────────────────
            # Observers fire-and-forget; the modify lane may rewrite messages
            # and allowlisted per-call settings. Runs once per loop iteration
            # (empty-completion retries reuse the same request).
            try:
                messages, model_settings = await apply_model_request_hooks(
                    self._static_data.hooks,
                    messages,
                    tools or None,
                    iteration=iteration,
                )
            except HookExecutionError as exc:
                return await self._results.hook_error_result(
                    exc,
                    iteration,
                    reason=InternalErrorReason.MODEL_REQUEST_HOOK_FAILED,
                )

            # Engine-owned RetryModel feedback: append after request hooks so
            # builders cannot strip the steering note.
            if retry_feedback is not None:
                messages = [
                    *messages,
                    llm_message(ROLE_SYSTEM, retry_feedback),
                ]
                retry_feedback = None
            promoted_note = self._lifecycle.take_pending_hold_note()
            if promoted_note is not None:
                messages = [
                    *messages,
                    llm_message(ROLE_SYSTEM, promoted_note),
                ]

            # ── Step 3: LLM call ───────────────────────────────────────────
            # Re-check cancellation: a barge-in may have fired while the
            # deterministic phase advanced, so abort before spending a call.
            # Buffer the full completion when a response or tool-call
            # modifier is registered: streaming would reach the user
            # before hooks can rewrite text or discard via RetryModel
            # (tool-call preflight also drops accompanying text).
            hooks = self._static_data.hooks
            allow_streaming = (
                hooks.modifier(POINT_MODEL_RESPONSE) is None
                and hooks.modifier(POINT_TOOL_CALL) is None
            )
            if current_turn_context().is_cancelled:
                return self._results.cancelled_result(iteration)
            # The call's chat span ends once the response has been applied.
            with self._model_call.llm_response_scope():
                try:
                    response = await self._model_call.call_main_with_empty_retry(
                        llm_client,
                        messages,
                        tools=tools or None,
                        gated_tool_names=gated_tool_names or None,
                        model_settings=model_settings or None,
                        iteration=iteration,
                        allow_streaming=allow_streaming,
                    )
                except OperationCancelled:
                    return self._results.cancelled_result(iteration)
                except MainLlmCallFailed as failed:
                    return await self._results.llm_error_result(failed.cause, iteration)
                self._skill_executor.note_model_responded()
                # A user who spoke during the call is not answered by this
                # response: answer their new input, or end the turn so their
                # words start the next one. Checking the floor before taking
                # input catches a barge-in whose input is then rejected.
                ctx = current_turn_context()
                user_spoke = ctx.is_interrupted
                if await ctx.take_pending_input():
                    self._model_call.mark_held_llm_response_dropped()
                    return None
                if user_spoke or ctx.is_interrupted:
                    self._model_call.mark_held_llm_response_dropped()
                    return self._results.cancelled_result(iteration)

                llm_text = response.response_text()
                tool_calls = list(response.tool_calls or [])

                # ── Step 3b: model_response hooks ──────────────────────────────
                # Before any user-visible emit or tool dispatch. Fail-open on
                # unexpected crashes; RetryModel discards this response and
                # steers the next iteration under the existing iteration cap.
                hooked = await apply_model_response_hooks(
                    self._static_data.hooks,
                    text=llm_text,
                    tool_calls=tool_calls,
                    latency_ms=response.latency_ms,
                )
                if hooked.retry is not None:
                    retry_feedback = hooked.retry.feedback
                    continue
                llm_text = hooked.text
                tool_calls = hooked.tool_calls

                # ── Step 3c: tool-call preflight ───────────────────────────────
                # Rewrite / RetryModel the batch before listen-only routing and
                # the knowledge_searched latch so both see post-hook tool names.
                tool_call_metadata_by_id = None
                if tool_calls:
                    try:
                        preflight = await preflight_tool_calls(
                            self._static_data.hooks,
                            tool_calls,
                        )
                    except HookExecutionError as exc:
                        return await self._results.hook_error_result(
                            exc,
                            iteration,
                            reason=InternalErrorReason.TOOL_CALL_HOOK_FAILED,
                        )
                    if preflight.retry is not None:
                        # Discarded before any dispatch — do not set the latch.
                        retry_feedback = preflight.retry.feedback
                        continue
                    tool_calls = [item.call for item in preflight.calls]
                    tool_call_metadata_by_id = _mcp_metadata_by_id(preflight.calls)

                kept_calls = _without_empty_set_memory(tool_calls)
                listen_requires_reply = offers_listen_with_reply(tools)
                # Listen beside an empty set_memory is not a wait. Mixed
                # listen is ignored, and the empty call is not a write, so
                # the batch is the same as a response that only named
                # set_memory. A reply-only listen with an acknowledgement is
                # the exception: the acknowledgement is the agent's reply.
                only_dropped_set_memory = (
                    bool(tool_calls)
                    and not llm_text
                    and not without_listen(kept_calls)
                    and len(kept_calls) < len(tool_calls)
                    and not (
                        listen_requires_reply
                        and _extract_listen_acknowledgement(kept_calls) is not None
                    )
                )
                if only_dropped_set_memory:
                    stopped = await self._remember_dropped_set_memory(
                        tool_calls,
                        tracker_handle,
                        previous_batch,
                        iteration,
                    )
                    if stopped is not None:
                        return stopped
                    continue
                tool_calls = kept_calls

                # ── Step 4: Handle LLM response ────────────────────────────────
                active_target_before = tracker_handle.active_target_id
                active_skill_before = tracker_handle.active_skill_id
                turn_result = await self._handle_llm_response(
                    llm_text=llm_text,
                    tool_calls=tool_calls,
                    tracker_handle=tracker_handle,
                    turn=turn,
                    llm_client=llm_client,
                    iteration=iteration,
                    knowledge_searched=knowledge_searched,
                    llm_response=response,
                    listen_available=self._silent_listen_available(
                        tracker_handle,
                        knowledge_searched,
                        is_voice=turn.is_voice,
                    ),
                    listen_requires_reply=listen_requires_reply,
                    streamed=allow_streaming,
                    tool_call_metadata_by_id=tool_call_metadata_by_id,
                    previous_batch=previous_batch,
                    enter_offered=any(tool.name == TOOL_ENTER for tool in tools),
                )
                if turn_result is not None:
                    return turn_result
            # Latch from the post-preflight batch only when search is
            # enabled. A turned-off call returns an error and never
            # queries; the name alone must not trim the next iteration.
            if builtin_tool_enabled(
                self._static_data.agent.orchestrator.tool_constraints,
                TOOL_SEARCH_KNOWLEDGE,
            ):
                knowledge_searched = knowledge_searched or any(
                    tc.tool_name == TOOL_SEARCH_KNOWLEDGE for tc in tool_calls
                )
            # The latch exists only for the search-then-answer loop. Clearing
            # it leaves that loop. It has no effect when search never ran.
            #
            # A text-only answer is the grounded reply: clear the latch so
            # the next iteration offers the skill's tools again. Mixed text +
            # listen is that same answer; listen is ignored the way
            # _handle_llm_response ignores it.
            if llm_text and not without_listen(tool_calls):
                # The return note is for a skill that is still active. It is
                # dropped only when this answer started the wrap-up, not when
                # the user was already in it.
                started_wrap_up = (
                    active_skill_before != BUILTIN_COMPLETED
                    and tracker_handle.active_skill_id == BUILTIN_COMPLETED
                )
                knowledge_answer_pending = knowledge_searched and not started_wrap_up
                knowledge_searched = False
            # The skill's other tools stay hidden, so the model calls
            # activate again instead of continuing. Any activate in the
            # batch ends the stage, including one that does not switch and
            # one that shares the response with a new search. A target
            # change from another tool ends it too.
            elif (
                any(tc.tool_name == TOOL_ACTIVATE for tc in tool_calls)
                or tracker_handle.active_target_id != active_target_before
            ):
                knowledge_searched = False

        return await self._results.max_iterations_result(
            tracker_handle, turn, llm_client
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _silent_listen_available(
        self,
        tracker_handle: TrackerHandle,
        knowledge_searched: bool,
        *,
        is_voice: bool,
    ) -> bool:
        """Whether a listen-only reply may end this call as a silent wait.

        The ``listen`` definition owns the rule. This method only gathers the
        facts, and it keeps the previous check order so a voice call skips
        later executor reads once an earlier gate has already failed.
        """
        agent_spoke = _agent_spoke_this_turn()
        listen_enabled = builtin_tool_enabled(
            self._static_data.agent.orchestrator.tool_constraints,
            TOOL_LISTEN,
        )
        pending = None
        has_active_collect_step = False
        collect_question_already_asked = False
        if (is_voice or agent_spoke) and listen_enabled and not knowledge_searched:
            pending = tracker_handle.pending_tool_confirmation_for_active_frame()
            if pending is None:
                has_active_collect_step = (
                    self._skill_executor.active_collect_step(tracker_handle) is not None
                )
                if has_active_collect_step and is_voice:
                    collect_question_already_asked = (
                        self._lifecycle.collect_question_already_asked(tracker_handle)
                    )
        return silent_listen_available(
            ToolOfferContext(
                bootstrap=self._static_data,
                memory_values={},
                is_voice=is_voice,
                knowledge_searched=knowledge_searched,
                pending_tool_confirmation=pending,
                has_active_collect_step=has_active_collect_step,
                collect_question_already_asked=collect_question_already_asked,
                agent_spoke_this_turn=agent_spoke,
                listen_enabled=listen_enabled,
            )
        )

    def _listen_requires_reply(
        self,
        tracker_handle: TrackerHandle,
        knowledge_searched: bool,
        *,
        is_voice: bool,
    ) -> bool:
        """Whether ``listen`` is offered on text only to go with a reply.

        On text, a collect whose authored question was asked in an earlier
        turn is repeated after any prose reply. When the user asks for a
        moment, the model calls ``listen`` with a short ``acknowledgement``
        that the engine sends, so the question is not repeated. A silent wait
        would look like a hang on text, so ``listen`` without one asks the
        question again. Voice uses the silent wait decided by the ``listen``
        definition instead.
        """
        return (
            not is_voice
            and builtin_tool_enabled(
                self._static_data.agent.orchestrator.tool_constraints,
                TOOL_LISTEN,
            )
            and not knowledge_searched
            and tracker_handle.pending_tool_confirmation_for_active_frame() is None
            and self._lifecycle.collect_question_already_asked(tracker_handle)
            and self._lifecycle.engine_repeats_active_collect(tracker_handle)
            and not current_turn_context().agent_messages
        )

    def _reconcile_silence_timeout_skill(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
    ) -> None:
        """Count consecutive silence and start the silence timeout skill.

        A spoken or keypad turn clears the silence count and completes an open
        check-in. A silence-timeout turn adds one to the count and starts the
        skill, which compares ``memory.system.silence_count`` with
        ``agent.voice.max_silence_check_ins`` to choose a check-in or a hangup.
        """
        if turn.trigger in (
            IncomingTurnTrigger.USER_MESSAGE,
            IncomingTurnTrigger.DTMF,
        ):
            self._resolve_silence_by_user_turn(tracker_handle, turn)
            return
        if turn.trigger is IncomingTurnTrigger.SILENCE_TIMEOUT:
            self._handle_silence_timeout(tracker_handle, turn)

    def _resolve_silence_by_user_turn(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
    ) -> None:
        """Clear the silence count and complete an open silence check-in."""
        if self._silence_count(tracker_handle) != 0:
            tracker_handle.memory.set_system(SILENCE_TIMEOUT_COUNT_ENTRY, 0)
        if self._is_silence_timeout_active(tracker_handle):
            self._skill_executor.complete_delivered_step(tracker_handle)
            structlogger.debug(
                "mantle.orchestrator.silence_timeout_resolved_by_user_turn",
                sender_id=turn.sender_id,
            )

    def _handle_silence_timeout(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
    ) -> None:
        """Count one more silence timeout and start the silence timeout skill."""
        max_check_ins = self._static_data.agent.voice.max_silence_check_ins
        silence_active = self._is_silence_timeout_active(tracker_handle)
        # The skill is already hanging up. Further silence must not start it
        # again and repeat the goodbye.
        if silence_active and _silence_hangs_up(
            self._silence_count(tracker_handle), max_check_ins
        ):
            structlogger.debug(
                "mantle.orchestrator.silence_timeout_ignored_during_hangup",
                sender_id=turn.sender_id,
            )
            return

        if silence_active and not self._lifecycle.discard_active_lifecycle_default(
            tracker_handle
        ):
            # Still count and start the skill again, so a stuck check-in
            # cannot block the hangup forever.
            structlogger.warning(
                "mantle.orchestrator.silence_timeout_skill_discard_failed",
                sender_id=turn.sender_id,
            )

        target_id = self._silence_timeout_target_id()
        if target_id is None:
            structlogger.warning(
                "mantle.orchestrator.silence_timeout_skill_unavailable",
                sender_id=turn.sender_id,
            )
            return

        silence_count = self._silence_count(tracker_handle) + 1
        tracker_handle.memory.set_system(SILENCE_TIMEOUT_COUNT_ENTRY, silence_count)
        action = (
            SilenceAction.HANGUP
            if _silence_hangs_up(silence_count, max_check_ins)
            else SilenceAction.CHECK_IN
        )
        record_turn_silence_decision(count=silence_count, action=action)
        self._skill_executor.activate(
            target_id,
            tracker_handle,
            skill_id=BUILTIN_SILENCE_TIMEOUT,
        )

    def _silence_timeout_target_id(self) -> str | None:
        """Return the silence timeout skill's entry target, if it can be activated."""
        catalog = self._static_data.skill_catalog
        skill = catalog.skill_by_id(BUILTIN_SILENCE_TIMEOUT)
        target_id = entry_target_id_for_skill(skill) if skill is not None else None
        if target_id is None or catalog.resolve_activation_target(target_id) is None:
            return None
        return target_id

    @staticmethod
    def _silence_count(tracker_handle: TrackerHandle) -> int:
        """Return the consecutive silence count, ``0`` before the first timeout."""
        silence_count = tracker_handle.memory.get_system(SILENCE_TIMEOUT_COUNT_ENTRY)
        return silence_count if isinstance(silence_count, int) else 0

    def _is_silence_timeout_active(self, tracker_handle: TrackerHandle) -> bool:
        """Return whether the active frame belongs to the silence timeout skill."""
        active_frame = tracker_handle.active_frame
        if getattr(active_frame, "skill_id", None) == BUILTIN_SILENCE_TIMEOUT:
            return True
        skill = self._static_data.skill_catalog.owning_skill_for_target_id(
            tracker_handle.active_target_id or ""
        )
        return skill is not None and skill.id == BUILTIN_SILENCE_TIMEOUT

    def _session_start_finished_without_routing(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
    ) -> bool:
        """Return whether a suppressed session-start turn should stop.

        The opener stays out of this turn so the session-start skill does not
        answer it. Once that skill is no longer active, another model call
        would route against a system-only prompt. The following user-message
        turn includes the opener.
        """
        if turn.trigger is not IncomingTurnTrigger.SESSION_START:
            return False
        if not turn.suppress_llm_user_message:
            return False
        active_skill_id = lifecycle_skill_id_for_frame(
            self._static_data.skill_catalog,
            tracker_handle.active_frame,
        )
        return active_skill_id != BUILTIN_SESSION_START

    def _ordered_block_finished_with_empty_stack(
        self,
        tracker_handle: TrackerHandle,
        *,
        active_block: Optional[Tuple[str, str]],
    ) -> bool:
        """Return whether this pass ended the active ordered block with nothing left.

        *active_block* is the ordered block on top before ``advance_steps``.
        After that call the frame is gone, so the id has to be remembered.
        A prose frame has no block id and still reaches the model. Session
        start uses its own stop before this check.

        The walk starts at the latest event and stops at the last user message,
        so a completion from an earlier turn does not end this one.

        A silent drain is a route, set, or end step that finishes the block with no
        response, so the user hears nothing on that lap. If that silence is
        reported, the builder should put a canned utter on the finishing step.
        The utter is sent before this check, and the turn ends on that line.
        """
        if active_block is None or not tracker_handle.stack.is_empty():
            return False
        events = self._tracker_events(tracker_handle)
        if events is None:
            return False
        skill_id, block_id = active_block
        for event in reversed(events):
            if isinstance(event, UserUttered):
                return False
            if (
                isinstance(event, OrderedBlockCompleted)
                and event.skill_id == skill_id
                and event.block_id == block_id
            ):
                return True
        return False

    @staticmethod
    def _active_ordered_block(
        tracker_handle: TrackerHandle,
    ) -> Optional[Tuple[str, str]]:
        """Return the ordered block on top, as ``(skill_id, block_id)``."""
        frame = tracker_handle.active_frame
        if not isinstance(frame, OrderedBlockStackFrame):
            return None
        return frame.skill_id, frame.block_id

    @staticmethod
    def _tracker_events(tracker_handle: TrackerHandle) -> Optional[Sequence[Any]]:
        """Return the event history, whether it is a deque or another sequence."""
        events = getattr(tracker_handle.tracker, "events", None)
        # str and bytes are sequences of characters, not events.
        if isinstance(events, (str, bytes)) or not isinstance(events, Sequence):
            return None
        return events

    async def _handle_llm_response(
        self,
        llm_text: Optional[str],
        tool_calls: List[LLMToolCall],
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        llm_client: LLMClient,
        iteration: int,
        llm_response: LLMResponse,
        listen_available: bool,
        knowledge_searched: bool = False,
        streamed: bool = True,
        tool_call_metadata_by_id: Optional[Mapping[str, Mapping[str, Any]]] = None,
        *,
        previous_batch: PreviousToolBatch,
        enter_offered: bool = False,
        listen_requires_reply: bool = False,
    ) -> Optional[TurnResult]:
        """Route one LLM response to the correct outcome path.

        Returns a ``TurnResult`` to stop the turn, or ``None`` to continue
        (tools were dispatched, next iteration should follow).

        Response shapes handled:
        - Text only → emit and end turn.
        - ``listen`` alone (no text, no other tools) → do not emit; dispatch
          listen; end turn (same wait as text-only). If listen was withheld
          for this call, drop it and follow the empty-response path instead.
          When *listen_requires_reply* is set, listen alone is no silent
          wait: its ``acknowledgement`` argument is sent and the turn ends,
          or, when that is missing, the open collect is asked again.
        - ``listen`` mixed with text or other tools → drop ``listen`` and
          follow the matching shape below. When *listen_requires_reply* is
          set, text plus ``listen`` still marks the reply as waiting for the
          user, so the open collect is not asked again after it.
        - Text + tools → emit text, dispatch tools (stop if any tool says WAIT).
        - Tools only → dispatch tools (stop if any tool says WAIT).
        - A repeat of the previous stopping batch → end the turn. Those tools
          are not dispatched, and filler on this step is not emitted.
        - Empty → error. A barge-in that lands on withheld listen (stripped
          to empty) reports cancelled instead.

        A text-only reply after an authored collect was already delivered, or
        while a consumer is queued under it, continues the turn so that ask
        follows the reply, unless the reply came with the reply-only ``listen``.
        With no consumer queued, a follow-up that arrives before the ask was
        delivered ends the turn.

        When *knowledge_searched* is set, a text-only answer that lands with a
        skill still active also continues the turn, so the skill carries on in
        the same turn. No resume question is asked. While a tool confirmation
        is pending, the answer is followed by its authored ask, which ends the
        turn; with no authored ask the turn ends after the answer. Nothing
        continues after the user has cancelled the turn.

        Rephrase responses never reach this method — they are handled earlier
        in the turn loop by ``Rephrase``.

        *streamed* reflects whether this completion's tokens already reached
        the user (``False`` when the main call was buffered for response or
        tool-call hooks).
        """
        # Mixed listen is ignored: text already ends the turn, other tools
        # still need to run. Strip it first so the branches below stay unchanged.
        remaining_calls = set_memory_before_first_stack_change(
            without_listen(tool_calls)
        )
        reply_waits_for_user = listen_requires_reply and any(
            tool_call.tool_name == TOOL_LISTEN for tool_call in tool_calls
        )
        # A tap on the question still on screen must keep working, and only
        # the latest agent message's buttons are accepted as taps.
        held_buttons = (
            latest_bot_message_buttons(tracker_handle.tracker.events)
            if reply_waits_for_user
            else ()
        )
        if (
            listen_requires_reply
            and not llm_text
            and tool_calls
            and not remaining_calls
            and not current_turn_context().is_cancelled
        ):
            acknowledgement = _extract_listen_acknowledgement(tool_calls)
            if acknowledgement is None:
                self._lifecycle.request_collect_reask(tracker_handle)
                return None
            await self._rephrase.emit_llm_text(
                acknowledgement, llm_response, streamed=False, buttons=held_buttons
            )
            return self._results.completed_or_cancelled(
                TurnResult(iteration_count=iteration + 1),
                source=_SOURCE_LLM_LISTEN,
            )
        # listen-only (no text, and every call is listen): silent wait.
        # Withheld listen is stripped instead so collect / confirmation /
        # post-search cannot be skipped when the model still emits listen.
        # Empty (no text, no tools) must fall through to the empty-response error.
        if listen_available and not llm_text and tool_calls and not remaining_calls:
            if current_turn_context().is_cancelled:
                return self._results.cancelled_result(iteration)
            try:
                await self._dispatch_tool_calls(
                    tool_calls,
                    tracker_handle,
                    iteration,
                    tool_call_metadata_by_id,
                    enter_offered=enter_offered,
                    knowledge_searched=knowledge_searched,
                )
            except HookExecutionError as exc:
                return await self._results.hook_error_result(
                    exc,
                    iteration,
                    reason=InternalErrorReason.TOOL_CALL_HOOK_FAILED,
                )
            except OperationCancelled:
                return self._results.cancelled_result(iteration)
            return self._results.completed_or_cancelled(
                TurnResult(iteration_count=iteration + 1),
                source=_SOURCE_LLM_LISTEN,
            )
        tool_calls = remaining_calls
        stuck = matching_stopping_batch(
            tool_calls,
            previous_batch,
            _turn_progress_key(self._skill_executor, tracker_handle),
        )
        if stuck is not None:
            return await self._stop_stuck_tool_request(
                tool_calls,
                tracker_handle,
                iteration,
                outcome=stuck.outcome,
            )
        # After stripping withheld listen this looks empty. Cancellation or a
        # barge-in is not an LLM error: once the user has the floor, their input
        # comes next.
        ctx = current_turn_context()
        if (ctx.is_cancelled or ctx.is_interrupted) and not llm_text and not tool_calls:
            return self._results.cancelled_result(iteration)

        # Text-only: emit, then repeat a pending confirmation's ask, re-ask an
        # open collect, carry on with the skill after a knowledge answer, or end.
        if llm_text and not tool_calls:
            structlogger.debug(
                "mantle.orchestrator.text_response",
                text_preview=llm_text[:80],
            )
            await self._rephrase.emit_llm_text(
                llm_text, llm_response, streamed=streamed, buttons=held_buttons
            )
            # The pause owns the conversation until the user answers it, so the
            # answer must not leave them with an unheard question. The ask is
            # spoken here, not by another iteration, to keep its authored buttons and
            # to keep the model from resolving the pause on its own.
            if knowledge_searched and not current_turn_context().is_cancelled:
                confirmation_reask = self._skill_executor.confirmation_reask(
                    tracker_handle
                )
                if confirmation_reask is not None:
                    reask_result = await self._rephrase.process_agent_response(
                        confirmation_reask,
                        tracker_handle,
                        turn,
                        llm_client,
                        iteration,
                    )
                    if reask_result is not None:
                        return reask_result
            # The turn would end with the collect still open after a reply that
            # was not its answer; continue so advance_steps asks it with its
            # buttons. On text, a reply sent with listen already told the user
            # to take their time, so repeating the question would contradict it.
            # Checked before the knowledge branch so the authored ask wins over
            # any other follow-up.
            if (
                not current_turn_context().is_cancelled
                and not reply_waits_for_user
                and self._lifecycle.collect_question_follows_text_reply(tracker_handle)
            ):
                self._lifecycle.request_collect_reask(tracker_handle)
                return None
            # A knowledge answer is a side step, not a topic change: the skill
            # stays active and the next iteration decides what it needs. The caller
            # clears the knowledge_searched flag for that iteration.
            if (
                knowledge_searched
                and not current_turn_context().is_cancelled
                and self._skill_executor.skill_continues_after_knowledge_answer(
                    tracker_handle
                )
            ):
                return None
            # The answer was spoken and nothing is left on the stack. A listen
            # bundled with the text was already stripped, so it does not skip
            # this wrap-up. An active skill returned above.
            if (
                knowledge_searched
                and not current_turn_context().is_cancelled
                and self._static_data.agent.knowledge_answering.completed_enabled
                and self._lifecycle.activate_builtin_completed_after_knowledge(
                    tracker_handle
                )
            ):
                return None
            return self._results.completed_or_cancelled(
                TurnResult(iteration_count=iteration + 1),
                source=_SOURCE_LLM_TEXT,
            )

        # Text with tool calls: emit the text as a filler before the tools run.
        if llm_text and tool_calls:
            structlogger.debug(
                "mantle.orchestrator.text_with_tools",
                text_preview=llm_text[:80],
                tool_count=len(tool_calls),
            )
            filler_rejected = await self._rephrase.emit_llm_text(
                llm_text,
                llm_response,
                is_filler=True,
                streamed=streamed,
            )
            if (
                filler_rejected
                and current_turn_context().ends_turn_on_rejected_outgoing_text
            ):
                return self._results.completed_or_cancelled(
                    TurnResult(iteration_count=iteration + 1),
                    source=_SOURCE_OUTGOING_REJECTED,
                )

        # Empty response: neither text nor tool calls. Warnings for empty
        # attempts (including exhaustion) are owned by
        # ``ModelCall.call_main_with_empty_retry`` so the final empty is not
        # double-logged here.
        if not tool_calls:
            return self._results.completed(
                TurnResult(
                    error="LLM returned an empty response",
                    iteration_count=iteration + 1,
                ),
                source=_SOURCE_EMPTY_LLM_RESPONSE,
            )

        if current_turn_context().is_cancelled:
            return self._results.cancelled_result(iteration)

        # Dispatch all tool calls; next iteration handles any phase responses.
        # Tool-call hooks already preflighted this batch in ``run_turn`` so
        # routing and the knowledge_searched latch see rewritten names.
        progress_before = _turn_progress_key(self._skill_executor, tracker_handle)
        try:
            batch_outcome = await self._dispatch_tool_calls(
                tool_calls,
                tracker_handle,
                iteration,
                tool_call_metadata_by_id,
                enter_offered=enter_offered,
                knowledge_searched=knowledge_searched,
            )
        except HookExecutionError as exc:
            if current_turn_context().transfer_sent:
                return self._results.completed(
                    TurnResult(iteration_count=iteration + 1), source="transfer"
                )
            return await self._results.hook_error_result(
                exc,
                iteration,
                reason=InternalErrorReason.TOOL_CALL_HOOK_FAILED,
            )
        except OperationCancelled:
            return self._results.cancelled_result(iteration)
        if current_turn_context().transfer_sent:
            return self._results.completed(
                TurnResult(iteration_count=iteration + 1), source="transfer"
            )
        progress_after = _turn_progress_key(self._skill_executor, tracker_handle)
        remember_dispatched_batch(
            previous_batch,
            tool_calls,
            stopping_outcome(batch_outcome, progress_before, progress_after),
            progress_after,
        )
        # A tool with requires_confirmation writes an awaiting_confirmation
        # result and queues a WAIT ask — end the turn so the user can answer
        # before the LLM continues. resolve(false) queues a WAIT denial for the
        # same reason. Drain activate/when/outcome utters queued earlier in the
        # same batch first so a confirmation WAIT does not strand them.
        queued_result = await self._emit_queued_verbatim_responses(
            tracker_handle,
            turn,
            llm_client,
            iteration,
        )
        if queued_result is not None:
            self._skill_executor.clear_hangup_request()
            drop_unsent_confirmation_handshake(self._skill_executor, tracker_handle)
            return queued_result
        confirmation_ask = self._skill_executor.consume_confirmation_ask()
        if confirmation_ask is not None:
            self._skill_executor.clear_hangup_request()
            result = await self._rephrase.process_agent_response(
                confirmation_ask,
                tracker_handle,
                turn,
                llm_client,
                iteration,
            )
            # Same as the advance_steps path: clear pending when the ask never
            # reached the user (muted after a barge-in, or an outgoing-text
            # rejection). A delivered ask stays so the next turn can resolve.
            if result is not None and not confirmation_ask_was_delivered(
                tracker_handle, confirmation_ask
            ):
                tracker_handle.clear_pending_tool_confirmation()
            return result
        confirmation_denial = self._skill_executor.consume_confirmation_denial()
        if confirmation_denial is not None:
            self._skill_executor.clear_hangup_request()
            return await self._rephrase.process_agent_response(
                confirmation_denial,
                tracker_handle,
                turn,
                llm_client,
                iteration,
            )
        if self._skill_executor.hangup_requested is True:
            return self._results.completed_or_cancelled(
                TurnResult(iteration_count=iteration + 1, hangup_requested=True),
                source=_SOURCE_LLM_HANGUP,
            )
        return None

    async def _emit_queued_verbatim_responses(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        llm_client: LLMClient,
        iteration: int,
        *,
        prepare: Optional[Callable[[AgentResponse], AgentResponse]] = None,
    ) -> Optional[TurnResult]:
        """Send queued outcome/trigger responses in authored order.

        Opted-in items are reworded one at a time via
        :meth:`Rephrase.rephrase_and_send`; others are sent verbatim. This path does
        not end the turn. Cancellation during button-source expansion or a
        rephrase aborts remaining queued items and returns a cancelled result.
        ``prepare`` rewrites each response before it is expanded and sent.
        """
        for queued_response in self._skill_executor.consume_verbatim_responses():
            if prepare is not None:
                queued_response = prepare(queued_response)
            try:
                queued_response = await self._rephrase.expand_button_source(
                    queued_response,
                    tracker_handle,
                )
            except OperationCancelled:
                return self._results.cancelled_result(iteration)
            if not has_deliverable_body(queued_response.text, queued_response.custom):
                continue
            structlogger.debug(
                "mantle.orchestrator.queued_response",
                response_name=queued_response.response_name,
                rephrase=queued_response.rephrase is not None,
                rephrase_kind=rephrase_kind_label(queued_response.rephrase),
                has_custom=queued_response.custom is not None,
                iteration=iteration,
            )
            if isinstance(queued_response.rephrase, NaturalRephrase):
                _, cancelled_result = await self._rephrase.rephrase_and_send(
                    queued_response.text,
                    tracker_handle,
                    turn,
                    llm_client,
                    iteration,
                    response_name=queued_response.response_name,
                    buttons=queued_response.buttons,
                    variant_metadata=queued_response.variant_metadata,
                    custom=queued_response.custom,
                )
                if cancelled_result is not None:
                    return cancelled_result
            else:
                await current_turn_context().send(
                    queued_response.text,
                    response_name=queued_response.response_name,
                    buttons=queued_response.buttons,
                    variant_metadata=queued_response.variant_metadata,
                    custom=queued_response.custom,
                )
        return None

    async def _dispatch_tool_calls(
        self,
        tool_calls: List[LLMToolCall],
        tracker_handle: TrackerHandle,
        iteration: int,
        tool_call_metadata_by_id: Optional[Mapping[str, Mapping[str, Any]]] = None,
        *,
        enter_offered: bool = False,
        knowledge_searched: bool = False,
    ) -> Optional[str]:
        """Dispatch all tool calls and persist results on the tracker.

        Caller must already have run ``preflight_tool_calls`` on *tool_calls*
        (in ``run_turn``) so listen-only routing and the ``knowledge_searched``
        latch use post-hook names. Confirmation and tool-constraint gates still
        run inside ``SkillExecutor.dispatch_tool_call``. Confirmation resume,
        settable writes, and correction replay do not enter this method and
        therefore do not invoke tool-call hooks.

        ``tool_call_metadata_by_id`` is MCP ``_meta`` keyed by tool-call id for
        this dispatch. It is forwarded beside ``tool_args`` and is not written
        onto the ``ToolExecuted`` event. A ``requires_confirmation`` pause of an
        MCP tool stores it on ``system.pending_tool_confirmation``.

        After each successful dispatch, ``on_tool_result`` /
        ``modify_tool_result`` may rewrite the persisted result (fail-open).
        Tool-call ids and batch metadata are preserved. The rewritten
        ``is_error`` also decides the tool's ``on_success`` / ``on_failure``
        response.

        Tool calls are state transitions (memory writes, target activation /
        completion, custom ``@tool`` functions). A tool with
        ``requires_confirmation`` also queues a user-facing WAIT ask that the
        caller emits after this method returns. Decline via
        ``resolve_tool_confirmation(false)`` queues a WAIT denial the same way.
        All calls in the batch are still dispatched so each ``tool_call_id``
        gets a result (the paused tool receives an ``awaiting_confirmation``
        payload). Text the agent should send outside confirmation WAIT paths is
        produced by ``SkillExecutor.advance_steps`` on the next iteration.

        Each dispatch is raced against the turn cancellation token so call
        teardown aborts an in-flight tool / skill call promptly. Remaining tools
        in the batch are not started after cancel. A voice barge-in does not
        cancel: the batch finishes and new input is taken in afterwards.

        ``ToolResult.next`` instructions returned by tools in the batch run
        once, in queue order, after every call in the batch has dispatched and
        its events are on the tracker. The whole batch therefore runs against
        the skill state the LLM planned it for. A call whose result a hook
        turned into an error contributes no instructions. On cancellation
        nothing is applied; the next turn discards the queue.

        Each dispatch writes a ``ToolExecuted`` event with replay metadata, so
        later iterations rebuild one native OpenAI tool message from the tracker.

        Returns:
            ``engine_refusal`` when every persisted result is an engine
            refusal or a schema reject. ``ran`` when every call succeeded.
            ``None`` when the batch is empty or any call failed outside
            those two codes. The caller records a no-progress stop from this.
        """
        if not tool_calls:
            return None

        # Snapshot once. Later calls must not rebuild the offer from memory
        # this batch has already written. ``search_knowledge`` drops custom
        # tools from that snapshot for the rest of the batch.
        response_offer = self._skill_executor.response_tool_offer(
            tracker_handle,
            knowledge_searched=knowledge_searched,
        )
        offer_for_call = response_offer
        searched_for_call = knowledge_searched
        search_enabled = builtin_tool_enabled(
            self._static_data.agent.orchestrator.tool_constraints,
            TOOL_SEARCH_KNOWLEDGE,
        )
        tool_batch_id = f"{iteration}-{tool_calls[0].id}"
        ctx = current_turn_context()
        all_repeat_stopping = True
        any_error = False
        next_instructions: List[PendingInstruction] = []

        for tc in tool_calls:
            if ctx.is_cancelled:
                raise OperationCancelled()
            structlogger.info(
                "mantle.tool.dispatched",
                tool_name=tc.tool_name,
                iteration=iteration,
            )
            # The span's arguments and result are the *post-hook* persisted
            # ones so a redaction reaches traces, not only the tracker / next
            # prompt. It starts with the redacted request arguments, so even
            # a dispatch that raises never puts ``pii: true`` values on it.
            with traced_tool_execution(
                tracker_handle.tracker,
                tool_name=tc.tool_name,
                tool_call_id=tc.id,
                arguments=self._recorded_tool_arguments(
                    tc.tool_name, tc.tool_args, tracker_handle.active_skill_id
                ),
                skill_id=tracker_handle.active_skill_id,
                source=genai_semconv.TOOL_SOURCE_MODEL,
            ) as tool_span:
                result = await self._execute_tool_call(
                    tc,
                    tracker_handle,
                    tool_batch_id,
                    tool_span,
                    tool_call_metadata=(tool_call_metadata_by_id or {}).get(tc.id)
                    or None,
                    enter_offered=enter_offered,
                    knowledge_searched=searched_for_call,
                    response_offer=offer_for_call,
                )
            if ctx.transfer_sent:
                return OUTCOME_RAN
            if (
                tc.tool_name == TOOL_SEARCH_KNOWLEDGE
                and search_enabled
                and not searched_for_call
            ):
                searched_for_call = True
                offer_for_call = offer_for_call.without_custom_tools()
            if not is_repeat_stopping_error(result.persisted_result):
                all_repeat_stopping = False
            if result.is_error:
                any_error = True
            queued = self._skill_executor.take_pending_tool_instructions()
            if queued and result.is_error:
                # A result hook turned this call into a failure; treat its
                # control flow as failed too.
                structlogger.warning(
                    "mantle.orchestrator.tool.next_dropped_by_hook",
                    tool_name=tc.tool_name,
                    count=len(queued),
                )
            else:
                next_instructions.extend(queued)

        if ctx.is_cancelled:
            raise OperationCancelled()
        self._skill_executor.run_tool_instructions(next_instructions, tracker_handle)
        if all_repeat_stopping:
            return OUTCOME_ENGINE_REFUSAL
        if any_error:
            return None
        return OUTCOME_RAN

    async def _remember_dropped_set_memory(
        self,
        tool_calls: List[LLMToolCall],
        tracker_handle: TrackerHandle,
        previous_batch: PreviousToolBatch,
        iteration: int,
    ) -> Optional[TurnResult]:
        """Count a dropped empty ``set_memory`` toward the no-progress stop.

        The call is not dispatched and writes no tracker event, so that stop
        would otherwise never see it. A repeat of the same call ends the
        turn. The first one returns ``None``, and the caller continues the
        loop so a scripted question or another model reply can still happen.
        """
        progress_key = _turn_progress_key(self._skill_executor, tracker_handle)
        stuck = matching_stopping_batch(
            tool_calls,
            previous_batch,
            progress_key,
        )
        if stuck is not None:
            return await self._stop_stuck_tool_request(
                tool_calls,
                tracker_handle,
                iteration,
                outcome=stuck.outcome,
            )
        remember_dispatched_batch(
            previous_batch,
            tool_calls,
            OUTCOME_ENGINE_REFUSAL,
            progress_key,
        )
        return None

    async def _stop_stuck_tool_request(
        self,
        tool_calls: List[LLMToolCall],
        _tracker_handle: TrackerHandle,
        iteration: int,
        *,
        outcome: str,
    ) -> TurnResult:
        """End the turn on a repeated tool request that will not progress.

        Does not dispatch *tool_calls*, so a ``hangup`` in this batch does not
        end the call. An engine refusal speaks ``utter_could_not_finish`` as
        written. A success that changed nothing speaks it only when this turn
        has no substantive agent message yet. Skips the reply after cancel or
        barge-in. Filler that arrived with this step is not emitted; tokens
        already streamed stay. The turn is not a model failure.
        """
        visible_calls = without_listen(tool_calls)

        structlogger.info(
            "mantle.orchestrator.stuck_tool_request",
            tool_names=sorted({call.tool_name for call in visible_calls}),
            tool_count=len(visible_calls),
            iteration=iteration,
            outcome=outcome,
        )
        ctx = current_turn_context()
        if ctx.is_cancelled or ctx.is_interrupted:
            return self._results.cancelled_result(iteration)
        if outcome == OUTCOME_SUCCESS_NOOP and ctx.agent_messages:
            return self._results.completed(
                TurnResult(iteration_count=iteration + 1),
                source=_SOURCE_STUCK_TOOL_REQUEST,
            )
        await self._results.answer_turn_error(InternalErrorReason.COULD_NOT_FINISH)
        if ctx.is_cancelled:
            return self._results.cancelled_result(iteration + 1)
        return self._results.completed(
            TurnResult(iteration_count=iteration + 1),
            source=_SOURCE_STUCK_TOOL_REQUEST,
        )

    async def _execute_tool_call(
        self,
        tc: LLMToolCall,
        tracker_handle: TrackerHandle,
        tool_batch_id: str,
        tool_span: ToolExecutionSpan,
        *,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
        enter_offered: bool = False,
        knowledge_searched: bool = False,
        response_offer: Optional[ResponseToolOffer] = None,
    ) -> _ToolCallResult:
        """Dispatch one tool call, apply result hooks and persist its events.

        Appends the ``ToolExecuted`` marker followed by any memory validation
        tool events queued during dispatch, and stamps the post-hook arguments
        and result on *tool_span*, the arguments as recorded on the marker.

        The tool's ``on_success`` / ``on_failure`` response is chosen from the
        post-hook ``is_error``, so a hook that changes it changes the response.
        """
        # A set_memory that resumes a paused task changes the active skill;
        # its bare names still belong to the skill active when it started.
        scope_skill_id = tracker_handle.active_skill_id
        memory_skill_id, _ = tracker_handle.memory_scope()
        dispatch = await self._run_tool(
            tc,
            tracker_handle,
            tool_call_metadata=tool_call_metadata,
            enter_offered=enter_offered,
            knowledge_searched=knowledge_searched,
            response_offer=response_offer,
        )
        result = await self._apply_tool_result_hooks(
            tc,
            dispatch,
            scope_skill_id,
            tracker_handle=tracker_handle,
            memory=(
                MemorySlice(tracker_handle.memory, memory_skill_id)
                if memory_skill_id
                else None
            ),
        )
        # Same tool-call id as during dispatch, so the `when:` match state it
        # records is still attributed to this call.
        with tracker_handle.recording_tool_call(tc.id):
            self._skill_executor.finish_tool_outcome(
                tc.tool_name, is_error=result.is_error
            )
        tool_span.record_arguments(result.arguments)
        tool_span.record_result(
            result=result.value,
            is_error=result.is_error,
            error_message=result.error_message,
        )
        self._persist_tool_events(tc, tracker_handle, tool_batch_id, result)
        return result

    async def _run_tool(
        self,
        tc: LLMToolCall,
        tracker_handle: TrackerHandle,
        *,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
        enter_offered: bool = False,
        knowledge_searched: bool = False,
        response_offer: Optional[ResponseToolOffer] = None,
    ) -> DispatchResult:
        """Run the tool through the skill executor, raced against cancellation."""
        dispatch = await current_turn_context().run_cancellable(
            self._skill_executor.dispatch_tool_call(
                tool_name=tc.tool_name,
                tool_args=tc.tool_args,
                tracker_handle=tracker_handle,
                tool_call_id=tc.id,
                tool_call_metadata=tool_call_metadata,
                enter_offered=enter_offered,
                knowledge_searched=knowledge_searched,
                response_offer=response_offer,
            )
        )
        return coerce_dispatch_result(dispatch)

    async def _apply_tool_result_hooks(
        self,
        tc: LLMToolCall,
        dispatch: DispatchResult,
        scope_skill_id: Optional[str],
        *,
        tracker_handle: TrackerHandle,
        memory: Optional[MemorySlice],
    ) -> _ToolCallResult:
        """Let ``on_tool_result`` / ``modify_tool_result`` hooks rewrite a result.

        Memory the modify hook writes is stamped with this call's id, so it
        joins the ``ToolExecuted`` marker appended after the hooks run.
        *memory* is ``None`` when no skill was active at call start.
        """
        normalized_result = dispatch.content or f"{tc.tool_name}: done"
        if dispatch.hooked_result is not None and not dispatch.awaiting_confirmation:
            # The confirmed step's hooks already ran on this result. Its
            # arguments belong to the step, not to this resolve call.
            value = dispatch.hooked_result.value
            is_error = dispatch.hooked_result.is_error
            arguments = dict(tc.tool_args)
        else:
            with tracker_handle.recording_tool_call(tc.id):
                hooked = await apply_tool_result_hooks(
                    self._static_data.hooks,
                    tool_name=tc.tool_name,
                    arguments=dict(tc.tool_args),
                    value=normalized_result,
                    is_error=dispatch.is_error,
                    memory=memory,
                    awaiting_confirmation=dispatch.awaiting_confirmation,
                )
            value, is_error, arguments = hooked.value, hooked.is_error, hooked.arguments
        persisted_result = serialize_tool_result_value(tc.tool_name, value)
        return _ToolCallResult(
            value=value,
            persisted_result=persisted_result,
            arguments=self._recorded_tool_arguments(
                tc.tool_name, arguments, scope_skill_id
            ),
            is_error=is_error,
            # A hint, an error that a result hook cleared, or a success a
            # result hook rewrote stays in history.
            is_hint=not is_error
            and (dispatch.status != STATUS_SUCCESS or value != normalized_result),
        )

    def _recorded_tool_arguments(
        self,
        tool_name: str,
        arguments: Mapping[str, Any],
        scope_skill_id: Optional[str],
    ) -> dict[str, Any]:
        """Return arguments safe to persist on ``ToolExecuted`` and trace spans.

        ``activate``, ``enter`` and ``set_memory`` can carry ``pii: true``
        fields. Those values must not land on the tracker, even when the hold
        never stores them.

        Args:
            tool_name: Dispatched tool name.
            arguments: Hooked tool-call arguments.
            scope_skill_id: The skill active when the call started, which owns
                the bare names of a ``set_memory`` call.

        Returns:
            A copy of *arguments*, with private field values replaced.
        """
        if tool_name == TOOL_SET_MEMORY:
            return redact_pii_in_set_memory_arguments(
                self._static_data.skill_catalog, scope_skill_id, arguments
            )
        recorded = dict(arguments)
        if tool_name not in (TOOL_ACTIVATE, TOOL_ENTER):
            return recorded
        target_id = recorded.get("target_id")
        skill = (
            self._static_data.skill_catalog.owning_skill_for_target_id(target_id)
            if isinstance(target_id, str) and target_id
            else None
        )
        if skill is None:
            recorded.pop(ACTIVATE_MEMORY_ITEMS, None)
            return recorded
        return redact_pii_in_activate_arguments(skill, recorded)

    def _persist_tool_events(
        self,
        tc: LLMToolCall,
        tracker_handle: TrackerHandle,
        tool_batch_id: str,
        result: _ToolCallResult,
    ) -> None:
        """Append the tool's marker event, then its queued memory validation events.

        Memory validation tool events are drained after the marker so they
        land AFTER this tool's own ``ToolExecuted`` on the tracker.
        """
        mcp_server = self._skill_executor.mcp_server_for_tool(
            tc.tool_name, tracker_handle
        )
        active_skill_id, _ = tracker_handle.memory_scope()
        tracker_handle.apply_events(
            create_tool_execution_events(
                tool_name=tc.tool_name,
                arguments=result.arguments,
                source="mcp" if mcp_server is not None else "local",
                result=result.persisted_result,
                is_error=result.is_error,
                error_message=result.error_message,
                mcp_server=mcp_server,
                metadata=_tool_event_metadata(tc.id, tool_batch_id, mcp_server),
                skill_id=active_skill_id or None,
                is_hint=result.is_hint,
            )
        )
        memory_validation_events = tracker_handle.drain_memory_validation_events()
        if memory_validation_events:
            tracker_handle.apply_events(memory_validation_events)
