"""Decides whether an active collect step asks, repeats, or advances."""

from __future__ import annotations

from enum import Enum
from typing import (
    TYPE_CHECKING,
    Optional,
)

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
)
from rasa.mantle.orchestration.lifecycle.ask_before_filling import (
    answer_recorded_since_question,
    find_collect_ask_index,
)
from rasa.mantle.orchestration.lifecycle.collect_ask_state import (
    authored_collect_repeats_when_delivered_or_queued,
    collect_position_of,
)
from rasa.mantle.skills.precondition_stack import queued_consumer_skill_ids
from rasa.mantle.skills.skill_utils import (
    correction_rewind_scan_start,
)
from rasa.mantle.skills.steps import (
    CollectStep,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.events import (
    UserUttered,
)

if TYPE_CHECKING:
    from rasa.mantle.orchestration.executor_state import ExecutorTurnState
    from rasa.mantle.orchestration.lifecycle.ask_before_filling import AskBeforeFilling
    from rasa.mantle.orchestration.lifecycle.memory_view import MemoryView
    from rasa.mantle.orchestration.lifecycle.step_lookup import StepLookup


class CollectStepAction(Enum):
    """Decide the next lap of an active collect step.

    ``SKIP_EXISTING_VALUE`` moves past a step that already has a memory value
    and does not ask before filling, so the question is never sent.
    ``ADVANCE_ANSWERED`` moves past a step whose question was sent and whose
    answer was written after that ask. ``ASK`` emits the authored ask.
    ``DEFER`` and ``DEFER_PARKED`` both hand the turn to the model instead of
    asking.

    ``DEFER`` leaves the parked marker in place. The step has no authored
    utterance, or the question was already answered and was not reopened.

    ``DEFER_PARKED`` clears that marker after handing the turn over. The
    conversation was already parked on this collect when the turn began, so
    asking again would drop the user's message. The clear is one-shot: a later
    lap of the same turn can still ask.
    """

    SKIP_EXISTING_VALUE = "skip_existing_value"
    ADVANCE_ANSWERED = "advance_answered"
    ASK = "ask"
    DEFER = "defer"
    DEFER_PARKED = "defer_parked"


class CollectDecisions:
    """Decide whether an active collect step asks, repeats, or advances.

    Sits above :class:`StepLookup` and :class:`MemoryView` to track
    per-turn collect-ask state, deferral after parked-skill returns, and
    re-ask requests.
    """

    def __init__(
        self,
        *,
        turn_state: ExecutorTurnState,
        ask_before_filling: AskBeforeFilling,
        step_lookup: StepLookup,
        memory_view: MemoryView,
    ) -> None:
        self._step_lookup = step_lookup
        self._memory_view = memory_view
        self._turn_state = turn_state
        self._ask_before_filling = ask_before_filling

    def request_collect_reask(self, tracker_handle: TrackerHandle) -> None:
        """Ask the active collect again on the next lap of this turn.

        Called when the user's message was handled as something other than an
        answer and still sits after the question, when a consumer is queued
        under the live resolver (including before the first delivery), and when
        an ordered block entered from this one completes.
        :meth:`_collect_step_action` still decides whether that lap sends the
        ask. Without the request, the parked-ask and answered-but-unrecorded
        deferrals in :meth:`CollectStepHandler.handle_collect` hand the turn back to the
        model, which words the ask itself without the utterance's buttons, or
        invents the value. No-op when the active step is not a collect.
        """
        position = self._step_lookup.collect_step_position(tracker_handle)
        if position is not None:
            self._turn_state.collect_ask.request_reask(position)

    def collect_question_already_asked(self, tracker_handle: TrackerHandle) -> bool:
        """Whether the active collect step still counts as already asked.

        True only while the conversation is still on the collect step it was
        parked on when this turn began (see :meth:`begin_user_turn`). A step
        with no fixed utterance does not scan history: parked at turn start is
        enough. A fixed utterance clears the marker when that ask is missing
        from history, and advancing the step with a value clears it too.
        """
        position = self._step_lookup.collect_step_position(tracker_handle)
        return position is not None and self._turn_state.collect_ask.is_parked_at(
            position
        )

    def engine_repeats_active_collect(self, tracker_handle: TrackerHandle) -> bool:
        """Whether the active collect on this tracker is repeated.

        Looks up that collect and applies
        :func:`authored_collect_repeats_when_delivered_or_queued`, which only
        combines the utterance, the queued consumers, and whether the ask was
        delivered. The prompt and
        :meth:`collect_question_follows_text_reply` both read this. The
        text-reply check then also requires that the ask was not already
        requested and that the field is still open.
        """
        step = self._step_lookup.active_collect_step(tracker_handle)
        frame = tracker_handle.active_frame
        if step is None or not isinstance(frame, OrderedBlockStackFrame):
            return False
        return authored_collect_repeats_when_delivered_or_queued(
            step.utterance,
            queued_consumer_skill_ids(tracker_handle.stack.frames),
            ask_already_delivered=self._ask_before_filling.authored_ask_was_delivered(
                step, frame, tracker_handle
            ),
        )

    def collect_question_follows_text_reply(
        self, tracker_handle: TrackerHandle
    ) -> bool:
        """Whether a text-only model reply must be followed by the collect's ask.

        True when :meth:`engine_repeats_active_collect` is true, the ask has
        not already been requested this turn, and the field is still an open
        question. It is open when it is empty, or when an ``ask_before_filling``
        value was not written after this ask. A prefilled value is not a
        confirmation.
        """
        if not self.engine_repeats_active_collect(tracker_handle):
            return False
        step = self._step_lookup.active_collect_step(tracker_handle)
        frame = tracker_handle.active_frame
        if (
            step is None
            or not isinstance(frame, OrderedBlockStackFrame)
            or self._turn_state.collect_ask.reask_requested(collect_position_of(frame))
        ):
            return False
        memory = tracker_handle.memory
        skill_id, _ = memory.resolve_scope(frame)
        entry = memory.get(skill_id, step.collect)
        if entry is None or entry.value is None:
            return True
        if not step.ask_before_filling:
            return False
        resolved = self._memory_view.resolve_response_name(
            step.utterance, tracker_handle
        )
        return not answer_recorded_since_question(
            tracker_handle,
            memory,
            skill_id,
            step.collect,
            resolved.text,
            response_name=step.utterance,
        )

    def collect_reask_will_be_sent(self, tracker_handle: TrackerHandle) -> bool:
        """Whether the next lap emits the active collect's authored ask.

        Only a requested re-ask can promise one. The step then decides with
        :meth:`_collect_step_action`, the same rules it applies on that lap.
        """
        step = self._step_lookup.active_collect_step(tracker_handle)
        frame = tracker_handle.active_frame
        if (
            step is None
            or step.utterance is None
            or not isinstance(frame, OrderedBlockStackFrame)
            or not self._turn_state.collect_ask.reask_requested(
                collect_position_of(frame)
            )
        ):
            return False
        return (
            self.collect_step_action(step, frame, tracker_handle)
            is CollectStepAction.ASK
        )

    def collect_step_action(
        self,
        step: CollectStep,
        frame: OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> CollectStepAction:
        """Decide what the collect step does on its next lap, without side effects.

        :meth:`CollectStepHandler.handle_collect` applies this decision and the
        queued-consumer note reads it, so the note never promises an ask the step
        will not send.
        """
        memory = tracker_handle.memory
        skill_id, _ = memory.resolve_scope(frame)
        entry = memory.get(skill_id, step.collect)
        memory_value = entry.value if entry is not None else None
        if memory_value is not None and not step.ask_before_filling:
            return CollectStepAction.SKIP_EXISTING_VALUE
        if step.utterance is None:
            return CollectStepAction.DEFER
        resolved = self._memory_view.resolve_response_name(
            step.utterance, tracker_handle
        )
        window = self._ask_before_filling.collect_window(
            tracker_handle,
            frame,
            skill_id=skill_id,
            ask_text=resolved.text,
            response_name=step.utterance,
            step_id=step.id,
        )
        # A step that was never entered has no ask to find. Searching from 0
        # would treat an earlier step's delivery of the same utterance as this
        # step's question.
        ask_scan_start = (
            window.scan_start if window.scan_start is not None else len(window.events)
        )
        if self._collect_question_was_answered(
            tracker_handle,
            resolved.text,
            response_name=step.utterance,
            events_list=window.events,
            ask_index=window.ask_index,
            ask_scan_start=ask_scan_start,
        ):
            if memory_value is not None and answer_recorded_since_question(
                tracker_handle,
                memory,
                skill_id,
                step.collect,
                resolved.text,
                response_name=step.utterance,
                events_list=window.events,
                ask_index=window.ask_index,
                ask_scan_start=ask_scan_start,
            ):
                return CollectStepAction.ADVANCE_ANSWERED
            # Still an open question: the field was cleared after an answer earlier
            # this turn (a paging loop), or this message was handled as something
            # other than an answer (it queued a consumer or a re-ask was requested).
            # A prefilled ``ask_before_filling`` value is not a confirmation, so
            # that step is asked again too. A rejected write that clears the field
            # stays on this path and defers to the model.
            reopened = self._turn_state.collect_ask.needs_fresh_ask(
                collect_position_of(frame)
            )
            if not (reopened and (memory_value is None or step.ask_before_filling)):
                return CollectStepAction.DEFER
        # A rewind leaves the turn parked on the confirm, but that ask was for
        # the previous walk. Deferring here would hand the correction message
        # back to the model instead of asking again.
        rewound_without_new_ask = (
            window.ask_index is None
            and correction_rewind_scan_start(
                window.events,
                skill_id=skill_id,
                not_before=(
                    0
                    if window.activation_index is None
                    else window.activation_index + 1
                ),
            )
            > 0
        )
        if not rewound_without_new_ask and self._parked_collect_deferral_applies(
            frame, tracker_handle
        ):
            return CollectStepAction.DEFER_PARKED
        return CollectStepAction.ASK

    def _parked_collect_deferral_applies(
        self,
        frame: OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> bool:
        """Whether the parked collect hands this turn's message to the LLM.

        A collect step the conversation was **already** parked on when the turn
        began has, by definition, had its turn to speak: the incoming message is
        the user's reaction to it. Re-emitting the question here would end the
        turn via ``phase_response_wait`` and drop that message without the model
        ever seeing it — the failure behind ENG-3023, where a follow-up asked
        during the end-of-conversation CSAT question was answered by silently
        repeating the question.

        The stack position is the reliable signal for "already asked":
        :meth:`_collect_question_was_answered` infers it from the event history,
        which stops matching whenever neither the delivered text nor the
        recorded ``utter_action`` identifies the ask (an ask the model phrased
        itself, a send skipped by cancellation) — and then every follow-up is
        dropped. This runs only once that check has come up empty.

        Two conditions keep the deferral to the case it protects:

        * A user message must exist on the tracker. With no message to drop
          there is nothing to rescue, so a step reached with an empty history
          asks deterministically rather than spending an LLM call.
        * It is one-shot per turn: once the model has had the message, or the
          collect advances with a filled value, a later lap of the loop landing
          back on this step falls through to the deterministic ask.
        """
        position = collect_position_of(frame)
        if not self._turn_state.collect_ask.is_parked_at(position):
            return False
        events = getattr(tracker_handle.tracker, "events", None) or []
        return any(isinstance(event, UserUttered) for event in events)

    @staticmethod
    def _collect_question_was_answered(
        tracker_handle: TrackerHandle,
        ask_text: str,
        *,
        response_name: Optional[str] = None,
        events_list: Optional[list] = None,
        ask_index: Optional[int] = None,
        ask_scan_start: int = 0,
    ) -> bool:
        """True when the collect ask was uttered and the user has replied after it.

        Distinguishes "freshly arrived at a collect step" (ask now, WAIT) from
        "parked on the step since a previous turn" (defer to the LLM instead of
        re-asking in a loop).

        Matching is **not** limited to the latest bot utterance: if the LLM
        answers a follow-up in plain text without ``set_memory``, the last bot
        message is no longer the *ask_text*. Requiring exact last-bot equality
        would re-emit WAIT and skip the LLM — dropping post-completion
        follow-ups (e.g. a concrete task request during ``builtin_completed``).
        Instead, find the most recent matching bot utterance and treat any
        later user utterance as the answer turn.

        A prior ask matches when ``BotUttered.text`` equals *ask_text* (verbatim
        delivery) or when ``BotUttered.metadata[utter_action]`` equals
        *response_name* (rephrased delivery — the tracker stores LLM wording, not
        the canonical template).

        When *events_list* is omitted, tracker history is materialized. When
        *ask_index* is omitted, the most recent matching ``BotUttered`` is
        searched in *events_list* from *ask_scan_start* (``0`` when
        *events_list* was omitted), using the same verbatim or *response_name*
        rules as :func:`find_collect_ask_index`. Callers that scope the search
        (activation-scoped collect steps in
        :meth:`CollectStepHandler.handle_collect`) should pass *ask_scan_start*
        together with a precomputed *ask_index* when available.

        Trackers without an event history (some test fakes) report ``False``.
        """
        if events_list is None:
            events = getattr(tracker_handle.tracker, "events", None)
            if not events:
                return False
            # ``DialogueStateTracker.events`` is a ``deque`` (no slice); materialize.
            events_list = list(events)
        if ask_index is None:
            ask_index = find_collect_ask_index(
                events_list,
                ask_text,
                start_index=ask_scan_start,
                response_name=response_name,
            )
        if ask_index is None:
            return False

        return any(
            isinstance(event, UserUttered) for event in events_list[ask_index + 1 :]
        )
