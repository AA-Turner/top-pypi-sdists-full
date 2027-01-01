"""Replace secret values with references by name before each model request.

A stored secret (the license or the model provider key) can reach the model
through a chat message, a project file a tool read, or any other tool result.
Copilot agents register this capability so the provider only ever sees a
reference such as ``${OPENAI_API_KEY}``.

The capability writes the processed messages back into the run's history, so
the stored rows of a finished turn's tool calls, tool results and replies hold
the references as well. A stopped turn's messages get them where the turn is
saved. The stored user row is built from the request text, not from the
run's history, so this module does not cover it.
"""

from __future__ import annotations

import dataclasses
from typing import Any

from pydantic import BaseModel

try:
    from pydantic_ai import RunContext
    from pydantic_ai.capabilities import AbstractCapability
    from pydantic_ai.capabilities.abstract import CapabilityOrdering
    from pydantic_ai.messages import ModelMessage, ModelRequest
    from pydantic_ai.models import ModelRequestContext, ModelRequestParameters
except ImportError as exc:
    raise ImportError(
        "pydantic-ai-slim is required for Copilot v2. "
        "Install with: pip install rasa-pro[copilot-v2]"
    ) from exc

from rasa.utils.secret_masking import (
    secrets_to_references,
    secrets_to_references_in_data,
)

# Every request and response part keeps its text in one of these fields:
# prompts, tool results and model output in `content`, tool calls in `args`.
_TEXT_FIELDS = ("content", "args")


@dataclasses.dataclass
class SecretReferences(AbstractCapability[Any]):
    """Replace secret values with references in every model request.

    Instructions travel to the model apart from the message history, so a
    history processor alone would let them through. This rewrites both.
    """

    def get_ordering(self) -> CapabilityOrdering:
        """Run after every other capability has shaped the request."""
        return CapabilityOrdering(position="innermost")

    async def before_model_request(
        self,
        ctx: RunContext[Any],
        request_context: ModelRequestContext,
    ) -> ModelRequestContext:
        """Replace secrets in the request, its instructions and the run's history.

        `request_context.messages` is a copy of the history, so the run's
        history (`ctx.messages`) gets the same replacement messages; otherwise
        a stored thread would keep the secret values.
        """
        sent = request_context.messages
        processed = replace_secrets_with_references(sent)
        processed_by_sent_id = {
            id(sent_message): processed_message
            for sent_message, processed_message in zip(sent, processed)
        }
        # An outer capability may have rewritten the request's copy, so a
        # history message missing from it is processed on its own.
        ctx.messages[:] = [
            processed_by_sent_id[id(message)]
            if id(message) in processed_by_sent_id
            else _message_with_references(message)
            for message in ctx.messages
        ]
        request_context.messages = processed
        request_context.model_request_parameters = _parameters_with_references(
            request_context.model_request_parameters
        )
        return request_context

    @classmethod
    def get_serialization_name(cls) -> str | None:
        """Opt out of spec-based construction, like the built-in capabilities."""
        return None


def build_secret_references_capability() -> SecretReferences:
    """Return the capability that replaces secrets in every model request."""
    return SecretReferences()


def replace_secrets_with_references(
    messages: list[ModelMessage],
) -> list[ModelMessage]:
    """Return `messages` with every secret value replaced by `${NAME}`.

    Messages and parts without a secret are returned as they are; only those
    that held one are copied.
    """
    return [_message_with_references(message) for message in messages]


def _message_with_references(message: ModelMessage) -> ModelMessage:
    parts = [_part_with_references(part) for part in message.parts]
    changes: dict[str, Any] = {}
    if any(new is not old for new, old in zip(parts, message.parts)):
        changes["parts"] = parts
    if isinstance(message, ModelRequest) and message.instructions:
        instructions = secrets_to_references(message.instructions)
        if instructions != message.instructions:
            changes["instructions"] = instructions
    return dataclasses.replace(message, **changes) if changes else message


def _parameters_with_references(
    parameters: ModelRequestParameters,
) -> ModelRequestParameters:
    if not parameters.instruction_parts:
        return parameters
    instruction_parts = [
        _part_with_references(part) for part in parameters.instruction_parts
    ]
    if all(
        new is old for new, old in zip(instruction_parts, parameters.instruction_parts)
    ):
        return parameters
    return dataclasses.replace(parameters, instruction_parts=instruction_parts)


def _part_with_references(part: Any) -> Any:
    changes: dict[str, Any] = {}
    for field_name in _TEXT_FIELDS:
        value = getattr(part, field_name, None)
        if value is None:
            continue
        replaced = _value_with_references(value)
        if replaced is not value:
            changes[field_name] = replaced
    return dataclasses.replace(part, **changes) if changes else part


def _value_with_references(value: Any) -> Any:
    """Return `value` with secrets replaced, or `value` itself if it has none.

    Strings are replaced inside nested dicts and lists; other values, such as
    images, pass through. A pydantic model, which the file tools return, is
    dumped to plain data first, and that data replaces it only when it held a
    secret.
    """
    data = value.model_dump(mode="json") if isinstance(value, BaseModel) else value
    replaced = secrets_to_references_in_data(data)
    return replaced if replaced != data else value
