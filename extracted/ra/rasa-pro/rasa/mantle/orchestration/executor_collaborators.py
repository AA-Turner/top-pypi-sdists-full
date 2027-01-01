"""Construct and wire the collaborators owned by ``SkillExecutor``."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Mapping, Optional

from rasa.mantle.config.builtin_tool_constraints import (
    BuiltinToolConstraint,
    cancel_skill_confirmation,
)
from rasa.mantle.config.preconditions import PreconditionBinding
from rasa.mantle.content.responses import ResponseRegistry
from rasa.mantle.hooks.registry import HookRegistry
from rasa.mantle.orchestration.custom_tools.constraints import ToolConstraintsExecutor
from rasa.mantle.orchestration.custom_tools.invoker import ToolInvoker
from rasa.mantle.orchestration.executor_state import ExecutorTurnState
from rasa.mantle.orchestration.lifecycle.ask_before_filling import AskBeforeFilling
from rasa.mantle.orchestration.lifecycle.deps import LifecycleDeps
from rasa.mantle.orchestration.lifecycle.pending_hold import PendingHold
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.lifecycle.stated_fields import StatedFieldsWriter
from rasa.mantle.orchestration.settable_write import CallToolFunc
from rasa.mantle.orchestration.skill_completion import SkillCompletionGate
from rasa.mantle.orchestration.steps.collect import CollectStepHandler
from rasa.mantle.orchestration.steps.control_flow import ControlFlowHandler
from rasa.mantle.orchestration.steps.execute import ExecuteStepDeps, ExecuteStepHandler
from rasa.mantle.orchestration.steps.link_and_call import LinkCallHandler
from rasa.mantle.orchestration.steps.navigation import StepNavigator
from rasa.mantle.orchestration.steps.step_runner import StepDeps, StepRunner
from rasa.mantle.orchestration.steps.utter_and_autonomous import UtterAutonomousHandler
from rasa.mantle.orchestration.tool_calls.builtin.activate.enter import EnterHandler
from rasa.mantle.orchestration.tool_calls.builtin.activate.handler import (
    ActivateHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.activate.validation import (
    activate_failure_note,
    memory_values_as_after_reset,
)
from rasa.mantle.orchestration.tool_calls.builtin.cancel import CancelHandler
from rasa.mantle.orchestration.tool_calls.builtin.cannot_help import CannotHelpHandler
from rasa.mantle.orchestration.tool_calls.builtin.complete import CompleteHandler
from rasa.mantle.orchestration.tool_calls.builtin.correction import CorrectionExecutor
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
from rasa.mantle.orchestration.tool_calls.dispatcher import ToolCallDispatcher
from rasa.mantle.orchestration.tool_calls.instructions import ToolInstructionRunner
from rasa.mantle.orchestration.verbatim_triggers import VerbatimTriggerEvaluator
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.skill import Skill
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.tools.mcp_runtime import MCPRuntime


@dataclass(frozen=True)
class ExecutorConfig:
    """Validated inputs needed to construct a turn's executor collaborators."""

    skill_catalog: SkillCatalog
    tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]]
    response_registry: ResponseRegistry
    mcp_runtime: Optional[MCPRuntime]
    tool_timeout: float
    hooks: HookRegistry
    preconditions: Dict[str, PreconditionBinding]
    builtin_tool_constraints: Dict[str, BuiltinToolConstraint]
    max_deterministic_steps: int
    call_tool_func: CallToolFunc
    current_memory_values: Callable[[TrackerHandle], Dict[str, Any]]


@dataclass(frozen=True)
class ExecutorCollaborators:
    """Wired collaborators for one ``SkillExecutor`` instance."""

    lifecycle: SkillLifecycle
    ask_before_filling: AskBeforeFilling
    verbatim_trigger_evaluator: VerbatimTriggerEvaluator
    tool_invoker: ToolInvoker
    correction: CorrectionExecutor
    pending_hold: PendingHold
    turn_state: ExecutorTurnState
    activate_handler: ActivateHandler
    step_navigator: StepNavigator
    tool_constraints: ToolConstraintsExecutor
    search_knowledge: SearchKnowledgeHandler
    tool_instructions: ToolInstructionRunner
    tool_dispatcher: ToolCallDispatcher
    step_runner: StepRunner


def build_executor_collaborators(config: ExecutorConfig) -> ExecutorCollaborators:
    """Build and wire all ``SkillExecutor`` collaborators in dependency order."""
    skill_catalog = config.skill_catalog
    tool_funcs = config.tool_funcs
    response_registry = config.response_registry
    mcp_runtime = config.mcp_runtime
    call_tool_func = config.call_tool_func

    # The lifecycle is built after the collaborators whose callbacks it serves,
    # so those callbacks look it up on each call rather than at construction.
    lifecycle: SkillLifecycle

    def _memory_after_reset(
        tracker_handle: TrackerHandle, skill: Skill
    ) -> dict[str, Any]:
        return memory_values_as_after_reset(lifecycle, tracker_handle, skill)

    def _failure_note(target_id: str, owning_skill: Optional[Skill]) -> str:
        return activate_failure_note(skill_catalog, lifecycle, target_id, owning_skill)

    ask_before_filling = AskBeforeFilling(
        skill_catalog,
        response_registry,
        resolve_response_name=lambda *a, **k: lifecycle.resolve_response_name(*a, **k),
        active_collect_step=lambda *a, **k: lifecycle.active_collect_step(*a, **k),
    )
    cancel_confirmation = cancel_skill_confirmation(config.builtin_tool_constraints)
    completion_gate = SkillCompletionGate(skill_catalog=skill_catalog)
    verbatim_trigger_evaluator = VerbatimTriggerEvaluator(
        skill_catalog=skill_catalog,
        resolve_utterance=lambda *a, **k: lifecycle.resolve_response_name(*a, **k),
    )
    tool_invoker = ToolInvoker(
        mcp_runtime=mcp_runtime,
        tool_timeout=config.tool_timeout,
        verbatim_trigger_evaluator=verbatim_trigger_evaluator,
    )
    correction = CorrectionExecutor(
        skill_catalog=skill_catalog,
        tool_funcs=tool_funcs,
        mcp_runtime=mcp_runtime,
        call_tool_func=call_tool_func,
        active_collect_step=lambda *a, **k: lifecycle.active_collect_step(*a, **k),
        settable_fields_for_turn=lambda *a, **k: lifecycle.settable_fields_for_turn(
            *a, **k
        ),
        settable_fields_for_scope=lambda *a, **k: lifecycle.settable_fields_for_scope(
            *a, **k
        ),
    )
    stated_fields = StatedFieldsWriter(
        correction=correction,
        tool_funcs=tool_funcs,
        call_tool_func=call_tool_func,
        trigger_evaluator=verbatim_trigger_evaluator,
        blocked_fields=ask_before_filling.blocked_names,
    )
    pending_hold = PendingHold(
        skill_catalog=skill_catalog,
        stated_fields=stated_fields,
        memory_after_reset=_memory_after_reset,
        activate_with_preconditions=lambda *a, **k: (
            lifecycle.activate_with_preconditions(*a, **k)
        ),
        failure_note=_failure_note,
        clear_parked_note=lambda: lifecycle.clear_parked_consumer_note(),
        take_parked_note=lambda: lifecycle.take_parked_consumer_note(),
    )
    turn_state = ExecutorTurnState()
    lifecycle = SkillLifecycle(
        LifecycleDeps(
            skill_catalog=skill_catalog,
            turn_state=turn_state,
            ask_before_filling=ask_before_filling,
            response_registry=response_registry,
            preconditions=config.preconditions,
            cancel_skill_confirmation=cancel_confirmation,
            verbatim_trigger_evaluator=verbatim_trigger_evaluator,
            pending_hold=pending_hold,
        )
    )
    set_memory = SetMemoryDispatcher(
        correction=correction,
        tool_funcs=tool_funcs,
        call_tool_func=call_tool_func,
        verbatim_trigger_evaluator=verbatim_trigger_evaluator,
        settable_fields_for_turn=lifecycle.settable_fields_for_turn,
        settable_fields_for_scope=lifecycle.settable_fields_for_scope,
        ask_before_filling_field_at_step=ask_before_filling.name_at_active_step,
        blocked_memory_items=lifecycle.blocked_ask_before_filling_names,
    )
    activate_handler = ActivateHandler(
        skill_catalog=skill_catalog,
        lifecycle=lifecycle,
        ask_before_filling=ask_before_filling,
        pending_hold=pending_hold,
        stated_fields=stated_fields,
        set_memory=set_memory,
    )
    enter_handler = EnterHandler(
        skill_catalog=skill_catalog,
        lifecycle=lifecycle,
        activate_handler=activate_handler,
    )
    step_navigator = StepNavigator(
        skill_catalog=skill_catalog,
        lifecycle=lifecycle,
        tool_funcs=tool_funcs,
        mcp_runtime=mcp_runtime,
        call_tool_func=call_tool_func,
    )
    control_flow = ControlFlowHandler(
        step_navigator=step_navigator,
        lifecycle=lifecycle,
    )
    link_call = LinkCallHandler(
        skill_catalog=skill_catalog,
        lifecycle=lifecycle,
        step_navigator=step_navigator,
    )
    utter_autonomous = UtterAutonomousHandler(
        lifecycle=lifecycle,
        step_navigator=step_navigator,
        current_memory_values=config.current_memory_values,
    )
    tool_constraints = ToolConstraintsExecutor(
        skill_catalog=skill_catalog,
        tool_funcs=tool_funcs,
        mcp_runtime=mcp_runtime,
        tool_invoker=tool_invoker,
        resolve_utterance=lifecycle.resolve_response_name,
        current_memory_values=lifecycle.current_memory_values,
        resolve_activation_target=lifecycle.resolve_activation_target,
        advance_or_complete=step_navigator.advance_or_complete,
        response_registry=response_registry,
        on_confirmed_cancel=lifecycle.cancel_skill,
        hooks=config.hooks,
    )
    search_knowledge = SearchKnowledgeHandler(
        skill_catalog=skill_catalog,
        hooks=config.hooks,
    )
    cannot_help_handler = CannotHelpHandler(
        skill_catalog=skill_catalog,
        lifecycle=lifecycle,
        turn_state=turn_state,
    )
    complete_handler = CompleteHandler(
        completion_gate=completion_gate,
        lifecycle=lifecycle,
        pending_hold=pending_hold,
    )
    cancel_handler = CancelHandler(
        lifecycle=lifecycle,
        tool_constraints=tool_constraints,
        cancel_skill_confirmation=cancel_confirmation,
    )
    resolve_confirmation_handler = ResolveToolConfirmationHandler(
        tool_constraints=tool_constraints,
    )
    custom_tool_handler = CustomToolHandler(
        skill_catalog=skill_catalog,
        response_registry=response_registry,
        tool_funcs=tool_funcs,
        mcp_runtime=mcp_runtime,
        tool_constraints=tool_constraints,
    )
    tool_instructions = ToolInstructionRunner(
        turn_state=turn_state,
        tool_invoker=tool_invoker,
        activate_handler=activate_handler,
    )
    collect = CollectStepHandler(
        skill_catalog=skill_catalog,
        lifecycle=lifecycle,
        turn_state=turn_state,
        step_navigator=step_navigator,
    )
    execute = ExecuteStepHandler(
        ExecuteStepDeps(
            lifecycle=lifecycle,
            step_navigator=step_navigator,
            tool_constraints=tool_constraints,
            custom_tool_handler=custom_tool_handler,
            tool_invoker=tool_invoker,
            tool_instructions=tool_instructions,
            turn_state=turn_state,
            tool_funcs=tool_funcs,
        )
    )
    tool_dispatcher = ToolCallDispatcher(
        skill_catalog=skill_catalog,
        builtin_tool_constraints=config.builtin_tool_constraints,
        tool_constraints=tool_constraints,
        current_memory_values=lifecycle.current_memory_values,
        set_memory=set_memory,
        enter_handler=enter_handler,
        activate_handler=activate_handler,
        complete_handler=complete_handler,
        cancel_handler=cancel_handler,
        search_knowledge=search_knowledge,
        cannot_help_handler=cannot_help_handler,
        resolve_confirmation_handler=resolve_confirmation_handler,
        custom_tool_handler=custom_tool_handler,
        settable_fields_for_scope=lifecycle.settable_fields_for_scope,
        find_correctable_fields=correction.find_correctable_memory_items,
    )
    step_runner = StepRunner(
        StepDeps(
            max_deterministic_steps=config.max_deterministic_steps,
            lifecycle=lifecycle,
            step_navigator=step_navigator,
            pending_hold=pending_hold,
            correction=correction,
            control_flow=control_flow,
            link_call=link_call,
            utter_autonomous=utter_autonomous,
            execute=execute,
            collect=collect,
        )
    )
    return ExecutorCollaborators(
        lifecycle=lifecycle,
        ask_before_filling=ask_before_filling,
        verbatim_trigger_evaluator=verbatim_trigger_evaluator,
        tool_invoker=tool_invoker,
        correction=correction,
        pending_hold=pending_hold,
        turn_state=turn_state,
        activate_handler=activate_handler,
        step_navigator=step_navigator,
        tool_constraints=tool_constraints,
        search_knowledge=search_knowledge,
        tool_instructions=tool_instructions,
        tool_dispatcher=tool_dispatcher,
        step_runner=step_runner,
    )
