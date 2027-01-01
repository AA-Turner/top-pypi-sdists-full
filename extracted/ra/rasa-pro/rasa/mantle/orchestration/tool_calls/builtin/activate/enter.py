"""Handle ``enter`` tool calls: continue the running skill or enter an offered block."""

from __future__ import annotations

from typing import Any

import structlog

from rasa.mantle.orchestration.custom_tools.payload import (
    format_engine_refusal_as_json,
)
from rasa.mantle.orchestration.dispatch_result import (
    DispatchResult,
    dispatch_error,
    merge_dispatch_results,
)
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.tool_calls.builtin.activate.handler import (
    ActivateHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.activate.validation import (
    enter_target_ids,
)
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()


class EnterHandler:
    """Dispatch ``enter`` calls against the running skill.

    Built once in ``SkillExecutor.__init__``. Entering reuses the activate
    path, so the same frame and memory rules apply.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        lifecycle: SkillLifecycle,
        activate_handler: ActivateHandler,
    ) -> None:
        self._skill_catalog = skill_catalog
        self._lifecycle = lifecycle
        self._activate_handler = activate_handler

    async def dispatch(
        self,
        tool_args: dict[str, Any],
        tracker_handle: TrackerHandle,
        memory_values: dict[str, Any],
    ) -> DispatchResult:
        """Enter a block or the prose of the skill that is already running.

        A ``target_id`` equal to the live frame continues that frame, even
        though the id is left off the offered list. Any other id has to be in
        the enter target list; a target that belongs to another skill is
        refused. A legal target follows the same path as ``activate``, which
        does not reset memory when the skill is already on the stack. A
        ``memory_items`` object for the running skill is recorded through
        ``set_memory`` first.
        """
        field_note = await self._activate_handler.set_memory_on_running_skill(
            tool_args, tracker_handle
        )
        if field_note is not None:
            memory_values = self._lifecycle.current_memory_values(tracker_handle)
        target_id = str(tool_args.get("target_id", ""))
        # The live frame is omitted from the enter list on purpose. A call
        # for that id is the model continuing the block it is already in.
        if target_id and target_id == tracker_handle.active_target_id:
            return merge_dispatch_results(
                field_note,
                await self._activate_handler.dispatch_activate(
                    {"target_id": target_id}, tracker_handle, memory_values
                ),
            )
        if target_id not in set(
            enter_target_ids(self._skill_catalog, tracker_handle, memory_values)
        ):
            structlogger.warning(
                "mantle.skill_executor.enter.rejected",
                target_id=target_id,
            )
            return merge_dispatch_results(
                field_note,
                dispatch_error(
                    format_engine_refusal_as_json(
                        f"Cannot enter '{target_id}': it is not part of the "
                        "running skill."
                    )
                ),
            )
        return merge_dispatch_results(
            field_note,
            await self._activate_handler.dispatch_activate(
                {"target_id": target_id}, tracker_handle, memory_values
            ),
        )
