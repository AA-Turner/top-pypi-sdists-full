"""Parent-owned child-operation preparation, dispatch, and exact interruption.

The controller uses the Session input lock for preparation and entered-phase
commits, then performs ordinary control-plane effects outside that lock.
Recovery data belongs to RuntimeSessionState and commits to SessionTransaction;
only per-recipient live execution locks are retained here.
"""

import asyncio
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING
from uuid import UUID, uuid5

from pydantic import JsonValue, ValidationError

from ....app_server.session.models.common import DEFAULT_INTERRUPT_REASON
from ....core import protocol as core_protocol
from ...genai import GenAIAgentIdentity, GenAISpanParent
from ...session.actions.models import ActionAbandonmentResult, ActionExecutionResult
from ...session.commands import (
    AgentMessageAccepted,
    InterruptTurnCommand,
    SessionCommandRejected,
    SessionCommandResult,
    TurnLineage,
)
from ...session.conditions import SessionConditionWaiter
from ...session.determinism import DeterminismSource
from ...session.state import PendingAction, PendingHostAction, RuntimeSessionState
from ...tools.execution import tool_execution_result_to_core_event
from ...tools.models import (
    ToolExecutionFailed,
    ToolExecutionResult,
    ToolExecutionSucceeded,
    build_tool_execution_failure,
)
from ..configuration import resolve_child_definition
from ..control_plane import (
    CountActiveRequest,
    SendAgentMessageRequest,
    SendAgentTaskRequest,
    SendCommandRequest,
    SendSessionCommandRequest,
    SessionControlPlaneError,
)
from ..models import (
    AgentMutationPhase,
    ChildTerminalFact,
    FailedChild,
    IdleChild,
    InterruptArguments,
    PendingChildInterrupt,
    PendingChildMessage,
    ProvisioningChild,
    RunningChild,
    SendMessageArguments,
    SpawnArguments,
    StartSessionRequest,
    UnavailableChild,
    UnconfirmedChild,
    prepare_child_spawn,
    resolve_agent_path,
)
from ..policy import concurrency_limit_message, depth_limit_message, is_child_path
from .state import NO_NEW_AGENTS, received_a_result_from, spawn_ended_before_first_message

if TYPE_CHECKING:
    from ...session.transaction import SessionTransaction
    from ..execution import AgentRuntimeBinding


@dataclass(slots=True)
class _RecipientMutation:
    lock: asyncio.Lock
    users: int = 0


class ChildSessionController:
    def __init__(
        self,
        binding: "AgentRuntimeBinding",
        *,
        transaction: "SessionTransaction",
        input_lock: asyncio.Lock,
        condition_waiter: SessionConditionWaiter,
        determinism: DeterminismSource,
        ensure_open: Callable[[], None],
        before_child_input: Callable[[UUID], Awaitable[None]] | None = None,
        parent_wakes_idle: bool = False,
    ) -> None:
        self._binding = binding
        # The parent's `builtins.wake_idle_on_commands`: subagents inherit it, so it is this
        # agent's own. It only words why this agent's message to its idle parent waits.
        self._parent_wakes_idle = parent_wakes_idle
        self._transaction = transaction
        self._input_lock = input_lock
        self._condition_waiter = condition_waiter
        self._determinism = determinism
        self._ensure_open = ensure_open
        # Settles the hold this agent's stop still has to send a child, before this agent's
        # message or task to it: that input lifts the hold, so the hold must not follow it.
        self._before_child_input = before_child_input
        self._recipient_mutations: dict[str, _RecipientMutation] = {}

    def set_root_customization(self, root_customization: dict[str, JsonValue] | None) -> None:
        """Start the children spawned from now on from ``root_customization``: the Host changed
        its customization of the root during the Session. Children already started keep theirs."""
        lineage = self._binding.lineage.model_copy(
            update={"root_customization": root_customization}
        )
        self._binding = replace(self._binding, lineage=lineage)

    async def execute(self, pending: PendingAction) -> ActionExecutionResult:
        action = pending.action
        assert isinstance(action, core_protocol.RuntimeBuiltinToolCallAction)
        target = _mutation_target(action, self._binding.topology.agent_path)
        if target is None:
            return await self._execute_agent(pending, action)
        mutation = self._recipient_mutations.setdefault(target, _RecipientMutation(asyncio.Lock()))
        mutation.users += 1
        try:
            # Tasks enter in committed Action order. Keep one recipient ordered
            # through native transport retries; unrelated recipients stay concurrent.
            async with mutation.lock:
                return await self._execute_agent(pending, action)
        finally:
            mutation.users -= 1
            if mutation.users == 0:
                del self._recipient_mutations[target]

    async def abandon(self, pending: PendingAction) -> ActionAbandonmentResult | None:
        phase = self._transaction.committed_state.pending_agent_mutations.get(
            pending.action.action_id
        )
        if phase is None:
            return None
        try:
            if phase == "start_session":
                request = self._spawn_request(pending)
                created = await self._binding.control_plane.start_session(request)
                if created.session_id != request.session_id:
                    raise RuntimeError("Session control plane returned a different identity")
                # Creation may have succeeded, but this abandoned Action never
                # entered its initial-command phase. Do not start that work now.
                return None
            admission = await self._send_command(pending)
            return ActionAbandonmentResult(
                child_admission=self._admitted_child(pending, admission),
                child_session_lost=_child_stopping(admission),
            )
        except SessionControlPlaneError as error:
            if error.outcome_unknown:
                raise
            return ActionAbandonmentResult(
                child_unavailability=self._unavailable_child(error),
                child_start_refused=_child_start_refused(error, phase),
                child_session_lost=error.session_loss is not None,
            )

    async def _execute_agent(
        self,
        pending: PendingAction,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ActionExecutionResult:
        child: RunningChild | None = None
        unavailable: UnavailableChild | None = None
        delivery_unsettled = False
        start_refused = False
        session_lost = False
        started_child = False
        try:
            if action.call.name == "agents.list_configs":
                if action.call.arguments or not isinstance(pending, PendingHostAction):
                    raise SessionControlPlaneError(
                        "invalid_tool_call", "list_configs takes no arguments"
                    )
                result: ToolExecutionResult = ToolExecutionSucceeded(
                    output={
                        "configs": [
                            {"name": name, "description": child.description}
                            for name, child in sorted(
                                self._transaction.committed_state.agent_definitions[
                                    pending.capability_revision
                                ].agent_config.subagents.items()
                            )
                        ]
                    }
                )
            elif action.call.name == "agents.list":
                if action.call.arguments:
                    raise SessionControlPlaneError("invalid_tool_call", "list takes no arguments")
                result = ToolExecutionSucceeded(output={"agents": self._summaries()})
            elif action.call.name == "agents.interrupt":
                prepared_interrupt = await self._prepare_interrupt(
                    pending, InterruptArguments.model_validate(action.call.arguments)
                )
                await self._mark_mutation(action.action_id, "send_command")
                admission = await self._send_command(pending)
                if isinstance(admission, SessionCommandRejected):
                    result = _admission_failure(admission)
                else:
                    terminal = await self._wait_for_interruption(prepared_interrupt)
                    if terminal is None:
                        timeout = self._binding.policy.interrupt_timeout_seconds
                        result = build_tool_execution_failure(
                            f"The child Turn did not end within {timeout:g} seconds of the "
                            "interruption; it may still be running, and its result will "
                            "arrive as usual when it ends",
                            code="subagent_interrupt_timed_out",
                        )
                    elif isinstance(terminal, UnavailableChild):
                        result = build_tool_execution_failure(
                            terminal.error, code="subagent_unavailable"
                        )
                    elif (
                        terminal.outcome == "cancelled"
                        and terminal.parent_interruption_id == prepared_interrupt.command_id
                    ):
                        result = ToolExecutionSucceeded(output={"type": "success"})
                    else:
                        result = build_tool_execution_failure(
                            "The child Turn ended before this interruption took effect",
                            code="subagent_turn_ended",
                        )
            elif action.call.name == "agents.send_message":
                message = SendMessageArguments.model_validate(action.call.arguments)
                await self._prepare_message(pending, message)
                await self._mark_mutation(action.action_id, "send_command")
                admission = await self._send_command(pending)
                if isinstance(admission, SessionCommandRejected):
                    result = _admission_failure(admission)
                elif (
                    isinstance(admission, AgentMessageAccepted)
                    and admission.disposition == "pending"
                ):
                    result = ToolExecutionSucceeded(
                        output={
                            "type": "queued",
                            "reason": self._queued_reason(
                                message.recipient_path(self._binding.topology.agent_path)
                            ),
                        }
                    )
                else:
                    result = ToolExecutionSucceeded(output={"type": "success"})
                    child = self._admitted_child(pending, admission)
            else:
                arguments = SpawnArguments.model_validate(action.call.arguments)
                request = await self._prepare_spawn(pending, arguments)
                if (
                    self._transaction.committed_state.pending_agent_mutations.get(action.action_id)
                    != "send_command"
                ):
                    await self._mark_mutation(action.action_id, "start_session")
                    created = await self._binding.control_plane.start_session(request)
                    if created.session_id != request.session_id:
                        raise RuntimeError(
                            "Session control plane returned a different child identity"
                        )
                    started_child = True
                await self._mark_mutation(action.action_id, "send_command")
                admission = await self._send_command(pending)
                if isinstance(admission, SessionCommandRejected):
                    result = _spawn_admission_failure(admission)
                    session_lost = _child_stopping(admission)
                else:
                    child = self._admitted_child(pending, admission)
                    result = ToolExecutionSucceeded(output={"type": "success"})
        except ValidationError as error:
            result = build_tool_execution_failure(str(error), code="invalid_tool_call")
        except SessionControlPlaneError as error:
            phase = self._transaction.committed_state.pending_agent_mutations.get(action.action_id)
            delivery_unsettled = error.outcome_unknown and phase is not None
            start_refused = _child_start_refused(error, phase)
            session_lost = error.session_loss is not None
            if error.session_loss is not None:
                unavailable = self._unavailable_child(error)
            result = build_tool_execution_failure(
                spawn_ended_before_first_message(None)
                if _spawn_refused(error, started_child)
                else str(error),
                code="subagent_unavailable" if error.session_loss is not None else error.code,
                retryable=error.retryable,
            )
        return ActionExecutionResult(
            action_id=action.action_id,
            command=tool_execution_result_to_core_event(action, result),
            child_admission=child,
            child_unavailability=unavailable,
            agent_delivery_unsettled=delivery_unsettled,
            child_start_refused=start_refused,
            child_session_lost=session_lost,
        )

    def _queued_reason(self, recipient_path: str) -> str:
        """Why a message to an idle agent waits, by the tree's policy; `recipient_path` is the
        resolved path."""
        own_path = self._binding.topology.agent_path
        if is_child_path(recipient_path, own_path):
            cause = "a parent's message does not start an idle child's Turn in this tree"
        elif is_child_path(own_path, recipient_path):
            # With the flag on, only a stop or a spent budget keeps the parent's Turn from
            # starting.
            cause = (
                "it was stopped, or has started as many Turns on its own as it may, so it "
                "starts no Turn on its own"
                if self._parent_wakes_idle
                else "a child's message does not start an idle parent's Turn in this tree"
            )
        else:
            cause = (
                "only its parent, its direct children when this tree allows it, or the user "
                "for /root, can start its Turn"
            )
        return (
            f"The recipient is idle and {cause}. It reads this message only when its next "
            "Turn starts. Do not wait for a reply."
        )

    def _summaries(self) -> list[JsonValue]:
        admitted = [
            child
            for child in self._transaction.committed_state.children.values()
            if isinstance(child, RunningChild | IdleChild | FailedChild | UnavailableChild)
        ]
        return [
            {
                "name": child.name,
                "config_name": child.config_name,
                "status": "failed"
                if isinstance(child, FailedChild | UnavailableChild)
                else child.type,
                "pending_turn": isinstance(child, RunningChild),
                **(
                    {
                        "error": f"Child Turn failed; Session remains reusable: {child.error}"
                        if isinstance(child, FailedChild)
                        else child.error
                    }
                    if isinstance(child, FailedChild | UnavailableChild)
                    else {}
                ),
            }
            for child in sorted(admitted, key=lambda child: child.session_id.int)
        ]

    def _spawn_request(self, pending: PendingAction) -> StartSessionRequest:
        child = next(
            (
                child
                for child in self._transaction.committed_state.children.values()
                if isinstance(child, ProvisioningChild)
                and child.action_id == pending.action.action_id
            ),
            None,
        )
        if child is None:
            raise RuntimeError("Entered spawn mutation has no retained preparation")
        return child.request

    async def _send_command(self, pending: PendingAction) -> SessionCommandResult:
        action = pending.action
        assert isinstance(action, core_protocol.RuntimeBuiltinToolCallAction)
        request: SendSessionCommandRequest
        if action.call.name == "agents.interrupt":
            prepared = self._transaction.committed_state.pending_child_interrupts[action.action_id]
            arguments = InterruptArguments.model_validate(action.call.arguments)
            request = SendCommandRequest(
                sender_session_id=self._binding.topology.session_id,
                recipient_session_id=prepared.session_id,
                command_id=prepared.command_id,
                command=InterruptTurnCommand(
                    turn_id=prepared.turn_id,
                    reason=arguments.reason or DEFAULT_INTERRUPT_REASON,
                    idempotency_key=str(prepared.command_id),
                    parent_session_id=self._binding.topology.session_id,
                ),
            )
        elif action.call.name == "agents.send_message":
            message = SendMessageArguments.model_validate(action.call.arguments)
            recipient_path = message.recipient_path(self._binding.topology.agent_path)
            child = self._direct_child(recipient_path)
            if child is not None and self._before_child_input is not None:
                await self._before_child_input(child.session_id)
            request = SendAgentMessageRequest(
                sender_session_id=self._binding.topology.session_id,
                recipient_agent_path=recipient_path,
                command_id=uuid5(self._binding.topology.session_id, action.action_id),
                message=message.message,
                genai_trace_parent=self._message_genai_parent(pending, recipient_path),
                # A message to this agent's own parent starts a Turn that is its own root.
                turn_lineage=_child_turn_lineage(pending) if child is not None else None,
            )
        else:
            spawn = self._spawn_request(pending)
            if self._before_child_input is not None:
                await self._before_child_input(spawn.session_id)
            request = SendAgentTaskRequest(
                sender_session_id=spawn.parent_session_id,
                recipient_session_id=spawn.session_id,
                command_id=spawn.command_id,
                turn_id=spawn.turn_id,
                message=spawn.message,
                conversation="inherited" if spawn.conversation.messages else "fresh",
                genai_trace_parent=_child_genai_parent(
                    pending,
                    child_session_id=spawn.session_id,
                    agent=self._child_agent(pending, spawn.config_name),
                ),
                turn_lineage=_child_turn_lineage(pending),
            )
        return await self._binding.control_plane.send_command(request)

    def _message_genai_parent(
        self, pending: PendingAction, recipient_path: str
    ) -> GenAISpanParent | None:
        """The parent of a Turn this message starts, if it addresses a direct child.

        `recipient_path` is the resolved, absolute path. A message to a direct child can
        start its idle Turn, as this agent's child operation. A message that wakes this
        agent's own parent (experimental `builtins.wake_idle_on_commands`) starts a Turn
        that is not a child operation of this one, so it gets no trace parent here; a
        message to any other agent of the tree only steers or waits.
        """
        child = self._direct_child(recipient_path)
        if child is None:
            return None
        return _child_genai_parent(
            pending,
            child_session_id=child.session_id,
            agent=self._child_agent(pending, child.config_name),
        )

    def _direct_child(self, agent_path: str) -> RunningChild | IdleChild | FailedChild | None:
        """The direct child at `agent_path` whose Session may run a Turn, if any."""
        return next(
            (
                child
                for child in self._transaction.committed_state.children.values()
                if isinstance(child, RunningChild | IdleChild | FailedChild)
                and child.agent_path == agent_path
            ),
            None,
        )

    def _child_agent(
        self, pending: PendingAction, config_name: str | None
    ) -> GenAIAgentIdentity | None:
        """Name a child after its configuration; a generic child runs as this agent.

        No agent id: a subagent has no stable resource identity of its own.
        """
        if not isinstance(pending, PendingHostAction):
            return None
        state = self._transaction.committed_state
        if config_name is None:
            turn_id = pending.action.turn_id
            operation = state.genai_agent_operations.get(turn_id) if turn_id else None
            agent = operation.parent.agent if operation is not None else None
            if agent is None:
                return None
            return GenAIAgentIdentity.of(name=agent.name, id=None, description=agent.description)
        child = state.agent_definitions[pending.capability_revision].agent_config.subagents.get(
            config_name
        )
        return GenAIAgentIdentity.of(
            name=config_name, id=None, description=child.description if child else None
        )

    def _admitted_child(
        self, pending: PendingAction, admission: SessionCommandResult
    ) -> RunningChild | None:
        if isinstance(admission, SessionCommandRejected):
            return None
        action = pending.action
        assert isinstance(action, core_protocol.RuntimeBuiltinToolCallAction)
        if action.call.name == "agents.spawn":
            request = self._spawn_request(pending)
            if admission.turn_id != str(request.turn_id):
                raise RuntimeError("Session control plane admitted a different child Turn")
            return RunningChild(
                name=request.name,
                config_name=request.config_name,
                session_id=request.session_id,
                agent_path=request.agent_path,
                turn_id=str(request.turn_id),
            )
        if action.call.name != "agents.send_message":
            return None
        prepared = self._transaction.committed_state.pending_child_messages.get(action.action_id)
        if (
            prepared is None
            or not isinstance(admission, AgentMessageAccepted)
            or admission.turn_id is None
        ):
            return None
        child = self._transaction.committed_state.children.get(prepared.child_name)
        # An unavailable child still reports its admission: the child Session ended after
        # admitting this message, and staging turns the admission into a failed tool call.
        if not isinstance(child, RunningChild | IdleChild | FailedChild | UnavailableChild):
            return None
        return RunningChild(
            name=child.name,
            config_name=child.config_name,
            session_id=child.session_id,
            agent_path=child.agent_path,
            turn_id=admission.turn_id,
        )

    def _unavailable_child(self, error: SessionControlPlaneError) -> UnavailableChild | None:
        if error.session_loss is None:
            return None
        child = next(
            (
                child
                for child in self._transaction.committed_state.children.values()
                if isinstance(child, RunningChild | IdleChild | FailedChild)
                and child.session_id == error.session_loss.session_id
            ),
            None,
        )
        if child is None:
            return None
        return UnavailableChild(
            name=child.name,
            config_name=child.config_name,
            session_id=child.session_id,
            agent_path=child.agent_path,
            turn_id=child.turn_id,
            error=f"Child Session is permanently unavailable: {error}",
        )

    async def _prepare_spawn(
        self, pending: PendingAction, arguments: SpawnArguments
    ) -> StartSessionRequest:
        self._ensure_open()
        binding = self._binding
        if not isinstance(pending, PendingHostAction):
            raise RuntimeError("Agent execution has no Runtime binding")
        existing = _existing_spawn_request(
            self._transaction.committed_state, pending, arguments.name
        )
        if existing is not None:
            return existing
        if not binding.policy.can_spawn(binding.topology.agent_path):
            raise SessionControlPlaneError(
                "subagent_depth_limit", depth_limit_message(binding.policy.max_depth)
            )
        parent_definition = self._transaction.committed_state.agent_definitions[
            pending.capability_revision
        ]
        if (
            arguments.config_name is None
            and arguments.name in parent_definition.agent_config.subagents
        ):
            # Without `config_name` the child is generic, so a name alone would silently drop
            # the configuration the model most likely meant. Core refuses this first for the
            # configurations it lists, but it lists at most 128 and does not check a spawn
            # restored from a checkpoint again; the words match Core's.
            name = json.dumps(arguments.name)
            raise SessionControlPlaneError(
                "subagent_config_name_missing",
                f"{name} names an agent configuration, but without `config_name` the child is "
                "generic, with none of its instructions or tools. Pass that name as "
                "`config_name` and omit `instructions`, or choose another name for a generic "
                "child",
            )
        definition = resolve_child_definition(
            parent_definition,
            arguments.config_name,
            instructions=arguments.replacement_instructions,
        )
        # Remote observation must not block ordinary Session input admission.
        active = await binding.control_plane.count_active(
            CountActiveRequest(
                source_session_id=binding.topology.session_id,
                root_session_id=binding.topology.root_session_id,
                caller_agent_path=binding.topology.agent_path,
            )
        )
        # Resolved outside the input lock: it may provision a replacement Sandbox.
        sandbox = await binding.resolve_sandbox() if binding.resolve_sandbox is not None else None
        async with self._input_lock:
            self._ensure_open()
            state = self._transaction.committed_state
            existing = _existing_spawn_request(state, pending, arguments.name)
            if existing is not None:
                return existing
            if active.count >= binding.policy.concurrent_child_turn_limit:
                raise SessionControlPlaneError(
                    "subagent_concurrency_limit",
                    concurrency_limit_message(
                        limit=binding.policy.concurrent_child_turn_limit,
                        running=active.count,
                        active_agent_paths=active.agent_paths,
                        caller_agent_path=binding.topology.agent_path,
                    ),
                )
            ids = [
                child.request.session_id
                if isinstance(child, ProvisioningChild)
                else child.session_id
                for child in state.children.values()
            ]
            request = prepare_child_spawn(
                topology=binding.topology,
                action_id=pending.action.action_id,
                arguments=arguments,
                definition=definition,
                revision=pending.capability_revision,
                determinism=self._determinism.next(),
                previous_child_id=max(ids, default=None),
                sandbox=sandbox,
                concurrent_child_turn_limit=binding.policy.concurrent_child_turn_limit,
                conversation=self._transaction.export_conversation(arguments.context),
                session_inputs=state.session_inputs,
                lineage=binding.lineage,
            )
            await self._transaction.prepare_child_operation(
                ProvisioningChild(action_id=pending.action.action_id, request=request)
            )
            return request

    async def _prepare_message(
        self, pending: PendingAction, arguments: SendMessageArguments
    ) -> PendingChildMessage | None:
        binding = self._binding
        async with self._input_lock:
            self._ensure_open()
            state = self._transaction.committed_state
            action_id = pending.action.action_id
            if prepared := state.pending_child_messages.get(action_id):
                return prepared
            child = next(
                (
                    child
                    for child in state.children.values()
                    if isinstance(child, RunningChild | IdleChild | FailedChild | UnavailableChild)
                    and child.agent_path == arguments.recipient_path(binding.topology.agent_path)
                ),
                None,
            )
            if child is None:
                return None
            if isinstance(child, UnavailableChild):
                raise SessionControlPlaneError("subagent_unavailable", child.error)
            if not any(item.action.action_id == action_id for item in state.pending_actions):
                raise asyncio.CancelledError("Message Action was abandoned before preparation")
            prepared = PendingChildMessage(
                action_id=action_id,
                child_name=child.name,
                observed_turn_id=child.turn_id,
                proposed_turn_id=str(uuid5(uuid5(binding.topology.session_id, action_id), "turn")),
            )
            await self._transaction.prepare_child_operation(prepared)
            return prepared

    async def _prepare_interrupt(
        self, pending: PendingAction, arguments: InterruptArguments
    ) -> PendingChildInterrupt:
        binding = self._binding
        async with self._input_lock:
            self._ensure_open()
            state = self._transaction.committed_state
            action_id = pending.action.action_id
            if prepared := state.pending_child_interrupts.get(action_id):
                return prepared
            if not any(item.action.action_id == action_id for item in state.pending_actions):
                raise asyncio.CancelledError("Interrupt Action was abandoned before preparation")
            name = arguments.child_name(binding.topology.agent_path)
            child = None if name is None else state.children.get(name)
            if child is None:
                raise SessionControlPlaneError(
                    "subagent_not_found",
                    f"No direct child at agent_path {arguments.agent_path!r}; "
                    "interrupt reaches direct children only",
                )
            if isinstance(child, UnavailableChild):
                raise SessionControlPlaneError("subagent_unavailable", child.error)
            if not isinstance(child, RunningChild):
                raise SessionControlPlaneError(
                    "subagent_not_running",
                    "The child has no active Turn to interrupt",
                )
            prepared = PendingChildInterrupt(
                action_id=action_id,
                child_name=child.name,
                session_id=child.session_id,
                turn_id=child.turn_id,
                command_id=uuid5(binding.topology.session_id, action_id),
            )
            await self._transaction.prepare_child_operation(prepared)
            return prepared

    async def _wait_for_interruption(
        self, interruption: PendingChildInterrupt
    ) -> ChildTerminalFact | UnavailableChild | None:
        """Wait for the interrupted Turn's end, or for the end of the child Session.

        An ended child sends no result for that Turn, so its end also ends the wait.
        Returns None if neither happened in time.
        """
        identity = f"{interruption.session_id}:{interruption.turn_id}"

        def settled() -> ChildTerminalFact | UnavailableChild | None:
            state = self._transaction.committed_state
            if fact := state.received_child_results.get(identity):
                return fact
            child = state.children.get(interruption.child_name)
            if isinstance(child, UnavailableChild) and child.session_id == interruption.session_id:
                return child
            return None

        await self._condition_waiter.wait_for_condition(
            lambda: settled() is not None,
            timeout_seconds=self._binding.policy.interrupt_timeout_seconds,
        )
        return settled()

    async def _mark_mutation(self, action_id: str, phase: AgentMutationPhase) -> None:
        async with self._input_lock:
            self._ensure_open()
            if not any(
                pending.action.action_id == action_id
                for pending in self._transaction.committed_state.pending_actions
            ):
                raise asyncio.CancelledError("Agent Action was abandoned before dispatch")
            previous = self._transaction.committed_state.pending_agent_mutations.get(action_id)
            if previous == phase:
                return
            try:
                await self._transaction.mark_agent_mutation(action_id, phase)
            except asyncio.CancelledError:
                # The port has not been called. Do not turn a cancelled preparation
                # into permission for abandonment cleanup to dispatch new work.
                await self._transaction.mark_agent_mutation(action_id, previous)
                raise


# Settled start refusals that mean the child Session already exists.
_EXISTING_CHILD_REFUSALS = frozenset({"identity_conflict", "session_closed"})


def _child_start_refused(error: SessionControlPlaneError, phase: AgentMutationPhase | None) -> bool:
    """Whether the Host refused the child start and no child Session exists.

    Only the child start runs in the ``start_session`` phase.
    """
    return error.settled and phase == "start_session" and error.code not in _EXISTING_CHILD_REFUSALS


def _spawn_refused(error: SessionControlPlaneError, started_child: bool) -> bool:
    """Whether a child Session this spawn just started ended before it took its first message.

    A served worker ends a child it refuses to start at once, and logs the reason only on its
    own side. A spawn restored after its start, in its send_command phase, did not start
    the child in this execution, so it keeps the Host's own message.
    """
    return (
        started_child
        and error.session_loss is not None
        and error.session_loss.reason == "execution_not_running"
    )


def _child_turn_lineage(pending: PendingAction) -> TurnLineage | None:
    """The lineage of the child Turn this task or message starts, durable on the pending Action
    so a retried delivery sends the same value."""
    return pending.child_turn_lineage if isinstance(pending, PendingHostAction) else None


def _child_genai_parent(
    pending: PendingAction, *, child_session_id: UUID, agent: GenAIAgentIdentity | None
) -> GenAISpanParent | None:
    """Nest a child's Turn under this tool call's span, when the call is traced.

    Both the parent and the span id are durable on the pending Action, so a
    retried delivery sends the same value.
    """
    if (
        not isinstance(pending, PendingHostAction)
        or pending.genai_parent is None
        or pending.genai_tool_span_id is None
    ):
        return None
    return pending.genai_parent.child_agent_parent(
        pending.genai_tool_span_id, conversation_id=str(child_session_id), agent=agent
    )


def _admission_failure(admission: SessionCommandRejected) -> ToolExecutionFailed:
    rejection = admission.rejection
    if isinstance(rejection, core_protocol.InvalidCommandRejection):
        failure = rejection.error
        return build_tool_execution_failure(
            failure.message, code=failure.code, retryable=failure.retryable
        )
    if isinstance(rejection, core_protocol.QueueFullRejection):
        return build_tool_execution_failure(
            "Recipient's pending input capacity is full",
            code="subagent_queue_full",
            retryable=True,
        )
    return build_tool_execution_failure(
        f"Recipient rejected input: {rejection.code}", code=rejection.code
    )


def _spawn_admission_failure(admission: SessionCommandRejected) -> ToolExecutionFailed:
    """Refuse a spawn whose first message the new child did not take.

    The child Session already exists at that point, so its name stays taken: a too-large
    first message must be sent again to a child spawned under another name.
    """
    rejection = admission.rejection
    if (
        isinstance(rejection, core_protocol.InvalidCommandRejection)
        and rejection.error.code == "message_too_large"
    ):
        return build_tool_execution_failure(
            "The message is larger than the new agent's Session can take; this name is now "
            "taken, so spawn again under another name with a smaller message",
            code="message_too_large",
            retryable=False,
        )
    if (
        isinstance(rejection, core_protocol.InvalidCommandRejection)
        and rejection.error.code == "subagent_concurrency_limit"
    ):
        return build_tool_execution_failure(
            f"{rejection.error.message} The new agent never started, but this name is now taken: "
            "once a running child finishes, spawn again under another name",
            code="subagent_concurrency_limit",
            retryable=False,
        )
    if _child_stopping(admission):
        return build_tool_execution_failure(
            "The new agent's Session is stopping and did not take its first message; when it "
            f"ends, its result gives the reason. {NO_NEW_AGENTS}",
            code="subagent_unavailable",
            retryable=False,
        )
    return _admission_failure(admission)


def _child_stopping(admission: SessionCommandResult) -> bool:
    """Whether the child refused the command because its Session is stopping: it ends next."""
    return (
        isinstance(admission, SessionCommandRejected)
        and isinstance(admission.rejection, core_protocol.InvalidCommandRejection)
        and admission.rejection.error.code == "subagent_unavailable"
    )


def _mutation_target(
    action: core_protocol.RuntimeBuiltinToolCallAction, parent_path: str
) -> str | None:
    if action.call.name == "agents.spawn":
        name = action.call.arguments.get("name")
        return f"{parent_path}/{name}" if isinstance(name, str) else None
    if action.call.name == "agents.send_message":
        path = action.call.arguments.get("agent_path")
        return resolve_agent_path(parent_path, path) if isinstance(path, str) else None
    if action.call.name == "agents.interrupt":
        try:
            arguments = InterruptArguments.model_validate(action.call.arguments)
        except ValidationError:
            return None
        return resolve_agent_path(parent_path, arguments.agent_path)
    return None


def _taken_by_an_ended_agent(name: str) -> str:
    return (
        f"Agent name {name!r} is taken by an agent whose Session ended; spawn under another name."
    )


def _existing_spawn_request(
    state: RuntimeSessionState, pending: PendingHostAction, name: str
) -> StartSessionRequest | None:
    existing = state.children.get(name)
    if isinstance(existing, ProvisioningChild) and existing.action_id == pending.action.action_id:
        return existing.request
    if isinstance(existing, UnconfirmedChild):
        if existing.lost_turn_id is None:
            taken = (
                f"Agent name {name!r} is taken by a child that never started; "
                "spawn under another name."
            )
        elif received_a_result_from(state, existing.session_id):
            taken = _taken_by_an_ended_agent(name)
        else:
            taken = (
                f"Agent name {name!r} is taken by an agent whose Session ended before it took "
                f"its first message. {NO_NEW_AGENTS}"
            )
        raise SessionControlPlaneError(
            "subagent_name_conflict",
            " ".join(filter(None, [taken, existing.session_end_error])),
        )
    if isinstance(existing, UnavailableChild):
        raise SessionControlPlaneError(
            "subagent_name_conflict", f"{_taken_by_an_ended_agent(name)} {existing.error}"
        )
    if existing is not None:
        raise SessionControlPlaneError(
            "subagent_name_conflict", f"Agent name {name!r} is already reserved"
        )
    if not any(item.action.action_id == pending.action.action_id for item in state.pending_actions):
        raise asyncio.CancelledError("Spawn Action was abandoned before preparation")
    return None
