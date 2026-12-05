"""Harness-typed inputs of the message Workflow Updates.

Their Update names and verdicts are in ``commands``. Kept out of the package ``__init__``, which
imports no Harness module.
"""

from typing import Annotated, Self, assert_never
from uuid import UUID

from pydantic import BaseModel, Field, JsonValue, model_validator

from mistralai.vibe.harness.app_server.session.models.common import EncryptedValue, HistoryEntryId, OutputType
from mistralai.vibe_agents.session_workflow.commands import (
    DELETE_INSTRUCTIONS_UPDATE_NAME,
    UPSERT_INSTRUCTIONS_UPDATE_NAME,
)
from mistralai.vibe_agents.session_workflow.inputs import WorkflowUserMessage


class _UserMessageUpdateInput(WorkflowUserMessage):
    """A message Update's user message: the Harness user-message procedure params without
    ``session_id`` and ``idempotency_key``, plus ``source`` and ``metadata``."""

    message_entry_id: HistoryEntryId | None = None
    # The surface that sent the message.
    source: str


class _ContextOrMessageUpdateInput(_UserMessageUpdateInput):
    """A message Update that may carry ``context_messages`` alone, without a message."""

    # Optional here: a start always carries a message.
    message: list[dict[str, JsonValue]] | None = Field(default=None, min_length=1)  # type: ignore[assignment]

    @model_validator(mode="after")
    def _require_input(self) -> Self:
        if self.message is None and not self.context_messages:
            raise ValueError("A message needs content or a context message")
        if self.message is None and self.message_entry_id is not None:
            raise ValueError("Only a message with content names an entry")
        return self

    @property
    def context_only(self) -> bool:
        return self.message is None


class SendMessageInput(_ContextOrMessageUpdateInput):
    """Input of ``send_message``: start a Turn, or steer the running one.

    The Workflow derives the command id and any new Turn id from the Session and
    ``idempotency_key``, so a retry with the same key names the same message. The Workflow names
    the user message entry the same way, unless ``message_entry_id`` is set.

    Without ``message``, it carries ``context_messages`` only and names no entry: it starts a
    Turn while the Session is idle and steers the running Turn. An empty ``message`` is refused,
    as the Session API refuses it.
    """

    idempotency_key: str = Field(min_length=1)
    # The format of the Turn the message starts. A steer accepts no format or the running Turn's.
    # Omitted when None, so a message without one keeps its old Update payload.
    output_type: OutputType | EncryptedValue | None = Field(default=None, exclude_if=lambda value: value is None)


class StartTurnInput(_UserMessageUpdateInput):
    """Input of ``start_turn``: start a Turn, only while none runs.

    ``command_id`` names the Turn, and the message entry unless ``message_entry_id`` is set. The
    caller derives it with ``sdk_command_id``, so the route and the ``/commands`` fallback name
    one command.
    """

    command_id: UUID
    # Every agent model call of the Turn answers with JSON that follows it. Omitted when None.
    output_type: OutputType | EncryptedValue | None = Field(default=None, exclude_if=lambda value: value is None)


class SteerTurnInput(_ContextOrMessageUpdateInput):
    """Input of ``steer_turn``: steer ``expected_turn_id``, only while it is the active Turn.

    ``command_id`` names the message entry unless ``message_entry_id`` is set, derived as for
    ``StartTurnInput``.

    Without ``message``, it carries ``context_messages`` only and names no entry: they never
    start or extend a Turn. While ``expected_turn_id`` runs, its model reads them at its next
    call, or the next Turn's first call when it ends first; otherwise they wait for the next Turn
    instead of being refused as stale.
    """

    command_id: UUID
    expected_turn_id: str = Field(min_length=1)


type MessageUpdateInput = SendMessageInput | StartTurnInput | SteerTurnInput


class _InstructionsUpdateInput(BaseModel):
    # The Workflow derives the command id from the Session and this key, so a retry with the same
    # key replays the first answer without applying the change again (ADR 0038).
    idempotency_key: str = Field(min_length=1)
    # Core checks the key and the content, so a key it refuses reads as a rejected change rather
    # than an undecodable Update.
    key: str = Field(min_length=1)
    # The surface that sent the change. Not part of what the change does, so a retry from another surface replays.
    source: str


class UpsertInstructionsInput(_InstructionsUpdateInput):
    """Input of ``upsert_instructions``: set the instructions held under ``key``.

    In an encrypted Session, ``content`` is an ``EncryptedValue`` that holds the JSON of the text. That form
    is experimental: a minor release can change it without a compatibility path.
    """

    content: Annotated[str, Field(min_length=1)] | EncryptedValue


class DeleteInstructionsInput(_InstructionsUpdateInput):
    """Input of ``delete_instructions``: remove the instructions held under ``key``."""


type InstructionsUpdateInput = UpsertInstructionsInput | DeleteInstructionsInput


def instructions_update_name(instructions: InstructionsUpdateInput) -> str:
    """The Workflow Update that carries ``instructions``."""

    match instructions:
        case UpsertInstructionsInput():
            return UPSERT_INSTRUCTIONS_UPDATE_NAME
        case DeleteInstructionsInput():
            return DELETE_INSTRUCTIONS_UPDATE_NAME
        case _:
            assert_never(instructions)


__all__ = [
    "DeleteInstructionsInput",
    "InstructionsUpdateInput",
    "MessageUpdateInput",
    "SendMessageInput",
    "StartTurnInput",
    "SteerTurnInput",
    "UpsertInstructionsInput",
    "instructions_update_name",
]
