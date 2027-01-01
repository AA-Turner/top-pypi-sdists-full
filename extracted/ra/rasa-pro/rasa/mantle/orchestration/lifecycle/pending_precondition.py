"""Holds skills that wait on a precondition resolver and settles them."""

from __future__ import annotations

from enum import Enum
from typing import (
    TYPE_CHECKING,
    Any,
    Dict,
    List,
    Optional,
)

import structlog
from pydantic import BaseModel, ConfigDict

from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
    FlowStackFrameType,
)
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.config.preconditions import (
    PRECONDITION_UNMET_RESPONSE,
    PreconditionBinding,
    precondition_satisfied,
)
from rasa.mantle.content.responses import (
    copy_custom_object,
)
from rasa.mantle.orchestration.lifecycle.collect_ask_state import (
    waiting_consumer_note,
)
from rasa.mantle.orchestration.lifecycle.pending_hold import (
    dropped_waiting_skill_note,
)
from rasa.mantle.skills.catalog import (
    entry_target_id_for_skill,
)
from rasa.mantle.skills.precondition_stack import (
    drop_skill_frames,
    drop_top_pending_consumer,
    promote_pending_consumer_frames,
    queued_consumer_skill_ids,
    split_live_resolver_family,
    top_live_skill_frame,
)
from rasa.mantle.skills.skill import (
    Skill,
)
from rasa.mantle.skills.skill_utils import (
    owning_skill_id_for_frame,
)
from rasa.mantle.skills.stack_frame_helpers import (
    target_id_for_frame,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.turn_context.response_metadata import UTTER_ACTION_METADATA_KEY
from rasa.shared.core.events import (
    BotUttered,
    Event,
    OrderedBlockEntered,
    SkillActivated,
)

if TYPE_CHECKING:
    from rasa.mantle.orchestration.executor_state import ExecutorTurnState
    from rasa.mantle.orchestration.lifecycle.activation import Activation
    from rasa.mantle.orchestration.lifecycle.activation_frames import ActivationFrames
    from rasa.mantle.orchestration.lifecycle.collect_decisions import CollectDecisions
    from rasa.mantle.orchestration.lifecycle.memory_view import MemoryView
    from rasa.mantle.orchestration.lifecycle.pending_hold import PendingHold
    from rasa.mantle.orchestration.lifecycle.step_lookup import StepLookup
    from rasa.mantle.orchestration.verbatim_triggers import VerbatimTriggerEvaluator
    from rasa.mantle.skills.catalog import SkillCatalog

structlogger = structlog.get_logger()


class PendingSettlement(Enum):
    """How a pending consumer whose precondition is met left the top of the stack.

    ``PROMOTED`` means it now runs. ``DROPPED`` means it went off while its
    resolver ran, so the next waiting consumer under it still has to be settled.
    """

    PROMOTED = "promoted"
    DROPPED = "dropped"


class PendingTopSkill(BaseModel):
    """A pending skill on top of the stack, with the binding it waits on."""

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    skill: Skill
    frame: SkillStackFrame | OrderedBlockStackFrame
    binding: PreconditionBinding


class PendingPrecondition:
    """Gate skill activation behind precondition resolvers and settle them.

    Sits above :class:`StepLookup`, :class:`MemoryView`,
    :class:`CollectDecisions`, :class:`ActivationFrames`, and
    :class:`Activation`. Holds consumers on the stack while a resolver
    runs, then promotes, abandons, or re-asks once the resolver finishes.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        turn_state: ExecutorTurnState,
        verbatim_trigger_evaluator: VerbatimTriggerEvaluator,
        pending_hold: PendingHold,
        step_lookup: StepLookup,
        memory_view: MemoryView,
        collect_decisions: CollectDecisions,
        activation_frames: ActivationFrames,
        activation: Activation,
    ) -> None:
        self._step_lookup = step_lookup
        self._memory_view = memory_view
        self._collect_decisions = collect_decisions
        self._activation_frames = activation_frames
        self._activation = activation
        self._skill_catalog = skill_catalog
        self._turn_state = turn_state
        self._verbatim_trigger_evaluator = verbatim_trigger_evaluator
        self._pending_hold = pending_hold

    def take_pending_hold_note(self) -> Optional[str]:
        """Return and clear notes queued on the hold during this turn."""
        return self._pending_hold.take_notes()

    def activate_with_preconditions(
        self,
        target_id: str,
        tracker_handle: TrackerHandle,
        memory_values: Dict[str, Any],
        *,
        frame_type: FlowStackFrameType = FlowStackFrameType.REGULAR,
        new_frame_type: FlowStackFrameType = FlowStackFrameType.REGULAR,
        skill_id: Optional[str] = None,
        block_id: Optional[str] = None,
        reset_memory: bool = True,
    ) -> bool:
        """Activate *target_id*, or pending and its resolver.

        A precondition starts the pending frame and resolver instead of the
        target.
        """
        owning_skill = self._skill_catalog.owning_skill_for_target_id(target_id)
        if owning_skill is None:
            return self._activation.activate_frame(
                target_id,
                tracker_handle,
                frame_type=frame_type,
                new_frame_type=new_frame_type,
                skill_id=skill_id,
                block_id=block_id,
                reset_memory=reset_memory,
            )

        binding = self._activation.precondition_binding_for_skill(owning_skill)
        if binding is None:
            return self._activation.activate_frame(
                target_id,
                tracker_handle,
                frame_type=frame_type,
                new_frame_type=new_frame_type,
                skill_id=skill_id,
                block_id=block_id,
                reset_memory=reset_memory,
            )

        if precondition_satisfied(binding, memory_values):
            return self._activation.activate_frame(
                target_id,
                tracker_handle,
                frame_type=frame_type,
                new_frame_type=new_frame_type,
                skill_id=skill_id,
                block_id=block_id,
                reset_memory=reset_memory,
            )

        # Reset at park, not at promotion. Values stated with the start stay
        # on the pending frame and are written only after this skill is active.
        if reset_memory:
            self._activation.reset_skill_memory_for_new_run(
                target_id, tracker_handle, skill_id=skill_id or owning_skill.id
            )

        # If the resolver is already the live skill, park the consumer under
        # that run. A second resolver would interrupt the first, reset its
        # memory, and later offer continue_interrupted for work already done.
        if self.park_pending_under_live_resolver(
            target_id,
            tracker_handle,
            resolver_skill_id=binding.resolve_with,
            new_frame_type=new_frame_type,
            skill_id=skill_id or owning_skill.id,
            block_id=block_id,
        ):
            return True

        if not self.push_pending_target(
            target_id,
            tracker_handle,
            frame_type=frame_type,
            new_frame_type=new_frame_type,
            skill_id=skill_id or owning_skill.id,
            block_id=block_id,
        ):
            return False

        return self._start_precondition_resolver(binding, tracker_handle)

    def push_pending_target(
        self,
        target_id: str,
        tracker_handle: TrackerHandle,
        *,
        frame_type: FlowStackFrameType = FlowStackFrameType.REGULAR,
        new_frame_type: FlowStackFrameType = FlowStackFrameType.REGULAR,
        skill_id: Optional[str] = None,
        block_id: Optional[str] = None,
    ) -> bool:
        """Push a precondition consumer frame without activation side effects."""
        return self._activation.activate_frame(
            target_id,
            tracker_handle,
            frame_type=frame_type,
            new_frame_type=new_frame_type,
            skill_id=skill_id,
            block_id=block_id,
            reset_memory=False,
            defer_activation_side_effects=True,
            mantle_push_frame_type=MantleStackFrameType.PENDING,
        )

    def park_pending_under_live_resolver(
        self,
        target_id: str,
        tracker_handle: TrackerHandle,
        *,
        resolver_skill_id: str,
        new_frame_type: FlowStackFrameType,
        skill_id: str,
        block_id: Optional[str],
    ) -> bool:
        """Park a pending consumer under an already-running resolver.

        Returns ``True`` when the live top skill *is* the resolver and the
        pending consumer was inserted beneath it. Returns ``False`` when the
        resolver is not live so the caller should start a new resolver run.
        """
        original_frames = list(tracker_handle.stack.frames)
        below, family = split_live_resolver_family(original_frames, resolver_skill_id)
        if not family:
            return False

        peeled = tracker_handle.stack.copy()
        peeled.frames = below
        tracker_handle.apply_events(tracker_handle.create_stack_update_events(peeled))

        if not self.push_pending_target(
            target_id,
            tracker_handle,
            frame_type=FlowStackFrameType.REGULAR,
            new_frame_type=new_frame_type,
            skill_id=skill_id,
            block_id=block_id,
        ):
            restored = tracker_handle.stack.copy()
            restored.frames = original_frames
            tracker_handle.apply_events(
                tracker_handle.create_stack_update_events(restored)
            )
            return False

        restored = tracker_handle.stack.copy()
        for frame in family:
            restored.push(frame)
        tracker_handle.apply_events(tracker_handle.create_stack_update_events(restored))
        structlogger.debug(
            "mantle.skill_executor.precondition.reuse_active_resolver",
            resolver_skill_id=resolver_skill_id,
            consumer_target_id=target_id,
        )
        # The message that asked for the consumer did not answer the
        # resolver's open question, so that question is still pending.
        self._collect_decisions.request_collect_reask(tracker_handle)
        self._turn_state.parked_consumer_note = self._waiting_consumer_note(
            skill_id, resolver_skill_id, tracker_handle
        )
        return True

    def clear_parked_consumer_note(self) -> None:
        """Drop a parked-consumer note before a new park writes its own."""
        self._turn_state.parked_consumer_note = None

    def take_parked_consumer_note(self) -> Optional[str]:
        """Return and clear the note left by the last park under a live resolver."""
        note, self._turn_state.parked_consumer_note = (
            self._turn_state.parked_consumer_note,
            None,
        )
        return note

    def reask_for_pending_consumer(
        self, target_id: str, tracker_handle: TrackerHandle
    ) -> Optional[str]:
        """Handle ``activate`` for a consumer already queued under its resolver.

        The user asked for the queued skill again instead of answering the
        resolver's question. Ask that question again and return the queued
        note. Without this, the call falls through to the "already on the
        stack" no-op and the question is not repeated.

        Returns:
            The queued note, or ``None`` when *target_id* is not a pending
            consumer with a precondition binding.
        """
        owning_skill = self._skill_catalog.owning_skill_for_target_id(target_id)
        if owning_skill is None:
            return None
        if owning_skill.id not in queued_consumer_skill_ids(
            tracker_handle.stack.frames
        ):
            return None
        binding = self._activation.precondition_binding_for_skill(owning_skill)
        if binding is None:
            return None
        structlogger.debug(
            "mantle.skill_executor.precondition.reask_for_pending_consumer",
            resolver_skill_id=binding.resolve_with,
            consumer_target_id=target_id,
        )
        self._collect_decisions.request_collect_reask(tracker_handle)
        return self._waiting_consumer_note(
            owning_skill.id, binding.resolve_with, tracker_handle
        )

    def settle_ready_pending_consumer(
        self, tracker_handle: TrackerHandle
    ) -> PendingSettlement | None:
        """Promote a pending skill on top whose precondition is already met.

        A pending consumer that went off while its resolver ran is dropped
        instead. ``None`` means nothing was ready.
        """
        found = self._pending_consumer_on_top(tracker_handle)
        if found is None:
            return None
        memory_values = self._memory_view.current_memory_values(tracker_handle)
        if not precondition_satisfied(found.binding, memory_values):
            return None
        if self.is_skill_off_this_session(found.skill, memory_values):
            self._drop_pending_consumer(found.skill, tracker_handle)
            return PendingSettlement.DROPPED
        self._promote_pending_precondition(found.skill, found.frame, tracker_handle)
        return PendingSettlement.PROMOTED

    def try_finish_precondition_resolution(
        self,
        popped: OrderedBlockStackFrame | SkillStackFrame,
        tracker_handle: TrackerHandle,
    ) -> bool:
        """Promote or abandon every waiting consumer that reached the top."""
        handled = False
        while True:
            settled = self.settle_ready_pending_consumer(tracker_handle)
            if settled is PendingSettlement.PROMOTED:
                return True
            if settled is PendingSettlement.DROPPED:
                handled = True
                continue
            found = self._pending_consumer_on_top(tracker_handle)
            if found is None:
                return handled
            completed_skill_id = owning_skill_id_for_frame(self._skill_catalog, popped)
            if completed_skill_id != found.binding.resolve_with:
                # Only after an abandon in this pass: otherwise the pending
                # frame was already on top and its resolver is running above.
                if handled and not self._start_precondition_resolver(
                    found.binding, tracker_handle
                ):
                    self._pending_hold.queue_note(
                        dropped_waiting_skill_note((found.skill.id,))
                    )
                return handled
            self._abandon_pending_precondition(
                found.skill, found.binding, tracker_handle
            )
            self._pending_hold.queue_note(dropped_waiting_skill_note((found.skill.id,)))
            handled = True

    def is_skill_off_this_session(
        self, skill: Optional[Skill], memory_values: Dict[str, Any]
    ) -> bool:
        """Return whether *skill* is ``unavailable: true`` or off in this session.

        A write-once field can turn a skill off after a flow was already
        heading for it, so ``call:``, ``link:`` and precondition resolvers
        check again at the moment they would start it.
        """
        return skill is not None and self._skill_catalog.is_skill_unavailable(
            skill, memory_values
        )

    def _waiting_consumer_note(
        self,
        consumer_skill_id: str,
        resolver_skill_id: str,
        tracker_handle: TrackerHandle,
    ) -> str:
        """Return the queued note naming the resolver's open collect field, if any.

        The note claims the question was asked again only when the next lap
        will send that authored ask. A collect with no utterance, or one whose
        field was already written after the ask, leaves the question to the
        model.
        """
        collect_step = self._step_lookup.active_collect_step(tracker_handle)
        return waiting_consumer_note(
            consumer_skill_id,
            resolver_skill_id,
            collect_step.collect if collect_step is not None else None,
            question_repeated=self._collect_decisions.collect_reask_will_be_sent(
                tracker_handle
            ),
        )

    def _pop_pending_target(self, tracker_handle: TrackerHandle) -> None:
        """Remove a pending consumer frame after a failed resolver push."""
        remaining = drop_top_pending_consumer(tracker_handle.stack.frames)
        if remaining is None:
            return
        new_stack = tracker_handle.stack.copy()
        new_stack.frames = remaining
        tracker_handle.apply_events(
            tracker_handle.create_stack_update_events(new_stack)
        )

    def _pending_consumer_on_top(
        self, tracker_handle: TrackerHandle
    ) -> PendingTopSkill | None:
        """Return the top pending consumer, its skill, and binding, if any."""
        if tracker_handle.stack.is_empty():
            return None
        pending_frame = tracker_handle.stack.top()
        if not isinstance(pending_frame, (SkillStackFrame, OrderedBlockStackFrame)):
            return None
        if pending_frame.frame_type != MantleStackFrameType.PENDING:
            return None
        consumer_skill = self._skill_catalog.skill_by_id(pending_frame.skill_id)
        if consumer_skill is None or not consumer_skill.precondition:
            return None
        binding = self._activation.precondition_binding_for_skill(consumer_skill)
        if binding is None:
            return None
        return PendingTopSkill(
            skill=consumer_skill, frame=pending_frame, binding=binding
        )

    def _drop_pending_consumer(
        self, consumer_skill: Skill, tracker_handle: TrackerHandle
    ) -> None:
        """Drop a pending consumer that became unavailable while it waited.

        The resolver may have set the write-once field that turns the consumer
        off, so starting it now would bypass the condition.
        """
        structlogger.info(
            "mantle.skill_executor.precondition.pending_consumer_unavailable",
            skill_id=consumer_skill.id,
        )
        new_stack = tracker_handle.stack.copy()
        new_stack.frames = drop_skill_frames(new_stack.frames, consumer_skill.id)
        tracker_handle.apply_events(
            tracker_handle.create_stack_update_events(new_stack)
        )
        self._pending_hold.queue_note(dropped_waiting_skill_note((consumer_skill.id,)))

    def _promote_pending_precondition(
        self,
        consumer_skill: Skill,
        pending_frame: SkillStackFrame | OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> None:
        """Turn a pending consumer frame into an active skill run.

        Memory is not reset here. The run's reset happened when the consumer
        was parked. Values stated with the start stay on the frame until
        :meth:`PendingHold.apply_promoted` writes them, once this skill is active.
        """
        target_id = target_id_for_frame(pending_frame) or consumer_skill.id
        new_stack = tracker_handle.stack.copy()
        new_stack.frames = promote_pending_consumer_frames(
            new_stack.frames, consumer_skill.id
        )

        events: List[Event] = [
            SkillActivated(
                skill_id=consumer_skill.id,
                metadata=self._activation_frames.skill_activation_metadata(
                    tracker_handle
                ),
            ),
        ]
        block_id = self._skill_catalog.ordered_block_id_for_target(target_id)
        if block_id is not None:
            events.append(
                OrderedBlockEntered(skill_id=consumer_skill.id, block_id=block_id)
            )
        events.extend(tracker_handle.create_stack_update_events(new_stack))
        tracker_handle.apply_events(events)
        self._verbatim_trigger_evaluator.queue_activate_triggers(
            consumer_skill.id, tracker_handle
        )
        # Triggers for values already in memory, such as a project fact the
        # resolver stored. With held stated fields, PendingHold.apply_promoted
        # judges triggers after writing them; evaluating now would fire a
        # schema default before they replace it.
        hold_frame = top_live_skill_frame(tracker_handle.stack.frames)
        if not getattr(hold_frame, "stated_fields", None):
            self._verbatim_trigger_evaluator.evaluate_when_triggers(
                consumer_skill.id,
                consumer_skill.id,
                tracker_handle,
            )

    def _abandon_pending_precondition(
        self,
        consumer_skill: Skill,
        binding: PreconditionBinding,
        tracker_handle: TrackerHandle,
    ) -> None:
        """Drop a pending consumer after the resolver did not satisfy the gate."""
        new_stack = tracker_handle.stack.copy()
        new_stack.frames = drop_skill_frames(new_stack.frames, consumer_skill.id)
        events: List[Event] = list(tracker_handle.create_stack_update_events(new_stack))
        if binding.unmet_utterance:
            resolved = self._memory_view.resolve_response_name(
                PRECONDITION_UNMET_RESPONSE, tracker_handle
            )
            data: dict[str, object] = {}
            if resolved.custom is not None:
                data["custom"] = copy_custom_object(resolved.custom)
            events.append(
                BotUttered(
                    text=resolved.text,
                    data=data,
                    metadata={
                        UTTER_ACTION_METADATA_KEY: PRECONDITION_UNMET_RESPONSE,
                    },
                )
            )
        tracker_handle.apply_events(events)
        if binding.unmet_utterance:
            _notify_agent_message_appended()

    def _start_precondition_resolver(
        self,
        binding: PreconditionBinding,
        tracker_handle: TrackerHandle,
    ) -> bool:
        """Start the skill that resolves *binding*, above the pending frame."""
        resolver_skill = self._skill_catalog.skill_by_id(binding.resolve_with)
        if resolver_skill is None:
            structlogger.error(
                "mantle.skill_executor.precondition.missing_resolver",
                resolver_skill_id=binding.resolve_with,
            )
            self._pop_pending_target(tracker_handle)
            return False
        if self.is_skill_off_this_session(
            resolver_skill, self._memory_view.current_memory_values(tracker_handle)
        ):
            structlogger.warning(
                "mantle.skill_executor.precondition.resolver_unavailable",
                resolver_skill_id=binding.resolve_with,
            )
            self._pop_pending_target(tracker_handle)
            return False
        resolver_target_id = entry_target_id_for_skill(resolver_skill)
        if resolver_target_id is None:
            structlogger.error(
                "mantle.skill_executor.precondition.resolver_no_entry",
                resolver_skill_id=binding.resolve_with,
            )
            self._pop_pending_target(tracker_handle)
            return False
        if not self._activation.activate_frame(
            resolver_target_id,
            tracker_handle,
            frame_type=FlowStackFrameType.REGULAR,
            new_frame_type=FlowStackFrameType.CALL,
            skill_id=resolver_skill.id,
            block_id=self._skill_catalog.ordered_block_id_for_target(
                resolver_target_id
            ),
            reset_memory=True,
        ):
            self._pop_pending_target(tracker_handle)
            return False
        return True


def _notify_agent_message_appended() -> None:
    """Tell the ambient turn about an agent message appended outside ``send``."""
    from rasa.mantle.turn_context import current_turn_context

    try:
        turn_context = current_turn_context()
    except LookupError:
        return
    turn_context.record_agent_message_appended()
