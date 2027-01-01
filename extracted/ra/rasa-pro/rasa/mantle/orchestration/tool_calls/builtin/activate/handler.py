"""Handle ``activate`` tool calls and ``ActivateSkill`` tool instructions."""

from __future__ import annotations

from typing import Any, Dict

import structlog

from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
    FlowStackFrameType,
)
from rasa.mantle.orchestration.custom_tools.payload import (
    format_engine_refusal_as_json,
)
from rasa.mantle.orchestration.dispatch_result import (
    DispatchResult,
    dispatch_error,
    dispatch_hint,
    dispatch_success,
    merge_dispatch_results,
)
from rasa.mantle.orchestration.lifecycle.ask_before_filling import AskBeforeFilling
from rasa.mantle.orchestration.lifecycle.pending_hold import PendingHold
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.lifecycle.stated_fields import (
    StatedFieldsWriter,
    coerce_stated_fields,
    stated_memory_bag,
)
from rasa.mantle.orchestration.tool_calls.builtin.activate.dispatch_notes import (
    has_stated_fields,
    not_saved_after_search,
    note_as_dispatch,
)
from rasa.mantle.orchestration.tool_calls.builtin.activate.start import ActivateStarter
from rasa.mantle.orchestration.tool_calls.builtin.activate.validation import (
    activate_args_starting_the_skill,
    activate_skill_target_id,
    continue_running_skill,
    is_target_frame_below_top,
    is_target_on_stack,
    promotes_stacked_same_skill_target,
    refuse_activate_of_enter_target,
    validate_activate_args,
)
from rasa.mantle.orchestration.tool_calls.builtin.set_memory.dispatcher import (
    SetMemoryDispatcher,
)
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.tools.result import ActivateSkill

structlogger = structlog.get_logger()


class ActivateHandler:
    """Dispatch ``activate`` calls and the skill starts they request.

    Built once in ``SkillExecutor.__init__`` with keyword-only collaborators.
    It has no back-reference to the executor.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        lifecycle: SkillLifecycle,
        ask_before_filling: AskBeforeFilling,
        pending_hold: PendingHold,
        stated_fields: StatedFieldsWriter,
        set_memory: SetMemoryDispatcher,
    ) -> None:
        """Wire the handler to its collaborators.

        Stated values on the running skill are written through *set_memory*.
        """
        self._skill_catalog = skill_catalog
        self._lifecycle = lifecycle
        self._ask_before_filling = ask_before_filling
        self._set_memory = set_memory
        self._starter = ActivateStarter(
            skill_catalog=skill_catalog,
            lifecycle=lifecycle,
            pending_hold=pending_hold,
            stated_fields=stated_fields,
        )

    async def dispatch(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        memory_values: Dict[str, Any],
        *,
        enter_offered: bool,
        knowledge_searched: bool,
    ) -> DispatchResult:
        """Handle an LLM ``activate`` call after the executor's shared gates.

        Stated values on the running skill are recorded first. After a
        knowledge search, a call that names the running skill continues it.
        Then a move that ``enter`` was offered is refused, and a block id is
        rewritten to its skill id before :meth:`dispatch_activate` runs.
        """
        field_note = await self.set_memory_on_running_skill(
            tool_args,
            tracker_handle,
            record=not knowledge_searched,
        )
        if field_note is not None:
            memory_values = self._lifecycle.current_memory_values(tracker_handle)
        if knowledge_searched:
            continued = continue_running_skill(
                self._skill_catalog, tool_args, tracker_handle
            )
            if continued is not None:
                return merge_dispatch_results(field_note, note_as_dispatch(continued))
        refusal = refuse_activate_of_enter_target(
            self._skill_catalog,
            tool_args,
            tracker_handle,
            memory_values,
            enter_offered=enter_offered,
        )
        if refusal is not None:
            return merge_dispatch_results(field_note, dispatch_error(refusal))
        tool_args, block_refusal = activate_args_starting_the_skill(
            self._skill_catalog, tool_args, tracker_handle, memory_values
        )
        if block_refusal is not None:
            return merge_dispatch_results(field_note, dispatch_error(block_refusal))
        return merge_dispatch_results(
            field_note,
            await self.dispatch_activate(tool_args, tracker_handle, memory_values),
        )

    async def dispatch_activate(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        memory_values: Dict[str, Any],
    ) -> DispatchResult:
        """Handle an LLM ``activate`` tool call.

        Reads ``target_id`` from tool args (LLM boundary), resolves the internal
        target id, and validates activatability for the current memory/stack state.

        Returns:
            A :class:`DispatchResult`: ``error`` on validation failure; ``hint``
            when the target was resumed or queued with guidance; ``success`` on
            a plain activation.
        """
        target_id = str(tool_args.get("target_id", ""))
        active_skill_before = tracker_handle.active_skill_id
        owning_skill = (
            self._skill_catalog.owning_skill_for_target_id(target_id)
            if target_id
            else None
        )
        stated_fields = stated_memory_bag(tool_args)

        resumed = await self._starter.resume_with_fields(
            target_id,
            tracker_handle,
            owning_skill,
            active_skill_before,
            stated_fields,
        )
        if resumed is not None:
            return resumed

        held = self._starter.add_to_parked_hold(
            target_id, tracker_handle, owning_skill, stated_fields
        )
        if held is not None:
            return held

        validation_error = validate_activate_args(
            target_id,
            tracker_handle,
            memory_values,
            skill_catalog=self._skill_catalog,
            lifecycle=self._lifecycle,
            ask_before_filling=self._ask_before_filling,
        )
        if validation_error is not None:
            return validation_error

        active_target_id = tracker_handle.active_target_id
        # Runs when the LLM calls activate and the stack already has the
        # target as a same-skill family member below the top: reactivate that
        # frame instead of pushing a duplicate (preserves step_id).
        if (
            active_target_id is not None
            and self._skill_catalog.is_same_inline_family(active_target_id, target_id)
            and is_target_frame_below_top(tracker_handle, target_id)
            and promotes_stacked_same_skill_target(self._skill_catalog, target_id)
        ):
            if self._lifecycle.reactivate_stacked_same_skill_block(
                target_id, tracker_handle
            ):
                return dispatch_success(None)
            return dispatch_error(
                format_engine_refusal_as_json(
                    f"activate failed: could not reactivate '{target_id}'."
                )
            )

        return note_as_dispatch(
            await self._starter.start(
                target_id,
                tracker_handle,
                memory_values,
                owning_skill=owning_skill,
                active_skill_before=active_skill_before,
                stated_fields=stated_fields,
            )
        )

    async def set_memory_on_running_skill(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        *,
        record: bool = True,
    ) -> DispatchResult | None:
        """Record stated values through ``set_memory`` when its skill is already live.

        ``activate`` only writes ``memory_items`` when it starts or resumes a
        skill. If the target already is the running skill, the object is the
        same payload as ``set_memory`` and is dispatched that way so values
        are not dropped. ``enter`` uses the same path. *record* is false after
        a knowledge search, when ``set_memory`` is withheld.
        """
        if not has_stated_fields(tool_args):
            return None
        target_id = str(tool_args.get("target_id", ""))
        owning_skill = (
            self._skill_catalog.owning_skill_for_target_id(target_id)
            if target_id
            else None
        )
        if owning_skill is None or owning_skill.id != tracker_handle.active_skill_id:
            return None
        fields = stated_memory_bag(tool_args)
        if not isinstance(fields, dict):
            return None
        if not record:
            note = not_saved_after_search(list(fields))
            return dispatch_hint(note) if note else None
        coerced = coerce_stated_fields(
            owning_skill,
            fields,
            blocked=self._ask_before_filling.blocked_names(
                owning_skill, tracker_handle
            ),
        )
        if coerced.values:
            write_note = await self._set_memory.dispatch(coerced.values, tracker_handle)
        else:
            write_note = None
        coercion = dispatch_hint(coerced.note) if coerced.note else None
        return merge_dispatch_results(coercion, write_note)

    def dispatch_skill_instruction(
        self,
        tool_name: str,
        instruction: ActivateSkill,
        tracker_handle: TrackerHandle,
    ) -> None:
        """Start the skill named by a tool's ``ActivateSkill`` instruction.

        Pushes the target as a ``CALL`` frame, the same way a ``call:`` step
        does: the current frame is left untouched and regains control when the
        callee completes. Never raises: an unresolvable target, a target
        already on the stack, or an unexpected error is logged and the turn
        continues.
        """
        memory_values = self._lifecycle.current_memory_values(tracker_handle)
        target_id = activate_skill_target_id(
            self._skill_catalog, tool_name, instruction
        )
        if target_id is None:
            return
        log_context = {
            "tool": tool_name,
            "skill_id": instruction.skill_id,
            "target_id": target_id,
        }
        if is_target_on_stack(target_id, tracker_handle):
            structlogger.info(
                "mantle.skill_executor.tool.next.already_on_stack", **log_context
            )
            return
        target_skill = self._skill_catalog.owning_skill_for_target_id(target_id)
        caller_skill_id, _ = tracker_handle.memory_scope()
        same_skill_call = (
            target_skill is not None and target_skill.id == caller_skill_id
        )
        skill = self._skill_catalog.skill_by_id(instruction.skill_id)
        if not same_skill_call and self._lifecycle.is_skill_off_this_session(
            skill, memory_values
        ):
            structlogger.warning(
                "mantle.skill_executor.tool.next.target_unavailable", **log_context
            )
            return
        try:
            activated = self._lifecycle.activate_with_preconditions(
                target_id,
                tracker_handle,
                memory_values,
                skill_id=target_skill.id if target_skill else None,
                block_id=self._skill_catalog.ordered_block_id_for_target(target_id),
                new_frame_type=FlowStackFrameType.CALL,
                reset_memory=not same_skill_call,
            )
        except Exception:
            structlogger.exception(
                "mantle.skill_executor.tool.next.activate_failed", **log_context
            )
            return
        if not activated:
            structlogger.warning(
                "mantle.skill_executor.tool.next.activate_skipped",
                reason="entry not found",
                **log_context,
            )
            return
        structlogger.info("mantle.skill_executor.tool.next.activated", **log_context)
