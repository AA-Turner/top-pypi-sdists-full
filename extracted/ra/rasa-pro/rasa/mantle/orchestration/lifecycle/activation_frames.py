"""Maps an activation target to the frames it pushes onto the stack."""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Any,
    Dict,
    Optional,
)

import structlog

from rasa.dialogue_understanding.stack.dialogue_stack import DialogueStack
from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
    FlowStackFrameType,
)
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.skills.cancel_events import (
    authored_block_id_for_frame,
    is_skill_level_target,
)
from rasa.mantle.skills.catalog import (
    ResolvedActivationTarget,
    skill_has_prose,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.flows.steps.constants import START_STEP

if TYPE_CHECKING:
    from rasa.mantle.orchestration.lifecycle.step_lookup import StepLookup
    from rasa.mantle.skills.catalog import SkillCatalog

structlogger = structlog.get_logger()

# Key under ``SkillActivated.metadata`` carrying the timestamp of the user
# message that triggered the activation. The Inspector resolves the message
# text by matching this timestamp against the ``UserUttered`` on the tracker,
# so no message text (and thus no PII) is stamped on the event. Long term this
# will be replaced by a stable event id.
TRIGGERING_USER_MESSAGE_TIMESTAMP_METADATA_KEY = "triggering_user_message_timestamp"


class ActivationFrames:
    """Translate activation targets into stack frames and activation metadata.

    Sits above :class:`StepLookup` to resolve skill/block ids, classify
    entry shapes (prose-only, guided, blocks-only), stamp triggering-turn
    metadata, and push Mantle stack frames.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        step_lookup: StepLookup,
    ) -> None:
        self._step_lookup = step_lookup
        self._skill_catalog = skill_catalog

    def skill_activation_metadata(
        self, tracker_handle: TrackerHandle
    ) -> Optional[Dict[str, Any]]:
        """Return ``SkillActivated`` metadata stamped with the trigger timestamp.

        Stamps the turn's current user message *timestamp* under
        :data:`TRIGGERING_USER_MESSAGE_TIMESTAMP_METADATA_KEY`. Only the
        timestamp is recorded, never the message text: the text would duplicate
        PII that ``UserUttered`` scrubbing cannot reach on this event. The
        Inspector resolves the text by matching the timestamp against the
        ``UserUttered`` on the tracker (a stable event id will replace this
        later). Returns ``None`` when no user message is available so the event
        carries no empty metadata.
        """
        triggering_timestamp = tracker_handle.current_user_message_timestamp
        if triggering_timestamp is None:
            return None
        return {TRIGGERING_USER_MESSAGE_TIMESTAMP_METADATA_KEY: triggering_timestamp}

    def resolve_activation_ids(
        self,
        *,
        target_id: str,
        target: ResolvedActivationTarget,
        skill_id: Optional[str],
        block_id: Optional[str],
    ) -> tuple[Optional[str], Optional[str], str]:
        """Resolve skill id, block id, and first step for an activation push.

        Matches public ``activate``: omit *block_id* → the catalog entry
        activation target, else infer a skill-level ``{skill}__{block}`` suffix
        so guided defaults/tests without ordered blocks in ``body`` still get a
        Mantle block id.
        """
        first_step = target.steps[0].id if target.steps else START_STEP
        activated_skill_id = skill_id
        if activated_skill_id is None:
            owning_skill = self._skill_catalog.owning_skill_for_target_id(target_id)
            activated_skill_id = owning_skill.id if owning_skill else None

        resolved_block_id = block_id
        if resolved_block_id is None:
            resolved_block_id = self._skill_catalog.ordered_block_id_for_target(
                target_id
            )
        if (
            resolved_block_id is None
            and activated_skill_id is not None
            and self.is_skill_level_target(target_id, activated_skill_id)
        ):
            prefix = f"{activated_skill_id}__"
            if target_id.startswith(prefix):
                inferred = target_id[len(prefix) :]
                if inferred:
                    resolved_block_id = inferred

        return activated_skill_id, resolved_block_id, first_step

    def push_mantle_activation_frames(
        self,
        *,
        new_stack: DialogueStack,
        target_id: str,
        activated_skill_id: Optional[str],
        block_id: Optional[str],
        first_step: str,
        frame_type: FlowStackFrameType,
        new_frame_type: FlowStackFrameType,
        mantle_skill_frame_type: MantleStackFrameType | None = None,
    ) -> bool:
        """Push skill and/or ordered-block frames for a Mantle activation.

        Block-onto-live-same-skill wins over guided when both match (a same-skill
        block onto live prose) — otherwise a second skill frame would be
        pushed. Returns ``False`` when no Mantle frame applies or required ids
        are missing (caller discards *new_stack* without applying events).
        """
        skill_frame_type = (
            mantle_skill_frame_type
            if mantle_skill_frame_type is not None
            else (
                MantleStackFrameType.CALL
                if new_frame_type == FlowStackFrameType.CALL
                else MantleStackFrameType.REGULAR
            )
        )
        existing = self._is_block_onto_live_same_skill(
            new_stack=new_stack,
            activated_skill_id=activated_skill_id,
            block_id=block_id,
            new_frame_type=new_frame_type,
        )
        guided = self._is_guided_skill_plus_block_entry(
            target_id=target_id,
            activated_skill_id=activated_skill_id,
            block_id=block_id,
            frame_type=frame_type,
            new_frame_type=new_frame_type,
        )
        prose = self._is_prose_only_entry(
            target_id=target_id,
            activated_skill_id=activated_skill_id,
            block_id=block_id,
            frame_type=frame_type,
            new_frame_type=new_frame_type,
        )
        push_block = existing or guided
        push_skill = (guided or prose) and not existing
        if not push_skill and not push_block:
            structlogger.warning(
                "mantle.skill_executor.activate.no_mantle_frame",
                target_id=target_id,
                skill_id=activated_skill_id,
                block_id=block_id,
            )
            return False
        if push_skill:
            if activated_skill_id is None:
                return False
            previous_frame_type = (
                MantleStackFrameType.CALL
                if mantle_skill_frame_type == MantleStackFrameType.PENDING
                and new_frame_type == FlowStackFrameType.CALL
                else None
            )
            new_stack.push(
                SkillStackFrame(
                    skill_id=activated_skill_id,
                    frame_type=skill_frame_type,
                    previous_frame_type=previous_frame_type,
                )
            )
        if push_block:
            if activated_skill_id is None or block_id is None:
                return False
            previous_frame_type = None
            if (
                mantle_skill_frame_type == MantleStackFrameType.PENDING
                and new_frame_type == FlowStackFrameType.CALL
            ):
                previous_frame_type = (
                    MantleStackFrameType.REGULAR
                    if push_skill
                    else MantleStackFrameType.CALL
                )
            new_stack.push(
                OrderedBlockStackFrame(
                    skill_id=activated_skill_id,
                    block_id=block_id,
                    step_id=first_step,
                    frame_type=(
                        MantleStackFrameType.REGULAR
                        if push_skill and skill_frame_type == MantleStackFrameType.CALL
                        else skill_frame_type
                    ),
                    previous_frame_type=previous_frame_type,
                )
            )
        return True

    def is_new_skill_entry(
        self,
        *,
        frame_type: FlowStackFrameType,
        activated_skill_id: str,
        parent_skill_id: str,
    ) -> bool:
        """Return whether this activate is entry into a different skill.

        Same-skill pushes (ordered blocks, inline sub_blocks, same-skill ``CALL``)
        and inline-reference parks are not new skill entries. Callers use this
        to gate ``SkillActivated`` and ``on: activate`` utter triggers.
        """
        if frame_type == FlowStackFrameType.INLINE_REFERENCE:
            return False
        return parent_skill_id != activated_skill_id

    def authored_block_id(
        self, frame: SkillStackFrame | OrderedBlockStackFrame
    ) -> Optional[str]:
        """Return the authored ordered-block ID for *frame*, if it is a block."""
        return authored_block_id_for_frame(self._skill_catalog, frame)

    def is_skill_level_target(self, target_id: str, skill_id: Optional[str]) -> bool:
        """Return whether *target_id* is leaving or representing the skill itself.

        See :func:`~rasa.mantle.skills.cancel_events.is_skill_level_target`.
        """
        return is_skill_level_target(self._skill_catalog, target_id, skill_id)

    def should_emit_skill_completed(
        self, completed_target_id: str, skill_id: Optional[str]
    ) -> bool:
        """Return whether this completion is leaving the skill, not a block.

        Ordered-block and other internal (non-routable) frames emit
        ``OrderedBlockCompleted`` only. Skill-level completion also emits
        ``SkillCompleted``.
        """
        return self.is_skill_level_target(completed_target_id, skill_id)

    def _is_guided_skill_plus_block_entry(
        self,
        *,
        target_id: str,
        activated_skill_id: Optional[str],
        block_id: Optional[str],
        frame_type: FlowStackFrameType,
        new_frame_type: FlowStackFrameType,
    ) -> bool:
        """Return whether this activation pushes a blocks-only skill and block.

        Regular starts, digressions, and ``call:`` into a blocks-only skill
        push ``SkillStackFrame`` then an ``OrderedBlockStackFrame``. A start
        by skill id uses the entry block. A ``call:`` or tool handoff that
        names another routable block of that skill starts there. An internal
        block does not. On ``call:`` the
        skill frame is ``call`` and the block stays ``regular``. Same-skill
        prose already on the stack uses
        :meth:`_is_block_onto_live_same_skill` (existing wins at the
        push site so a second skill frame is not pushed).
        """
        return (
            activated_skill_id is not None
            and block_id is not None
            and frame_type
            in (
                FlowStackFrameType.REGULAR,
                FlowStackFrameType.INTERRUPT,
            )
            and new_frame_type in (FlowStackFrameType.REGULAR, FlowStackFrameType.CALL)
            and (
                self.is_skill_level_target(target_id, activated_skill_id)
                or self._is_routable_blocks_only_block(target_id, activated_skill_id)
            )
        )

    def _is_routable_blocks_only_block(self, target_id: str, skill_id: str) -> bool:
        """Return whether *target_id* is a routable block of a blocks-only skill.

        A tool handoff or ``call:`` may name a block that is not the entry.
        An internal block stays closed until that skill is already on the
        stack. A block of a skill with prose does not start the skill by
        itself.
        """
        skill = self._skill_catalog.skill_by_id(skill_id)
        if skill is None or skill_has_prose(skill):
            return False
        target = self._skill_catalog.resolve_activation_target(target_id)
        if target is None or not target.routable:
            return False
        return self._skill_catalog.ordered_block_id_for_target(target_id) is not None

    def _is_block_onto_live_same_skill(
        self,
        *,
        new_stack: DialogueStack,
        activated_skill_id: Optional[str],
        block_id: Optional[str],
        new_frame_type: FlowStackFrameType,
    ) -> bool:
        """Return whether to push only an ordered-block frame onto a live same skill.

        The existing skill or block frame is left as-is — this is not a
        same-skill block park. ``call:`` into a same-skill routable block
        pushes the block as ``call``.
        """
        if activated_skill_id is None or block_id is None:
            return False
        if new_frame_type not in (
            FlowStackFrameType.REGULAR,
            FlowStackFrameType.CALL,
        ):
            return False
        top = new_stack.top()
        if not isinstance(top, (SkillStackFrame, OrderedBlockStackFrame)):
            return False
        if top.skill_id != activated_skill_id:
            return False
        if isinstance(top, SkillStackFrame):
            return top.frame_type in (
                MantleStackFrameType.REGULAR,
                MantleStackFrameType.CALL,
            )
        if new_frame_type == FlowStackFrameType.CALL:
            return top.frame_type in (
                MantleStackFrameType.REGULAR,
                MantleStackFrameType.CALL,
            )
        return top.frame_type in (
            MantleStackFrameType.REGULAR,
            MantleStackFrameType.INLINE_REFERENCE,
        )

    def _is_prose_only_entry(
        self,
        *,
        target_id: str,
        activated_skill_id: Optional[str],
        block_id: Optional[str],
        frame_type: FlowStackFrameType,
        new_frame_type: FlowStackFrameType,
    ) -> bool:
        """Return whether this activation is hybrid/standalone prose only.

        Prose compiled targets use the skill id as the target id (not an ordered
        block address). ``call:`` into prose uses the same skill frame with
        type ``call``. A blocks-only entry block uses
        :meth:`_is_guided_skill_plus_block_entry`.
        """
        if (
            activated_skill_id is None
            or block_id is not None
            or frame_type
            not in (FlowStackFrameType.REGULAR, FlowStackFrameType.INTERRUPT)
            or new_frame_type
            not in (FlowStackFrameType.REGULAR, FlowStackFrameType.CALL)
            or target_id != activated_skill_id
            or self._skill_catalog.ordered_block_id_for_target(target_id) is not None
        ):
            return False
        return self._step_lookup.resolve_activation_target(target_id) is not None
