"""Handle ``cannot_help`` tool calls by declining unsupported requests."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import structlog

from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
    FlowStackFrameType,
)
from rasa.mantle.builtin_skills import (
    BUILTIN_UNSUPPORTED_REQUEST_HANDLER,
    DECLINE_TYPE_ENTRY,
    DECLINE_TYPE_IN_DOMAIN_OUT_OF_SCOPE,
    DECLINE_TYPE_OUT_OF_DOMAIN_OUT_OF_SCOPE,
)
from rasa.mantle.orchestration.custom_tools.payload import (
    format_engine_refusal_as_json,
    format_error_as_json,
)
from rasa.mantle.orchestration.executor_state import ExecutorTurnState
from rasa.mantle.orchestration.lifecycle.collect_ask_state import (
    queued_consumer_decline_note,
)
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.precondition_stack import queued_consumer_skill_ids
from rasa.mantle.skills.skill_utils import (
    entry_id_for_skill_id,
    lifecycle_skill_id_for_frame,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.events import Event, UnsupportedRequestClassified, UserUttered

structlogger = structlog.get_logger()


class CannotHelpHandler:
    """Dispatch ``cannot_help`` calls by activating the decline skill.

    Built once in ``SkillExecutor.__init__`` with keyword-only collaborators.
    It has no back-reference to the executor.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        lifecycle: SkillLifecycle,
        turn_state: ExecutorTurnState,
    ) -> None:
        """Wire the handler to its collaborators."""
        self._skill_catalog = skill_catalog
        self._lifecycle = lifecycle
        self._turn_state = turn_state

    def dispatch(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
    ) -> Optional[str]:
        """Handle a ``cannot_help`` tool call by declining the request.

        Activates the builder-customizable decline skill, interrupting any active
        skill exactly as a digression would. Records the decline type as a system
        item so the decline skill's gate can pick the matching decline, and
        records an ``UnsupportedRequestClassified`` audit event for offline
        evaluation and analytics.

        Returns an error string when the decline skill cannot be activated, a
        hint note when held back for a queued consumer, or ``None`` on success.
        """
        # The decline is already running (e.g. a second cannot_help in the same
        # LLM response). Re-activating would mark the first decline frame
        # INTERRUPT and surface a spurious resume prompt, so treat it as a no-op.
        if (
            lifecycle_skill_id_for_frame(
                self._skill_catalog, tracker_handle.active_frame
            )
            == BUILTIN_UNSUPPORTED_REQUEST_HANDLER
        ):
            return "Already declining the request; no further action needed."

        in_domain = _cannot_help_in_domain(tool_args)
        held_back = self._hold_back_decline_of_queued_consumer(
            tracker_handle, in_domain=in_domain
        )
        if held_back is not None:
            return held_back

        decline_entry_id = entry_id_for_skill_id(
            self._skill_catalog, BUILTIN_UNSUPPORTED_REQUEST_HANDLER
        )
        if decline_entry_id is None:
            return format_engine_refusal_as_json(
                "cannot_help failed: decline skill is not available."
            )

        decline_type = (
            DECLINE_TYPE_IN_DOMAIN_OUT_OF_SCOPE
            if in_domain
            else DECLINE_TYPE_OUT_OF_DOMAIN_OUT_OF_SCOPE
        )

        # Written before activation so that responses the activation queues, and the
        # gate it pushes, see this decline's value rather than an earlier one. A
        # failed activation puts the previous value back: no decline happened, and
        # the item is documented to read as unset before the first one. A system
        # item is outside the decline skill's memory, so an override cannot refuse
        # the write.
        previous_decline_type = tracker_handle.memory.get_system(DECLINE_TYPE_ENTRY)
        tracker_handle.memory.set_system(DECLINE_TYPE_ENTRY, decline_type)

        reason = (
            "in domain but not a supported task"
            if decline_type == DECLINE_TYPE_IN_DOMAIN_OUT_OF_SCOPE
            else "outside the agent's domain"
        )

        frame_type = (
            FlowStackFrameType.INTERRUPT
            if tracker_handle.active_target_id is not None
            else FlowStackFrameType.REGULAR
        )
        activated = self._lifecycle.activate_frame(
            decline_entry_id,
            tracker_handle,
            frame_type=frame_type,
            skill_id=BUILTIN_UNSUPPORTED_REQUEST_HANDLER,
            block_id=self._skill_catalog.ordered_block_id_for_target(decline_entry_id),
        )
        if not activated:
            tracker_handle.memory.set_system(DECLINE_TYPE_ENTRY, previous_decline_type)
            return format_error_as_json(
                "cannot_help failed: decline skill is not available."
            )

        tracker_handle.apply_events(
            [
                UnsupportedRequestClassified(
                    label=decline_type,
                    reason=reason,
                    user_message=_latest_user_message_text(
                        tracker_handle.tracker.events
                    ),
                )
            ]
        )
        return None

    def _hold_back_decline_of_queued_consumer(
        self, tracker_handle: TrackerHandle, *, in_domain: bool
    ) -> Optional[str]:
        """Return a note instead of declining, once per turn, while a collect is open.

        Only an in-domain decline is held back, and only while the active step
        is the collect the queued skill is waiting on. A queued skill is
        in-domain by definition, so an out-of-domain request cannot be about
        it. Once the resolver has moved past that collect, the first decline
        goes through: the prompt no longer tells the model to call
        ``activate``. The model may call ``cannot_help`` again after the note;
        that call declines, so a truly unrelated message still gets its decline.
        """
        queued = queued_consumer_skill_ids(tracker_handle.stack.frames)
        collect_step = self._lifecycle.active_collect_step(tracker_handle)
        if (
            not in_domain
            or self._turn_state.queued_decline_note_seen
            or not queued
            or collect_step is None
        ):
            return None
        self._turn_state.queued_decline_held_back = True
        resolver_skill_id, _ = tracker_handle.memory_scope()
        structlogger.debug(
            "mantle.skill_executor.cannot_help.held_back_for_queued_consumer",
            queued_skill_ids=list(queued),
        )
        return queued_consumer_decline_note(
            queued,
            resolver_skill_id,
            collect_step.collect,
        )


def _cannot_help_in_domain(tool_args: Dict[str, Any]) -> bool:
    """Return the ``in_domain`` flag of a ``cannot_help`` call.

    Coerces defensively: a JSON boolean arrives as a Python bool, but a
    string like "false" must not be truthy-coerced (bool("false") is True).
    """
    raw_in_domain = tool_args.get("in_domain", False)
    return (
        raw_in_domain
        if isinstance(raw_in_domain, bool)
        else str(raw_in_domain).strip().lower() == "true"
    )


def _latest_user_message_text(events: List[Event]) -> str:
    """Return the text of the most recent ``UserUttered`` event, or ``""``."""
    for event in reversed(events):
        if isinstance(event, UserUttered):
            return event.text or ""
    return ""
