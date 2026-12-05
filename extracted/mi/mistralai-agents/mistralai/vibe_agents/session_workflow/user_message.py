"""The user message of a Workflow input, as Harness types.

Like ``update_inputs``, kept out of the package ``__init__``, which imports no Harness module.
"""

from typing import Annotated

from pydantic import AfterValidator, JsonValue, TypeAdapter

from mistralai.vibe.harness.app_server.session import (
    ContentBlock,
    ContextMessage,
    MessageSendInput,
    UserMessageInput,
)
from mistralai.vibe.harness.app_server.session.models.content import refuse_unsupported_blocks
from mistralai.vibe_agents.session_workflow.inputs import WorkflowUserMessage

# A reader keeps a block it cannot run; a message to run must not hold one.
_RUNNABLE_BLOCKS: TypeAdapter[list[ContentBlock]] = TypeAdapter(
    Annotated[list[ContentBlock], AfterValidator(refuse_unsupported_blocks)]
)


def message_json(user_message: UserMessageInput | MessageSendInput) -> list[dict[str, JsonValue]]:
    """Return the message's blocks; none for a ``message/send`` of context only."""

    return [block.model_dump(mode="json", exclude_none=True) for block in user_message.message or []]


def context_messages_json(user_message: UserMessageInput | MessageSendInput) -> list[dict[str, JsonValue]]:
    return [context.model_dump(mode="json", exclude_none=True) for context in user_message.context_messages]


def read_user_message(user_message: WorkflowUserMessage) -> tuple[list[ContentBlock], list[ContextMessage]]:
    """Return the message's content blocks and context messages.

    Raise ``pydantic.ValidationError`` for a block this Worker cannot read.
    """

    # A ``send_message`` of context only has no message.
    blocks = _RUNNABLE_BLOCKS.validate_python(user_message.message or [])
    context_messages = [ContextMessage.model_validate(context) for context in user_message.context_messages]
    return blocks, context_messages


__all__ = ["context_messages_json", "message_json", "read_user_message"]
