"""Route committed agent Actions to their parent-owned child-operation controller."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from pydantic import JsonValue

from ...core import protocol as core_protocol
from ..session.actions.executor import ActionExecutor, ActionLiveOutputPublisher
from ..session.actions.models import ActionAbandonmentResult, ActionExecutionResult
from ..session.definition import SessionDefinition
from ..session.state import PendingAction
from .child_operations.controller import ChildSessionController
from .control_plane import SessionControlPlane
from .models import AgentTopology, ChildLineage, RootSandboxReference
from .policy import SubagentPolicy


@dataclass(frozen=True, slots=True)
class AgentRuntimeBinding:
    """Live procedures and portable preparation inputs supplied by the Host."""

    control_plane: SessionControlPlane
    topology: AgentTopology
    policy: SubagentPolicy
    definition: SessionDefinition
    # Called for each new spawn, so a child gets the Sandbox that exists then. A root
    # may have replaced its Sandbox since it opened; the answer is never cached.
    resolve_sandbox: Callable[[], Awaitable[RootSandboxReference | None]] | None = None
    # This Session's own lineage, which the requests for its children extend.
    lineage: ChildLineage = field(default_factory=ChildLineage)
    # An encrypted Session: its logs name no agent, since a child's name is text the model chose.
    seals_content: bool = False


class AgentActionExecutor:
    def __init__(
        self, delegate: ActionExecutor, children: ChildSessionController | None = None
    ) -> None:
        self._delegate = delegate
        self._children = children

    def bind_children(self, children: ChildSessionController) -> None:
        if self._children is not None:
            raise RuntimeError("AgentActionExecutor children are already bound")
        self._children = children

    def unbind_children(self) -> None:
        self._children = None

    def set_root_customization(self, root_customization: dict[str, JsonValue] | None) -> None:
        if self._children is not None:
            self._children.set_root_customization(root_customization)

    async def execute(
        self, pending: PendingAction, live_output: ActionLiveOutputPublisher
    ) -> ActionExecutionResult:
        if self._children is not None and _is_agent_action(pending):
            return await self._children.execute(pending)
        return await self._delegate.execute(pending, live_output)

    async def abandon(self, pending: PendingAction) -> ActionAbandonmentResult | None:
        if self._children is not None and _is_agent_action(pending):
            return await self._children.abandon(pending)
        return await self._delegate.abandon(pending)


def _is_agent_action(pending: PendingAction) -> bool:
    return isinstance(
        pending.action, core_protocol.RuntimeBuiltinToolCallAction
    ) and pending.action.call.name in {
        "agents.spawn",
        "agents.list",
        "agents.list_configs",
        "agents.send_message",
        "agents.interrupt",
    }
