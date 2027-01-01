"""Step navigation and dynamic button source expansion."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from typing import Any, Optional

import structlog

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.content.dynamic_buttons import (
    capture_source_buttons,
    resolve_source_buttons,
)
from rasa.mantle.content.responses import ResponseButton
from rasa.mantle.content.static_buttons import button_writable_memory_keys_for_skill
from rasa.mantle.orchestration.custom_tools.payload import error_from_tool_payload
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.memory_utils import omit_confirmation_payload_buttons
from rasa.mantle.orchestration.turn_result import AgentResponse
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.conditions import NextBranch, resolve_next
from rasa.mantle.skills.stack_frame_helpers import target_id_for_frame
from rasa.mantle.skills.steps import END_STEP
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.tools.mcp_runtime import MCPRuntime

structlogger = structlog.get_logger()


class StepNavigator:
    """Navigates step pointers on the active stack frame and expands dynamic buttons."""

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        lifecycle: SkillLifecycle,
        tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]],
        mcp_runtime: Optional[MCPRuntime],
        call_tool_func: Callable[..., Awaitable[Any]],
    ) -> None:
        self._skill_catalog = skill_catalog
        self._lifecycle = lifecycle
        self._tool_funcs = tool_funcs
        self._mcp_runtime = mcp_runtime
        self._call_tool_func = call_tool_func

    def advance_or_complete(
        self,
        next_field: str | list[NextBranch] | None,
        frame: OrderedBlockStackFrame | SkillStackFrame,
        tracker_handle: TrackerHandle,
    ) -> None:
        """Resolve *next_field* then advance the step pointer or complete the skill.

        Callers that apply events before calling this (e.g.
        ``ControlFlowHandler.handle_set_memory``,
        ``ExecuteStepHandler.handle_execute``) should pass
        ``tracker_handle.active_frame or frame`` so the updated frame is used
        after any stack mutations.
        """
        next_id = self.resolve_next_skill(next_field, tracker_handle)
        if next_id is None or next_id == END_STEP or isinstance(frame, SkillStackFrame):
            self._lifecycle.complete_skill(tracker_handle)
        else:
            self.advance_step(frame, next_id, tracker_handle)

    def advance_step(
        self,
        frame: OrderedBlockStackFrame,
        next_step_id: str,
        session: TrackerHandle,
    ) -> None:
        """Move the active frame's step_id to *next_step_id* and update stack.

        Preserves all existing frame attributes (including ``skill_id``).
        Each call emits exactly one ``DialogueStackUpdated`` event.
        """
        new_stack = session.stack.copy()
        new_stack.update(
            OrderedBlockStackFrame(
                frame_id=frame.frame_id,
                skill_id=frame.skill_id,
                block_id=frame.block_id,
                step_id=next_step_id,
                frame_type=frame.frame_type,
                previous_frame_type=frame.previous_frame_type,
            )
        )
        session.apply_events(session.create_stack_update_events(new_stack))

    def resolve_next_skill(
        self,
        next_field: str | list[NextBranch] | None,
        session: TrackerHandle,
    ) -> Optional[str]:
        """Resolve a ``next`` field to a concrete step ID.

        Handles both plain string IDs and conditional :class:`NextBranch` lists.
        Returns ``None`` (treated as END) when *next_field* is ``None`` or an
        empty branch list with no matching branch.
        """
        if next_field is None:
            return None
        if isinstance(next_field, str):
            return next_field
        frame = session.active_frame
        skill_id = frame.skill_id if frame is not None else None
        step_id = getattr(frame, "step_id", None) if frame is not None else None
        target = target_id_for_frame(frame) if frame is not None else None
        return resolve_next(
            next_field,
            self._lifecycle.current_memory_values(session),
            skill_id=skill_id,
            step_id=step_id,
            target_id=target,
        )

    async def expand_button_source(
        self,
        response: AgentResponse,
        tracker_handle: TrackerHandle,
    ) -> AgentResponse:
        """Populate buttons from the response's local source tool."""
        source = response.button_source
        if source is None:
            return response
        if response.buttons:
            return response.model_copy(update={"button_source": None})

        live_skill_id, _ = tracker_handle.memory_scope()
        skill_id = response.button_source_skill_id or live_skill_id
        tool_func = self._tool_funcs.get(skill_id, {}).get(source)
        collides_with_mcp = (
            self._mcp_runtime is not None
            and self._mcp_runtime.has_mcp_tool(skill_id, source)
        )
        if tool_func is None or collides_with_mcp:
            structlogger.warning(
                "mantle.dynamic_buttons.source_unavailable",
                skill_id=skill_id,
                source=source,
                collides_with_mcp=collides_with_mcp,
            )
            return response.model_copy(update={"button_source": None})

        with capture_source_buttons():
            result = await self._call_tool_func(
                tool_func,
                source,
                {},
                tracker_handle,
                skill_id or None,
            )
            is_error, _ = error_from_tool_payload(result)
            buttons: tuple[ResponseButton, ...]
            if is_error:
                buttons = ()
            else:
                try:
                    buttons = resolve_source_buttons(
                        writable_memory_keys=button_writable_memory_keys_for_skill(
                            self._skill_catalog,
                            tracker_handle.memory.project_memory,
                            skill_id,
                        )
                    )
                except Exception as exc:
                    structlogger.warning(
                        "mantle.dynamic_buttons.source_resolve_failed",
                        skill_id=skill_id,
                        source=source,
                        error=str(exc),
                        exc_info=exc,
                    )
                    buttons = ()

        if is_error:
            structlogger.warning(
                "mantle.dynamic_buttons.source_failed",
                skill_id=skill_id,
                source=source,
            )
        if not self._lifecycle.response_is_confirmation_question(
            response.response_name
        ):
            buttons = omit_confirmation_payload_buttons(
                buttons, response_name=response.response_name
            )
        return response.model_copy(
            update={
                "buttons": buttons,
                "button_source": None,
            }
        )
