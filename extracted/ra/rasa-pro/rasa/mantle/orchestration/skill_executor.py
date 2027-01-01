"""SkillExecutor — thin per-turn facade over lifecycle, steps, and tool dispatch.

Coordinates one engine turn by delegating to focused collaborators built by
:func:`~rasa.mantle.orchestration.executor_collaborators.build_executor_collaborators`:

1. **Skill lifecycle** — :class:`SkillLifecycle` (``orchestration/lifecycle/``).
2. **Deterministic step advancement** — :class:`StepRunner` (``orchestration/steps/``).
3. **Tool dispatch** — :class:`ToolCallDispatcher` (``orchestration/tool_calls/``).

All tracker mutations go through ``TrackerHandle.apply_events``.
"""

from __future__ import annotations

from typing import (
    Any,
    Callable,
    Dict,
    List,
    Mapping,
    Optional,
    Sequence,
)

import structlog

from rasa.mantle.config.agent_spec import resolve_tool_timeout
from rasa.mantle.config.builtin_tool_constraints import (
    BuiltinToolConstraint,
)
from rasa.mantle.config.preconditions import (
    PreconditionBinding,
)
from rasa.mantle.content.responses import (
    ResponseRegistry,
)
from rasa.mantle.hooks.registry import HookRegistry
from rasa.mantle.memory.correctable import CorrectableMemoryItem
from rasa.mantle.memory.field import (
    MemoryEntry,
)
from rasa.mantle.orchestration.custom_tools.constraints import (
    ResponseToolOffer,
)
from rasa.mantle.orchestration.custom_tools.invoker import (
    PendingInstruction,
)
from rasa.mantle.orchestration.dispatch_result import (
    DispatchResult,
)
from rasa.mantle.orchestration.executor_collaborators import (
    ExecutorConfig,
    build_executor_collaborators,
)
from rasa.mantle.orchestration.lifecycle.paused_tasks import (
    PausedTaskItems,
    paused_task_items,
)
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.settable_write import (
    SettableWriteResult,
)
from rasa.mantle.orchestration.steps.dtmf_collect import (
    DtmfCollectDeps,
    write_dtmf_collect_value,
)
from rasa.mantle.orchestration.tool_calls.builtin.activate.validation import (
    open_collect_continue_note,
)
from rasa.mantle.orchestration.tool_calls.response_offer import (
    ResponseOfferDeps,
    build_response_tool_offer,
)
from rasa.mantle.orchestration.turn_result import (
    AgentResponse,
    ResolvedUtterance,
    ResponseMode,
)
from rasa.mantle.skills.catalog import (
    SkillCatalog,
)
from rasa.mantle.skills.steps import (
    CollectStep,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.tools.mcp_runtime import MCPRuntime

structlogger = structlog.get_logger()


_EMPTY_TOOL_FUNCS: Mapping[str, Mapping[str, Callable[..., Any]]] = {}


DEFAULT_MAX_DETERMINISTIC_STEPS = 100
"""Deterministic steps one ``advance_steps`` call runs before the LLM takes over.

Engine-owned, not an agent.yml setting: the cap is also the guard that stops a
target looping back on itself from running forever.
"""


class SkillExecutor:
    """Executes skill and phase logic for one engine turn.

    Constructed per turn by the ``Orchestrator`` from the ``AgentBootstrap``.
    All targets are resolved from the ``SkillCatalog`` — there is no separate
    ``FlowsList``.  Stateless between construction and the end of the turn —
    safe to discard after ``Orchestrator.run_turn`` returns.
    """

    def __init__(
        self,
        skill_catalog: SkillCatalog = SkillCatalog(),
        tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]] = _EMPTY_TOOL_FUNCS,
        response_registry: ResponseRegistry = ResponseRegistry(),
        mcp_runtime: Optional[MCPRuntime] = None,
        tool_timeout: Optional[float] = None,
        hooks: Optional[HookRegistry] = None,
        preconditions: Mapping[str, PreconditionBinding] | None = None,
        builtin_tool_constraints: Mapping[str, BuiltinToolConstraint] | None = None,
        max_deterministic_steps: int = DEFAULT_MAX_DETERMINISTIC_STEPS,
    ) -> None:
        if max_deterministic_steps < 1:
            raise ValueError(
                f"max_deterministic_steps must be at least 1, "
                f"got {max_deterministic_steps}."
            )
        self._max_deterministic_steps = max_deterministic_steps
        self._skill_catalog = skill_catalog
        self._tool_funcs = tool_funcs
        self._response_registry = response_registry
        self._mcp_runtime = mcp_runtime
        self._tool_timeout = resolve_tool_timeout(tool_timeout)
        self._hooks = hooks if hooks is not None else HookRegistry.empty()
        self._preconditions = dict(preconditions or {})
        self._builtin_tool_constraints = dict(builtin_tool_constraints or {})
        collaborators = build_executor_collaborators(
            ExecutorConfig(
                skill_catalog=skill_catalog,
                tool_funcs=tool_funcs,
                response_registry=response_registry,
                mcp_runtime=mcp_runtime,
                tool_timeout=self._tool_timeout,
                hooks=self._hooks,
                preconditions=self._preconditions,
                builtin_tool_constraints=self._builtin_tool_constraints,
                max_deterministic_steps=max_deterministic_steps,
                call_tool_func=self.call_tool_func,
                current_memory_values=lambda *a, **k: self.current_memory_values(
                    *a, **k
                ),
            )
        )
        self._lifecycle = collaborators.lifecycle
        self._ask_before_filling = collaborators.ask_before_filling
        self._verbatim_trigger_evaluator = collaborators.verbatim_trigger_evaluator
        self._tool_invoker = collaborators.tool_invoker
        self._correction = collaborators.correction
        self._pending_hold = collaborators.pending_hold
        self._turn_state = collaborators.turn_state
        self._activate_handler = collaborators.activate_handler
        self._step_navigator = collaborators.step_navigator
        self._tool_constraints = collaborators.tool_constraints
        self._search_knowledge = collaborators.search_knowledge
        self._tool_instructions = collaborators.tool_instructions
        self._tool_dispatcher = collaborators.tool_dispatcher
        self._step_runner = collaborators.step_runner

    @property
    def lifecycle(self) -> SkillLifecycle:
        """Return the skill lifecycle collaborator for this turn."""
        return self._lifecycle

    def begin_user_turn(self, tracker_handle: Optional[TrackerHandle] = None) -> None:
        """Reset per-turn state and snapshot any parked collect step."""
        self._tool_constraints.begin_user_turn()
        self._verbatim_trigger_evaluator.begin_user_turn()
        self._tool_invoker.begin_user_turn()
        self._ask_before_filling.begin_user_turn()
        self._turn_state.reset(
            parked=self._lifecycle.collect_step_position(tracker_handle)
            if tracker_handle is not None
            else None
        )

    def note_model_responded(self) -> None:
        """Record that the model has answered the user's message this turn."""
        self._turn_state.input_handled_this_turn = True
        # The decline hold-back note is read by the model's next response, so
        # every ``cannot_help`` in the response that earned the note is held
        # back too, and only a later one declines.
        self._turn_state.queued_decline_note_seen = (
            self._turn_state.queued_decline_held_back
        )

    def note_button_answered(self) -> None:
        """Record that a static button answered the user's message this turn."""
        self._turn_state.input_handled_this_turn = True

    def note_skill_command(self) -> None:
        """Record that the user's message this turn is a ``/<skill_id>`` command."""
        self._turn_state.input_handled_this_turn = True

    def consume_confirmation_ask(self) -> Optional[AgentResponse]:
        """Return and clear a confirmation ask produced during tool dispatch."""
        return self._tool_constraints.consume_confirmation_ask()

    def confirmation_reask(
        self, tracker_handle: TrackerHandle
    ) -> Optional[AgentResponse]:
        """Return the pending confirmation's authored ask again, if any."""
        return self._tool_constraints.confirmation_reask(tracker_handle)

    @property
    def hangup_requested(self) -> bool:
        """Return whether the current turn requested conversation termination."""
        return self._turn_state.hangup_requested

    def clear_hangup_request(self) -> None:
        """Clear a pending hangup when another response must take precedence."""
        self._turn_state.hangup_requested = False

    def consume_confirmation_denial(self) -> Optional[AgentResponse]:
        """Return and clear a denial utter queued on confirmation decline."""
        return self._tool_constraints.consume_confirmation_denial()

    async def resolve_confirmation_button(
        self, tracker_handle: TrackerHandle, *, confirmed: bool
    ) -> None:
        """Agree or decline the active frame's pending confirmation."""
        await self._tool_constraints.resolve_and_advance(
            {"confirmed": confirmed}, tracker_handle, replay_result=True
        )
        self.run_pending_tool_instructions(tracker_handle)

    def consume_verbatim_responses(self) -> List[AgentResponse]:
        """Return and clear verbatim responses queued during the turn."""
        return self._verbatim_trigger_evaluator.consume_responses()

    @property
    def tool_funcs(self) -> Mapping[str, Mapping[str, Callable[..., Any]]]:
        """Skill-scoped local tool registry: ``{skill_id: {tool_name: func}}``."""
        return self._tool_funcs

    @property
    def mcp_runtime(self) -> Optional[MCPRuntime]:
        """Processor-owned MCP runtime for this turn, if any."""
        return self._mcp_runtime

    def mcp_server_for_tool(
        self, tool_name: str, tracker_handle: TrackerHandle
    ) -> Optional[str]:
        """Return the MCP server backing the active skill's tool, if any."""
        skill_id, _ = tracker_handle.memory_scope()
        if self._mcp_runtime is None or not self._mcp_runtime.has_mcp_tool(
            skill_id, tool_name
        ):
            return None
        return self._mcp_runtime.server_id_for(skill_id, tool_name)

    def active_collect_step(
        self, tracker_handle: TrackerHandle
    ) -> Optional[CollectStep]:
        """Delegate to the skill lifecycle."""
        return self._lifecycle.active_collect_step(tracker_handle)

    def settable_fields_for_turn(
        self, tracker_handle: TrackerHandle
    ) -> tuple[list[str], dict[str, Optional[str]]]:
        """Delegate to the skill lifecycle."""
        return self._lifecycle.settable_fields_for_turn(tracker_handle)

    async def write_dtmf_collect_value(
        self,
        tracker_handle: TrackerHandle,
        field_name: str,
        value: str,
    ) -> SettableWriteResult:
        """Write keypad input to the active collect through the settable path."""
        return await write_dtmf_collect_value(
            tracker_handle,
            field_name,
            value,
            deps=DtmfCollectDeps(
                skill_catalog=self._skill_catalog,
                lifecycle=self._lifecycle,
                tool_funcs=self._tool_funcs,
                call_tool_func=self.call_tool_func,
                verbatim_trigger_evaluator=self._verbatim_trigger_evaluator,
            ),
        )

    def activate(
        self,
        target_id: str,
        session: TrackerHandle,
        *,
        skill_id: Optional[str] = None,
        block_id: Optional[str] = None,
    ) -> bool:
        """Delegate to the skill lifecycle."""
        return self._lifecycle.activate(
            target_id, session, skill_id=skill_id, block_id=block_id
        )

    def skill_continues_after_knowledge_answer(
        self, tracker_handle: TrackerHandle
    ) -> bool:
        """Whether a skill is active and should carry on after a knowledge answer."""
        return self._search_knowledge.skill_continues_after_knowledge_answer(
            tracker_handle
        )

    def current_memory_values(self, tracker_handle: TrackerHandle) -> Dict[str, Any]:
        """Delegate to the skill lifecycle."""
        return self._lifecycle.current_memory_values(tracker_handle)

    def current_memory_entries(
        self, tracker_handle: TrackerHandle
    ) -> Dict[str, MemoryEntry]:
        """Delegate to the skill lifecycle."""
        return self._lifecycle.current_memory_entries(tracker_handle)

    def resolve_response_name(
        self,
        response_name: str,
        tracker_handle: TrackerHandle,
        *,
        substitute_placeholders: bool = True,
    ) -> ResolvedUtterance:
        """Delegate to the skill lifecycle."""
        return self._lifecycle.resolve_response_name(
            response_name,
            tracker_handle,
            substitute_placeholders=substitute_placeholders,
        )

    async def expand_button_source(
        self,
        response: AgentResponse,
        tracker_handle: TrackerHandle,
    ) -> AgentResponse:
        """Populate buttons from the response's local source tool."""
        return await self._step_navigator.expand_button_source(response, tracker_handle)

    def completing_delivered_step_ends_active_target(
        self, tracker_handle: TrackerHandle
    ) -> bool:
        """Return whether ``complete_delivered_step`` would pop the active target."""
        return self._step_runner.completing_delivered_step_ends_active_target(
            tracker_handle
        )

    def complete_delivered_step(self, tracker_handle: TrackerHandle) -> ResponseMode:
        """Advance past the step whose response was just delivered."""
        return self._step_runner.complete_delivered_step(tracker_handle)

    async def advance_steps(
        self,
        tracker_handle: TrackerHandle,
        *,
        defer_listen: bool = False,
    ) -> Optional[AgentResponse]:
        """Advance deterministic steps before invoking the LLM."""
        return await self._step_runner.advance_steps(
            tracker_handle, defer_listen=defer_listen
        )

    def find_correctable_fields(
        self, tracker_handle: TrackerHandle
    ) -> List[CorrectableMemoryItem]:
        """Return memory items eligible for cross-phase correction this turn."""
        return self._correction.find_correctable_memory_items(tracker_handle)

    def response_tool_offer(
        self,
        tracker_handle: TrackerHandle,
        *,
        knowledge_searched: bool = False,
    ) -> ResponseToolOffer:
        """Return the custom-tool offer for this model response."""
        return build_response_tool_offer(
            tracker_handle,
            deps=ResponseOfferDeps(
                skill_catalog=self._skill_catalog,
                lifecycle=self._lifecycle,
                tool_funcs=self._tool_funcs,
                response_registry=self._response_registry,
                mcp_runtime=self._mcp_runtime,
            ),
            knowledge_searched=knowledge_searched,
        )

    async def dispatch_tool_call(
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
        """Route one LLM tool call. See :meth:`ToolCallDispatcher.dispatch`."""
        return await self._tool_dispatcher.dispatch(
            tool_name,
            tool_args,
            tracker_handle,
            tool_call_id=tool_call_id,
            tool_call_metadata=tool_call_metadata,
            enter_offered=enter_offered,
            knowledge_searched=knowledge_searched,
            response_offer=response_offer,
        )

    def run_pending_tool_instructions(self, tracker_handle: TrackerHandle) -> None:
        """Apply queued ``ToolResult.next`` instructions. See the runner."""
        self._tool_instructions.run_pending(tracker_handle)

    def take_pending_tool_instructions(self) -> list[PendingInstruction]:
        """Remove and return the ``ToolResult.next`` instructions queued so far."""
        return self._tool_instructions.take_pending()

    def finish_tool_outcome(self, tool_name: str, *, is_error: bool) -> None:
        """Queue the tool's ``on_success`` / ``on_failure`` for *is_error*."""
        self._tool_invoker.finish_tool_outcome(tool_name, is_error=is_error)

    def run_tool_instructions(
        self,
        instructions: Sequence[PendingInstruction],
        tracker_handle: TrackerHandle,
    ) -> None:
        """Apply *instructions* in order. See :class:`ToolInstructionRunner`."""
        self._tool_instructions.run(instructions, tracker_handle)

    async def dispatch_activate(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        memory_values: Dict[str, Any],
    ) -> DispatchResult:
        """Handle an LLM ``activate`` tool call. See :class:`ActivateHandler`."""
        return await self._activate_handler.dispatch_activate(
            tool_args, tracker_handle, memory_values
        )

    def open_collect_continue_note(
        self, tracker_handle: TrackerHandle
    ) -> Optional[str]:
        """Name a collect field the live frame has not recorded since its ask."""
        return open_collect_continue_note(
            tracker_handle,
            lifecycle=self._lifecycle,
            ask_before_filling=self._ask_before_filling,
        )

    def paused_task_settable_items(
        self, tracker_handle: TrackerHandle
    ) -> Dict[str, PausedTaskItems]:
        """Return unfilled items each paused task would accept, by skill id."""
        return paused_task_items(
            self._skill_catalog,
            tracker_handle.stack.frames,
            lambda skill_id, target_id: self._lifecycle.settable_fields_for_scope(
                tracker_handle, skill_id, target_id, overwrite_ok_field=None
            ),
        )

    async def call_tool_func(
        self,
        func: Optional[Callable[..., Any]],
        tool_name: str,
        tool_args: Dict[str, Any],
        session: TrackerHandle,
        skill_id: Optional[str] = None,
    ) -> str:
        """Invoke a local or MCP tool through the shared tool runtime."""
        return await self._tool_invoker.call_tool_func(
            func,
            tool_name,
            tool_args,
            session,
            skill_id,
        )
