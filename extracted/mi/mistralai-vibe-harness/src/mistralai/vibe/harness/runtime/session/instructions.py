"""Session instructions held by key, for every host that serves them.

Each host builds its Runtime command with `build_instructions_command()` and reads the
Runtime's answer with `read_instructions_result()`, so the hosts keep only identity,
transport and error reporting. The Runtime applies the instructions a Session starts with,
as upserts, when it creates the Session; a restored Session keeps the live ones Core saved.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal, Protocol

from ...core import protocol as core_protocol
from .commands import (
    AgentMessageAccepted,
    InstructionsCommand,
    SessionCommandAccepted,
    SessionCommandBusy,
    SessionCommandRejected,
    SessionCommandResult,
)


class KeyedInstructionsLike(Protocol):
    """Instructions under a key, such as the Session API's `KeyedInstructions`."""

    @property
    def key(self) -> str: ...

    @property
    def content(self) -> str: ...


@dataclass(frozen=True, slots=True)
class InstructionsRefusal:
    """Why the Session applied no instructions change.

    `rejected` is final for this change, such as instructions that do not fit; `busy` means
    the same change may succeed later.
    """

    kind: Literal["rejected", "busy"]
    message: str
    code: str | None = None


def build_instructions_command(
    key: str, content: str | None, *, idempotency_key: str | None
) -> InstructionsCommand:
    """The Runtime command that sets `content` under `key`, or removes the key when `content`
    is None, identified by `idempotency_key`.

    Raises `pydantic.ValidationError` for a key or content Core refuses, so every host refuses
    the same changes before they reach the Session.
    """
    change: core_protocol.InstructionsUpsertEvent | core_protocol.InstructionsDeleteEvent = (
        core_protocol.InstructionsDeleteEvent(key=key)
        if content is None
        else core_protocol.InstructionsUpsertEvent(key=key, content=content)
    )
    return InstructionsCommand(change=change, idempotency_key=idempotency_key)


def start_instructions_changes(
    instructions: Iterable[KeyedInstructionsLike],
) -> list[core_protocol.InstructionsUpsertEvent]:
    """The upserts that apply a Session start's instructions, in their order."""
    return [
        core_protocol.InstructionsUpsertEvent(key=entry.key, content=entry.content)
        for entry in instructions
    ]


def read_instructions_result(result: SessionCommandResult) -> InstructionsRefusal | None:
    """None when the Runtime applied the change, or answered its key before, else why it did not.

    A key the Runtime answered before replays that answer, whatever the change (ADR 0049).
    """
    if isinstance(result, SessionCommandAccepted):
        return None
    if isinstance(result, SessionCommandBusy):
        return InstructionsRefusal(kind="busy", message="The Session cannot take instructions yet")
    if isinstance(result, AgentMessageAccepted):
        raise RuntimeError("An instructions command returned agent-message admission")
    return _read_rejection(result)


def _read_rejection(result: SessionCommandRejected) -> InstructionsRefusal:
    rejection = result.rejection
    if isinstance(rejection, core_protocol.InvalidCommandRejection):
        return InstructionsRefusal(
            kind="rejected", message=rejection.error.message, code=rejection.error.code
        )
    if isinstance(
        rejection, core_protocol.InvalidStateRejection | core_protocol.QueueFullRejection
    ):
        return InstructionsRefusal(
            kind="busy",
            message=f"The Session cannot take instructions now: {rejection.model_dump_json()}",
        )
    return InstructionsRefusal(kind="rejected", message=rejection.model_dump_json())


__all__ = [
    "InstructionsRefusal",
    "KeyedInstructionsLike",
    "build_instructions_command",
    "read_instructions_result",
    "start_instructions_changes",
]
