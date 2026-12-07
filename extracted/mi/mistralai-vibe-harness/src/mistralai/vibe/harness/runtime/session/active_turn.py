"""Portable command delivery while one Harness Turn is active.

`ActiveTurnCommandSource` observes candidates without consuming them. The
Session Runtime acknowledges a candidate only after its command has a durable
accepted receipt, including an accepted replay.
"""

from collections.abc import Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal, Protocol

from ...core import protocol as core_protocol
from .commands import (
    AgentMessageCommand,
    InstructionsCommand,
    InterruptTurnCommand,
    SendMessageCommand,
    SessionCommandBusy,
    SessionCommandRejected,
    StartTurnCommand,
    SteerTurnCommand,
)

type ActiveTurnSessionCommand = SteerTurnCommand | InterruptTurnCommand


class ActiveTurnCommandAdmission(StrEnum):
    """Command variants that Core can accept in the current active-Turn phase."""

    INTERRUPT_ONLY = "interrupt_only"
    STEER_OR_INTERRUPT = "steer_or_interrupt"

    def accepts(
        self,
        command: ActiveTurnSessionCommand
        | AgentMessageCommand
        | SendMessageCommand
        | InstructionsCommand,
    ) -> bool:
        # Core takes context and instructions in every active phase: it holds them until a
        # model call, or puts them before the Turn's input while the `pre_agent_turn` Hook runs.
        return (
            self == self.STEER_OR_INTERRUPT
            or isinstance(command, InterruptTurnCommand | InstructionsCommand)
            or (isinstance(command, SendMessageCommand | SteerTurnCommand) and command.context_only)
        )


@dataclass(frozen=True, slots=True)
class ActiveTurnCommandCandidate:
    """One non-consumed source item mapped to a portable Session command."""

    source_id: str
    command: ActiveTurnSessionCommand

    def __post_init__(self) -> None:
        if self.command.idempotency_key is None:
            raise ValueError("active-Turn command candidates require an idempotency key")

    @property
    def idempotency_key(self) -> str:
        key = self.command.idempotency_key
        if key is None:
            raise RuntimeError("active-Turn command candidate lost its idempotency key")
        return key


class ActiveTurnCommandSource(Protocol):
    """Observe eligible commands and resolve them after Harness decides."""

    async def command_snapshot(self) -> Sequence[ActiveTurnCommandCandidate]: ...

    async def resolve_unmapped_events(self) -> None:
        """Consume source events that cannot form a command in the current context."""
        ...

    async def wait_for_command(
        self,
        admission: ActiveTurnCommandAdmission,
        *,
        awaiting_source_ids: AbstractSet[str],
    ) -> ActiveTurnCommandCandidate:
        """Return the first admissible candidate not in ``awaiting_source_ids``."""
        ...

    async def acknowledge(self, candidate: ActiveTurnCommandCandidate) -> None: ...

    async def reject(
        self,
        candidate: ActiveTurnCommandCandidate,
        result: SessionCommandRejected,
    ) -> None: ...


def determine_active_turn_command_admission(
    inspection: core_protocol.SessionInspection,
) -> ActiveTurnCommandAdmission:
    if any(
        isinstance(action, core_protocol.PendingHookCallAction) and action.hook == "pre_agent_turn"
        for action in inspection.pending_actions
    ):
        return ActiveTurnCommandAdmission.INTERRUPT_ONLY
    return ActiveTurnCommandAdmission.STEER_OR_INTERRUPT


type ContextOnlyEntry = Literal["start", "steer", "context"]
"""How context sent alone enters the Session: it starts a Turn, steers the active one, or only
joins the model context (of the active Turn's next model call, else of the next Turn)."""


def resolve_context_only_entry(
    inspection: core_protocol.SessionInspection, *, intake_closed: bool
) -> ContextOnlyEntry:
    """Choose how a `message/send` of context only enters the Session in its current phase.

    It starts a Turn when none is active, and steers the active one otherwise. A stopping
    Session takes it as model context only, as before context started Turns.
    """

    if intake_closed:
        return "context"
    return "start" if inspection.active_turn_id is None else "steer"


def resolve_send_message_command(
    command: SendMessageCommand,
    inspection: core_protocol.SessionInspection,
) -> StartTurnCommand | SteerTurnCommand | SendMessageCommand | SessionCommandBusy:
    """Choose how a message enters the Session in its current phase.

    Context only stays as sent: it enters every phase the same way.
    """

    if command.content is None:
        return command
    active_turn_id = inspection.active_turn_id
    if active_turn_id is None:
        return StartTurnCommand(
            turn_id=command.new_turn_id,
            content=command.content,
            message_entry_id=command.message_entry_id,
            context_messages=command.context_messages,
            host_context_messages=command.host_context_messages,
            idempotency_key=command.idempotency_key,
            genai_trace_parent=command.genai_trace_parent,
            output_type=command.output_type,
        )
    admission = determine_active_turn_command_admission(inspection)
    if admission == ActiveTurnCommandAdmission.INTERRUPT_ONLY:
        return SessionCommandBusy(turn_id=active_turn_id)
    return SteerTurnCommand(
        turn_id=active_turn_id,
        content=command.content,
        message_entry_id=command.message_entry_id,
        context_messages=command.context_messages,
        host_context_messages=command.host_context_messages,
        idempotency_key=command.idempotency_key,
        output_type=command.output_type,
    )


__all__ = [
    "ActiveTurnCommandAdmission",
    "ActiveTurnCommandCandidate",
    "ActiveTurnCommandSource",
    "ActiveTurnSessionCommand",
    "ContextOnlyEntry",
    "determine_active_turn_command_admission",
    "resolve_context_only_entry",
    "resolve_send_message_command",
]
