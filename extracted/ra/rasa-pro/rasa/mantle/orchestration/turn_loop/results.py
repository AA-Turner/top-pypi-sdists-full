"""Build the results that end a turn, and speak the error fallbacks.

The orchestrator decides when a turn ends and builds one ``TurnResults`` for
the turn. Logged event names stay as they were when this code lived on the
orchestrator, so existing log queries keep matching.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

import structlog

from rasa.mantle.builtin_skills import (
    UTTER_COULD_NOT_FINISH,
    UTTER_INTERNAL_ERROR,
    UTTER_ITERATION_LIMIT,
    UTTER_MODEL_CALL_ERROR,
    UTTER_MODEL_REQUEST_HOOK_ERROR,
    UTTER_TOOL_CALL_HOOK_ERROR,
    ErrorHandledBy,
    InternalErrorReason,
)
from rasa.mantle.content.responses import ResponseButton
from rasa.mantle.llm.client import LLMClient
from rasa.mantle.orchestration.skill_executor import SkillExecutor
from rasa.mantle.orchestration.turn_loop.internal_error import (
    TURN_ERROR_DEFAULT_TEXT,
    ReplyRephraser,
    answer_with_internal_error_skill,
    record_consecutive_error,
    send_turn_error_reply,
    traceback_frames,
    usable_turn_error_text,
)
from rasa.mantle.orchestration.turn_loop.rephrase import Rephrase
from rasa.mantle.orchestration.turn_result import ResolvedUtterance, TurnResult
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.state.turn import IncomingTurn
from rasa.mantle.turn_context import current_turn_context
from rasa.shared.core.events import InternalErrorHandled

structlogger = structlog.get_logger()


_TURN_ERROR_REPLY_BY_REASON = {
    InternalErrorReason.ITERATION_LIMIT: UTTER_ITERATION_LIMIT,
    InternalErrorReason.MODEL_CALL_FAILED: UTTER_MODEL_CALL_ERROR,
    InternalErrorReason.MODEL_REQUEST_HOOK_FAILED: UTTER_MODEL_REQUEST_HOOK_ERROR,
    InternalErrorReason.TOOL_CALL_HOOK_FAILED: UTTER_TOOL_CALL_HOOK_ERROR,
    InternalErrorReason.COULD_NOT_FINISH: UTTER_COULD_NOT_FINISH,
    InternalErrorReason.INTERNAL_ERROR: UTTER_INTERNAL_ERROR,
}
"""Packaged reply to speak when the internal error skill is not available."""
_HOOK_EXECUTION_FAILED = "Hook execution failed."
_LLM_CALL_FAILED = "LLM call failed."
_INTERNAL_ERROR = "Internal error."

# Tags identifying where a turn completed, recorded on the
# ``mantle.turn.completed`` log line for observability.
_SOURCE_MAX_ITERATIONS = "max_iterations"
_SOURCE_LLM_ERROR = "llm_error"
_SOURCE_HOOK_ERROR = "hook_error"
_SOURCE_SKILL_RETRIEVAL_ERROR = "skill_retrieval_error"
_SOURCE_INTERNAL_ERROR = "internal_error"
_SOURCE_CANCELLED = "cancelled"


class TurnResults:
    """Build turn results and speak an engine-handled error.

    ``rephrase`` is resolved when a result is built. ``Rephrase`` finishes
    turns through this object, and the iteration-limit reply is the one error
    the model can still rephrase.
    """

    def __init__(
        self,
        skill_executor: SkillExecutor,
        max_loop_iterations: int,
        rephrase: Callable[[], Rephrase],
    ) -> None:
        self._skill_executor = skill_executor
        self._max_loop_iterations = max_loop_iterations
        self._resolve_rephrase = rephrase

    async def uncaught_exception_result(
        self, tracker_handle: TrackerHandle, exc: Exception
    ) -> TurnResult:
        """End the turn after an exception that nothing else handled.

        Every task is cancelled, not kept: after an unexpected failure the state
        of the stack cannot be trusted, and resuming any of it would likely fail
        the same way, for example when a model reload left frames that point at
        removed content. If the error skill itself was running, it is discarded and
        the fixed sentence is spoken, so the failure cannot loop. The log carries
        the exception type and the stack frames, never the message, which can
        echo user or provider text.
        """
        structlogger.error(
            "mantle.orchestrator.uncaught_exception",
            error_type=type(exc).__name__,
            stack=traceback_frames(exc),
        )
        turn_context = current_turn_context()
        if turn_context.is_cancelled:
            return self.cancelled_result(0)

        if self._skill_executor.lifecycle.is_internal_error_skill_active(
            tracker_handle
        ):
            self._skill_executor.lifecycle.discard_active_lifecycle_default(
                tracker_handle
            )
            self._skill_executor.lifecycle.abandon_all_tasks(tracker_handle)
            record_consecutive_error(tracker_handle)
            await turn_context.send(TURN_ERROR_DEFAULT_TEXT)
            if not turn_context.is_cancelled:
                tracker_handle.apply_events(
                    [
                        InternalErrorHandled(
                            reason=InternalErrorReason.INTERNAL_ERROR.value,
                            handled_by=ErrorHandledBy.FIXED_FALLBACK.value,
                        )
                    ]
                )
        else:
            self._skill_executor.lifecycle.abandon_all_tasks(tracker_handle)
            await self.answer_turn_error(InternalErrorReason.INTERNAL_ERROR)
        if turn_context.is_cancelled:
            return self.cancelled_result(0)
        return self.completed(
            TurnResult(error=_INTERNAL_ERROR), source=_SOURCE_INTERNAL_ERROR
        )

    async def answer_turn_error(
        self,
        reason: InternalErrorReason,
        *,
        rephraser: Optional[ReplyRephraser] = None,
    ) -> ErrorHandledBy:
        """Answer an engine-handled turn error through the internal error skill.

        The skill speaks the reply for *reason*. When it is not available, the
        packaged reply for *reason* is spoken instead, so the user always hears
        an answer. The model is never called again. *rephraser* is passed only
        when the model is known to work. Once the reply is out, an
        ``InternalErrorHandled`` event records who spoke. A cancelled turn
        records nothing, because the user may not have heard anything.

        Returns:
            Who spoke for the engine.
        """
        turn_context = current_turn_context()
        handled_by = await answer_with_internal_error_skill(
            self._skill_executor,
            turn_context.tracker_handle,
            reason=reason,
            rephraser=rephraser,
        )
        if handled_by is None:
            await self.emit_turn_error_fallback(
                _TURN_ERROR_REPLY_BY_REASON[reason], rephraser=rephraser
            )
            handled_by = ErrorHandledBy.BUILTIN_REPLY
        if not turn_context.is_cancelled:
            turn_context.tracker_handle.apply_events(
                [InternalErrorHandled(reason=reason.value, handled_by=handled_by.value)]
            )
        return handled_by

    async def emit_turn_error_fallback(
        self,
        response_name: str,
        *,
        rephraser: Optional[ReplyRephraser] = None,
    ) -> None:
        """Speak a packaged turn-error response when the error skill is missing.

        Builders override the named templates in ``responses.yml``.
        ``metadata.rephrase`` is ignored unless *rephraser* is given: on the
        hook and model paths the model call cannot be trusted, and on the
        stuck-tool path the model was repeating a tool request. A missing or
        unmatched template speaks the packaged default, never the response
        name and never the exception text. If the turn is already cancelled,
        the utterance is skipped (same drop semantics as
        :meth:`MessageTurnContext.send`).
        """
        ctx = current_turn_context()
        if ctx.is_cancelled:
            structlogger.debug(
                "mantle.orchestrator.turn_error_fallback_skipped_cancelled",
                response_name=response_name,
            )
            return

        resolved = self._resolved_turn_error(response_name)
        await send_turn_error_reply(
            ctx,
            resolved.text,
            response_name=response_name,
            rephrase=resolved.rephrase,
            buttons=resolved.buttons,
            variant_metadata=resolved.variant_metadata,
            custom=resolved.custom,
            rephraser=rephraser,
        )

    async def max_iterations_result(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        llm_client: LLMClient,
    ) -> TurnResult:
        """Stop the turn after the iteration cap and speak a recovery.

        The internal error skill speaks ``utter_iteration_limit``. When the
        builder's variant sets ``metadata.rephrase``, it is rephrased once with
        no tools, and a failed or empty rephrase falls back to the text as
        written. The raw cap message stays on ``TurnResult.error`` and never
        reaches the user or the rephrase prompt.
        """
        ctx = current_turn_context()
        if ctx.is_cancelled:
            return self.cancelled_result(self._max_loop_iterations)

        structlogger.warning(
            "mantle.orchestrator.max_iterations",
            iteration_count=self._max_loop_iterations,
        )

        async def rephrase_reply(
            text: str,
            *,
            response_name: Optional[str],
            buttons: tuple[ResponseButton, ...],
            variant_metadata: Optional[dict[str, Any]],
            custom: Optional[dict[str, Any]],
        ) -> None:
            await self._rephrase.rephrase_and_send(
                text,
                tracker_handle,
                turn,
                llm_client,
                self._max_loop_iterations - 1,
                response_name=response_name,
                buttons=buttons,
                variant_metadata=variant_metadata,
                custom=custom,
            )

        await self.answer_turn_error(
            InternalErrorReason.ITERATION_LIMIT, rephraser=rephrase_reply
        )
        if ctx.is_cancelled:
            return self.cancelled_result(self._max_loop_iterations)
        return self.completed(
            TurnResult(
                error=f"Max iterations ({self._max_loop_iterations}) exceeded",
                iteration_count=self._max_loop_iterations,
            ),
            source=_SOURCE_MAX_ITERATIONS,
        )

    async def hook_error_result(
        self,
        exc: Exception,
        iteration: int,
        *,
        reason: InternalErrorReason,
    ) -> TurnResult:
        """Abort the turn after a fail-closed modify hook crash or timeout.

        Distinct from :meth:`llm_error_result` so operators do not misread a
        guardrail failure as a provider outage. The user hears the reply for
        *reason*. The log carries the exception type only: the hook's message
        can echo what it was redacting.
        """
        structlogger.error(
            "mantle.orchestrator.hook_error",
            error_type=type(exc).__name__,
            stack=traceback_frames(exc),
            iteration=iteration,
            reason=reason.value,
        )
        await self.answer_turn_error(reason)
        return self.completed(
            TurnResult(error=_HOOK_EXECUTION_FAILED, iteration_count=iteration),
            source=_SOURCE_HOOK_ERROR,
        )

    async def llm_error_result(self, exc: Exception, iteration: int) -> TurnResult:
        """Abort the turn after an unexpected main-model call failure.

        The full exception (type + stack) is logged for operators, but
        ``TurnResult.error`` is a stable, provider-agnostic string so raw
        endpoint/model fragments cannot leak downstream. The user hears
        ``utter_model_call_error``.
        """
        structlogger.error(
            "mantle.orchestrator.llm_error",
            error_type=type(exc).__name__,
            stack=traceback_frames(exc),
            iteration=iteration,
            response_name=UTTER_MODEL_CALL_ERROR,
        )
        await self.answer_turn_error(InternalErrorReason.MODEL_CALL_FAILED)
        return self.completed(
            TurnResult(error=_LLM_CALL_FAILED, iteration_count=iteration),
            source=_SOURCE_LLM_ERROR,
        )

    async def skill_retrieval_error_result(
        self, exc: Exception, iteration: int
    ) -> TurnResult:
        """Turn a failed skill search into a completed, leak-free error result.

        The turn fails closed the same way as an LLM outage: no routing call,
        and the user hears ``utter_model_call_error``. The log event,
        completion source, and ``TurnResult.error`` stay distinct so operators
        do not chase the model provider. The log records the exception type
        only: the chained provider error can echo the query, so it is not
        attached.
        """
        structlogger.error(
            "mantle.orchestrator.skill_retrieval_error",
            error_type=type(exc).__name__,
            iteration=iteration,
            response_name=UTTER_MODEL_CALL_ERROR,
        )
        await self.answer_turn_error(InternalErrorReason.MODEL_CALL_FAILED)
        return self.completed(
            TurnResult(
                error="Skill retrieval search failed.",
                iteration_count=iteration,
            ),
            source=_SOURCE_SKILL_RETRIEVAL_ERROR,
        )

    def cancelled_result(self, iteration: int) -> TurnResult:
        """Complete the turn early because it was cancelled (e.g. call teardown).

        Checked at several points in the loop — before the LLM call and before
        dispatching tool calls — and raised from in-flight LLM / tool / skill
        awaits via ``run_cancellable``, so an interrupt stops not just further
        agent responses but also work already underway.
        """
        structlogger.info(
            "mantle.orchestrator.turn_cancelled",
            iteration=iteration,
        )
        return self.completed(
            TurnResult(iteration_count=iteration, cancelled=True),
            source=_SOURCE_CANCELLED,
        )

    def completed_or_cancelled(self, result: TurnResult, *, source: str) -> TurnResult:
        """Complete with *source*, unless the turn was cancelled while emitting.

        Cancellation can land after the LLM returns but before an emit-and-finish
        path returns. ``send`` drops the utterance, so the turn must also report
        the cancelled source rather than a normal success source.
        """
        if current_turn_context().is_cancelled:
            return self.cancelled_result(result.iteration_count)
        return self.completed(result, source=source)

    @staticmethod
    def completed(result: TurnResult, *, source: str) -> TurnResult:
        """Log ``mantle.turn.completed`` and return the result."""
        structlogger.info(
            "mantle.turn.completed",
            iteration_count=result.iteration_count,
            source=source,
            error=result.error,
        )
        return result

    @property
    def _rephrase(self) -> Rephrase:
        """Return the turn's ``Rephrase``, resolved when a result is built."""
        return self._resolve_rephrase()

    def _resolved_turn_error(self, response_name: str) -> ResolvedUtterance:
        """Resolve a turn-error template, or the packaged sentence.

        A missing or unmatched template, and text that is empty, whitespace,
        or only the response name, uses ``TURN_ERROR_DEFAULT_TEXT`` with no
        buttons and no rephrase. A ``custom`` object on the matched variant
        is kept.
        """
        resolved = self._skill_executor.resolve_response_name(
            response_name,
            current_turn_context().tracker_handle,
        )
        text = usable_turn_error_text(resolved.text, response_name)
        if text is None:
            return ResolvedUtterance(
                text=TURN_ERROR_DEFAULT_TEXT,
                custom=resolved.custom,
            )
        return resolved.model_copy(update={"text": text})
