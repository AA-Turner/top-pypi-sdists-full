"""Route one LLM tool call to the handler that owns its tool name.

The dispatcher runs the refusals that apply before any handler: a declining
hold-back, a disabled built-in, and ``enter`` or ``set_memory`` after a
knowledge search. It also resolves ``set_memory`` items that belong to a paused
task by resuming that task through the ``activate`` handler, after the same
pre-handler refusals.
"""

from __future__ import annotations

from contextlib import nullcontext
from typing import Any, Callable, Dict, List, Mapping, Optional, Protocol, cast

import structlog

from rasa.mantle.builtin_skills import BUILTIN_UNSUPPORTED_REQUEST_HANDLER
from rasa.mantle.config.builtin_tool_constraints import (
    BuiltinToolConstraint,
    builtin_tool_enabled,
)
from rasa.mantle.llm.tool_names import (
    ACTIVATE_MEMORY_ITEMS,
    TOOL_ACTIVATE,
    TOOL_CANCEL,
    TOOL_CANNOT_HELP,
    TOOL_COMPLETE,
    TOOL_CORRECT,
    TOOL_ENTER,
    TOOL_LISTEN,
    TOOL_RESOLVE_TOOL_CONFIRMATION,
    TOOL_SEARCH_KNOWLEDGE,
    TOOL_SET_MEMORY,
)
from rasa.mantle.memory.correctable import CorrectableMemoryItem
from rasa.mantle.orchestration.custom_tools.constraints import (
    ResponseToolOffer,
    ToolConstraintsExecutor,
)
from rasa.mantle.orchestration.custom_tools.payload import (
    format_engine_refusal_as_json,
)
from rasa.mantle.orchestration.dispatch_result import (
    DispatchResult,
    dispatch_error,
    dispatch_hint,
    dispatch_result_from_payload,
    merge_dispatch_results,
)
from rasa.mantle.orchestration.lifecycle.paused_tasks import (
    PausedTaskSplit,
    not_resumed_note,
    paused_task_items,
    split_paused_task_items,
)
from rasa.mantle.orchestration.lifecycle.stated_fields import stated_memory_bag
from rasa.mantle.orchestration.tool_calls.builtin.activate.dispatch_notes import (
    not_saved_after_search,
)
from rasa.mantle.orchestration.tool_calls.builtin.activate.enter import EnterHandler
from rasa.mantle.orchestration.tool_calls.builtin.activate.handler import (
    ActivateHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.cancel import CancelHandler
from rasa.mantle.orchestration.tool_calls.builtin.cannot_help import (
    CannotHelpHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.complete import CompleteHandler
from rasa.mantle.orchestration.tool_calls.builtin.listen import ListenHandler
from rasa.mantle.orchestration.tool_calls.builtin.registry import (
    BuiltinHandlerRegistry,
    builtin_tool,
)
from rasa.mantle.orchestration.tool_calls.builtin.resolve_tool_confirmation import (
    ResolveToolConfirmationHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.search_knowledge import (
    SearchKnowledgeHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.set_memory.dispatcher import (
    SetMemoryDispatcher,
)
from rasa.mantle.orchestration.tool_calls.custom import CustomToolHandler
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.skill_utils import (
    lifecycle_skill_id_for_frame,
    paused_user_task_frames,
)
from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()


class SettableFieldsForScope(Protocol):
    """Lookup for settable memory items in one skill scope."""

    def __call__(
        self,
        tracker_handle: TrackerHandle,
        skill_id: str,
        target_id: str,
        *,
        overwrite_ok_field: Optional[str],
    ) -> tuple[list[str], dict[str, Optional[str]]]:
        """Return settable entry names and descriptions for *skill_id* / *target_id*."""


class ToolCallDispatcher:
    """Route LLM tool calls to the handler that owns each tool name.

    Built once in ``SkillExecutor.__init__`` with keyword-only collaborators.
    It has no back-reference to the executor.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        builtin_tool_constraints: Mapping[str, BuiltinToolConstraint],
        tool_constraints: ToolConstraintsExecutor,
        current_memory_values: Callable[[TrackerHandle], Dict[str, Any]],
        set_memory: SetMemoryDispatcher,
        enter_handler: EnterHandler,
        activate_handler: ActivateHandler,
        complete_handler: CompleteHandler,
        cancel_handler: CancelHandler,
        search_knowledge: SearchKnowledgeHandler,
        cannot_help_handler: CannotHelpHandler,
        resolve_confirmation_handler: ResolveToolConfirmationHandler,
        custom_tool_handler: CustomToolHandler,
        settable_fields_for_scope: SettableFieldsForScope,
        find_correctable_fields: Callable[[TrackerHandle], List[CorrectableMemoryItem]],
    ) -> None:
        """Wire the dispatcher to its handlers and lookups."""
        self._skill_catalog = skill_catalog
        self._builtin_tool_constraints = builtin_tool_constraints
        self._tool_constraints = tool_constraints
        self._current_memory_values = current_memory_values
        self._set_memory = set_memory
        self._activate_handler = activate_handler
        self._custom_tool_handler = custom_tool_handler
        self._settable_fields_for_scope = settable_fields_for_scope
        self._find_correctable_fields = find_correctable_fields
        self._builtin_handlers = BuiltinHandlerRegistry(
            listen=ListenHandler(),
            enter=enter_handler,
            activate=activate_handler,
            complete=complete_handler,
            cancel=cancel_handler,
            search_knowledge=search_knowledge,
            cannot_help=cannot_help_handler,
            resolve_tool_confirmation=resolve_confirmation_handler,
            set_memory=set_memory,
        )

    async def dispatch(
        self,
        tool_name: str,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        tool_call_id: Optional[str] = None,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
        *,
        enter_offered: bool = False,
        knowledge_searched: bool = False,
        response_offer: Optional[ResponseToolOffer] = None,
    ) -> DispatchResult:
        """Route one tool call and attach the confirmation and hook outcome.

        When *tool_call_id* is provided, the dispatch runs inside
        :meth:`TrackerHandle.recording_tool_call` so every memory write it
        produces carries the id in its write-provenance. ``None`` marks
        engine-invoked dispatches.
        """
        self._tool_constraints.begin_dispatch()
        recording = (
            nullcontext()
            if tool_call_id is None
            else tracker_handle.recording_tool_call(tool_call_id)
        )
        with recording:
            result = await self.route(
                tool_name,
                tool_args,
                tracker_handle,
                tool_call_metadata=tool_call_metadata,
                enter_offered=enter_offered,
                knowledge_searched=knowledge_searched,
                response_offer=response_offer,
            )
        return result.model_copy(
            update={
                "awaiting_confirmation": self._tool_constraints.dispatch_paused(),
                "hooked_result": self._tool_constraints.dispatch_hooked(),
            }
        )

    async def route(
        self,
        tool_name: str,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
        *,
        enter_offered: bool = False,
        knowledge_searched: bool = False,
        response_offer: Optional[ResponseToolOffer] = None,
    ) -> DispatchResult:
        """Match one tool call to its lifecycle handler and invoke it.

        Tool categories handled, in priority order:

        * ``listen`` — no-op: the orchestrator ends the turn. Stack and memory
          are unchanged.
        * ``activate`` — start a skill, switch to another one, or resume a
          paused one, but only when the requested target is activatable for
          the current memory state and active stack frame. A ``memory_items``
          object is written once the skill is active (or corrects it on a
          resume). If that skill is already running, its stated values are
          recorded through ``set_memory``, including when the call is refused
          as an in-skill move. While the skill is parked, the stated values
          stay on that frame. While ``enter`` is offered, a move inside the
          running skill is refused and pointed to ``enter``. After a knowledge
          search the stated values are not recorded, because ``set_memory`` is
          withheld.
        * ``enter`` — move to a block, a paused block, or the prose of the
          running skill. A ``memory_items`` object for that skill is recorded
          through ``set_memory``. After a knowledge search ``enter`` is refused.
        * ``complete`` — pop the active frame and route post-completion.
        * ``cancel`` — when confirmation is enabled and a skill is active,
          pause on the same confirmation step as a skill tool. A pending
          confirmation for another tool, or a cancel ask parked on another
          frame, is replaced by this pause. Calling cancel again while its
          own question is open on the active frame must resolve that
          question. Otherwise pop the active frame and route to post-cancel
          wrap-up, including when another tool confirmation is pending. This
          tool takes no arguments.
          A call with no active frame stays a no-op: the tool is not offered
          then, but an unoffered call still reaches this handler.
        * ``resolve_tool_confirmation`` — resume or cancel a paused builder
          tool waiting on ``requires_confirmation``.
        * Builder-defined tools — dispatch through the tool-constraints runtime,
          including schema validation and any ``requires_confirmation`` pause.
          A name the offer omitted is refused, including every custom tool
          after ``search_knowledge``.
        * ``set_memory`` — batch collect setter: writes every field the
          LLM provided that is settable for the active skill this turn (see
          :meth:`SkillLifecycle.settable_fields_for_turn`).

        Any remaining tool name is unexpected and logged as a warning.

        Returns a :class:`DispatchResult` for the orchestrator to persist.

        ``ToolResult.next`` instructions from builder tools are queued, not
        applied by :meth:`ToolInstructionRunner.run_pending`.
        """
        structlogger.debug(
            "mantle.skill_executor.dispatch",
            tool_name=tool_name,
            tool_args=tool_args,
        )

        if tool_name == TOOL_LISTEN:
            listen_handler = cast(
                ListenHandler, self._builtin_handlers.handler_for(TOOL_LISTEN)
            )
            return listen_handler.dispatch()

        memory_values = self._current_memory_values(tracker_handle)

        refusal = self._refusal_before_handler(tool_name, tracker_handle)
        if refusal is not None:
            return refusal

        if knowledge_searched and tool_name in (TOOL_ENTER, TOOL_SET_MEMORY):
            return dispatch_error(_withheld_after_search_refusal(tool_name, tool_args))
        # Reserved, so a model that still emits the name never reaches a builder tool.
        if tool_name == TOOL_CORRECT:
            return dispatch_error(
                format_engine_refusal_as_json(
                    f"'{TOOL_CORRECT}' is not available. Record a revision with "
                    f"'{TOOL_SET_MEMORY}'."
                )
            )
        if builtin_tool(tool_name) is not None and tool_name != TOOL_LISTEN:
            return await self._dispatch_registered_builtin(
                tool_name,
                tool_args,
                tracker_handle,
                memory_values,
                enter_offered=enter_offered,
                knowledge_searched=knowledge_searched,
            )

        active_skill_id, _ = tracker_handle.memory_scope()
        active_target_id = tracker_handle.active_target_id or ""
        if self._custom_tool_handler.is_builder_defined_tool(
            active_skill_id, tool_name
        ):
            return dispatch_result_from_payload(
                await self._custom_tool_handler.dispatch(
                    tool_name=tool_name,
                    tool_args=tool_args,
                    tracker_handle=tracker_handle,
                    memory_values=memory_values,
                    active_skill_id=active_skill_id,
                    active_target_id=active_target_id,
                    tool_call_metadata=tool_call_metadata,
                    knowledge_searched=knowledge_searched,
                    response_offer=response_offer,
                )
            )

        structlogger.warning(
            "mantle.skill_executor.dispatch.unexpected_tool",
            tool_name=tool_name,
        )
        return dispatch_error(
            format_engine_refusal_as_json(
                f"Unknown tool '{tool_name}' — no handler registered."
            )
        )

    async def _dispatch_registered_builtin(
        self,
        tool_name: str,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        memory_values: Dict[str, Any],
        *,
        enter_offered: bool,
        knowledge_searched: bool,
    ) -> DispatchResult:
        """Invoke the handler the registry binds to *tool_name*."""
        handler = self._builtin_handlers.handler_for(tool_name)
        if tool_name == TOOL_ENTER:
            return await cast(EnterHandler, handler).dispatch(
                tool_args, tracker_handle, memory_values
            )
        if tool_name == TOOL_ACTIVATE:
            return await cast(ActivateHandler, handler).dispatch(
                tool_args,
                tracker_handle,
                memory_values,
                enter_offered=enter_offered,
                knowledge_searched=knowledge_searched,
            )
        if tool_name == TOOL_COMPLETE:
            return await cast(CompleteHandler, handler).dispatch(
                tracker_handle, memory_values
            )
        if tool_name == TOOL_CANCEL:
            return cast(CancelHandler, handler).dispatch(tracker_handle)
        if tool_name == TOOL_SEARCH_KNOWLEDGE:
            return dispatch_result_from_payload(
                await cast(SearchKnowledgeHandler, handler).dispatch(
                    tool_args, tracker_handle
                )
            )
        if tool_name == TOOL_CANNOT_HELP:
            return dispatch_result_from_payload(
                cast(CannotHelpHandler, handler).dispatch(tool_args, tracker_handle)
            )
        if tool_name == TOOL_RESOLVE_TOOL_CONFIRMATION:
            return dispatch_result_from_payload(
                await cast(ResolveToolConfirmationHandler, handler).dispatch(
                    tool_args, tracker_handle
                )
            )
        if tool_name == TOOL_SET_MEMORY:
            return await self.dispatch_set_memory(tool_args, tracker_handle)
        raise RuntimeError(f"No dispatch path for built-in tool '{tool_name}'.")

    async def dispatch_set_memory(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
    ) -> DispatchResult:
        """Write memory items, resuming a paused task the items belong to.

        A qualified name such as ``card_replace.shipping_type`` for an item a
        paused (``INTERRUPT``) task offers is the user answering or correcting
        that task. Those items resume it in place with the values, exactly
        like ``activate(target_id=..., memory_items=...)``. A value the task
        already holds takes the same route: the task resumes first, then a
        changed value is a correction that rewinds it as the active skill,
        and an unchanged one is reported as already set. The other items are
        written first, in the active skill's scope.
        """
        split = self._split_paused_task_items(tool_args, tracker_handle)
        if split.skill_id is None:
            return await self._set_memory.dispatch(tool_args, tracker_handle)
        written = (
            await self._set_memory.dispatch(split.other_args, tracker_handle)
            if split.other_args
            else None
        )
        structlogger.debug(
            "mantle.skill_executor.dispatch.set_memory.resume_paused_task",
            skill_id=split.skill_id,
            memory_items=sorted(split.items),
            not_resumed=list(split.not_resumed),
        )
        resumed = await self._resume_paused_task(
            split.skill_id, split.items, tracker_handle
        )
        note = not_resumed_note(split.skill_id, split.not_resumed)
        return merge_dispatch_results(
            written, resumed, dispatch_hint(note) if note else None
        )

    async def _resume_paused_task(
        self,
        target_id: str,
        memory_items: Dict[str, Any],
        tracker_handle: TrackerHandle,
    ) -> DispatchResult:
        """Resume a paused task through the ``activate`` handler.

        Runs the same pre-handler refusals a model ``activate`` call meets. The
        active memory is read here, after the other items were written, so the
        handler sees them.
        """
        refusal = self._refusal_before_handler(TOOL_ACTIVATE, tracker_handle)
        if refusal is not None:
            return refusal
        return await self._activate_handler.dispatch(
            {"target_id": target_id, ACTIVATE_MEMORY_ITEMS: memory_items},
            tracker_handle,
            self._current_memory_values(tracker_handle),
            enter_offered=False,
            knowledge_searched=False,
        )

    def _refusal_before_handler(
        self, tool_name: str, tracker_handle: TrackerHandle
    ) -> Optional[DispatchResult]:
        """Return the refusal that applies before any handler, or ``None``.

        A declining hold-back refuses every tool except ``cannot_help``, and a
        disabled built-in is refused outright.
        """
        if (
            tool_name != TOOL_CANNOT_HELP
            and lifecycle_skill_id_for_frame(
                self._skill_catalog, tracker_handle.active_frame
            )
            == BUILTIN_UNSUPPORTED_REQUEST_HANDLER
        ):
            structlogger.debug(
                "mantle.skill_executor.dispatch.tool_refused_while_declining",
                tool_name=tool_name,
            )
            return dispatch_error(
                format_engine_refusal_as_json(
                    "Cannot run other tools while declining the request."
                )
            )

        if not builtin_tool_enabled(self._builtin_tool_constraints, tool_name):
            structlogger.warning(
                "mantle.skill_executor.dispatch.disabled_tool",
                tool_name=tool_name,
            )
            return dispatch_error(
                format_engine_refusal_as_json(f"Tool '{tool_name}' is disabled.")
            )
        return None

    def _split_paused_task_items(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
    ) -> PausedTaskSplit:
        """Split ``set_memory`` arguments into one paused task's items and the rest.

        A paused task offers its unfilled items and the items it holds that are
        correctable this turn. See
        :func:`~rasa.mantle.orchestration.lifecycle.paused_tasks.split_paused_task_items`
        for which task resumes when several are named.

        A correction must not run while the task is still paused: the rewind
        drops the frames above the task and leaves it ``INTERRUPT``, so the
        task is walked but never resumed.
        """
        paused = paused_user_task_frames(
            self._skill_catalog, tracker_handle.stack.frames
        )
        if not paused or not any("." in name for name in tool_args):
            return PausedTaskSplit(other_args=dict(tool_args))
        paused_items = paused_task_items(
            self._skill_catalog,
            tracker_handle.stack.frames,
            lambda skill_id, target_id: self._settable_fields_for_scope(
                tracker_handle, skill_id, target_id, overwrite_ok_field=None
            ),
        )
        offered: Dict[str, set[str]] = {
            skill_id: set(items.names) for skill_id, items in paused_items.items()
        }
        for correctable in self._find_correctable_fields(tracker_handle):
            if correctable.skill_id in paused:
                offered.setdefault(correctable.skill_id, set()).add(
                    correctable.entry_name
                )
        return split_paused_task_items(tool_args, offered, list(paused))


def _withheld_after_search_refusal(tool_name: str, tool_args: Mapping[str, Any]) -> str:
    """Refuse ``enter`` or ``set_memory`` called after a knowledge search this turn."""
    if tool_name == TOOL_SET_MEMORY:
        names = list(tool_args)
    else:
        fields = stated_memory_bag(tool_args)
        names = list(fields) if isinstance(fields, dict) else []
    message = f"`{tool_name}` is withheld after a knowledge search this turn."
    if names:
        message = f"{message} {not_saved_after_search(names)}"
    return format_engine_refusal_as_json(message)
