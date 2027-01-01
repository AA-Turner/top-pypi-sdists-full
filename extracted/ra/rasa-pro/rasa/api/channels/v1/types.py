"""Mantle-owned types for the channel public surface."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Awaitable, Callable

from pydantic import BaseModel, ConfigDict, Field

from rasa.shared.constants import DEFAULT_SENDER_ID

if TYPE_CHECKING:
    from rasa.api.channels.v1.base import OutputChannel
    from rasa.shared.core.events import Event


class ChannelSettings(BaseModel):
    """Connection settings for a Mantle input channel.

    Custom channels and builtins read keys from ``params``.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    params: dict[str, Any] = Field(default_factory=dict)


@dataclass
class OutputDeliveryResult:
    """Result returned by output channels after delivering a bot response."""

    events: list[Event] = field(default_factory=list)
    failed: bool = False

    def __bool__(self) -> bool:
        """Return whether the result contains any delivery signal."""
        return self.failed or bool(self.events)

    def extend(self, other: OutputDeliveryResult | None) -> None:
        """Merge another delivery result into this result."""
        if not other:
            return

        self.events.extend(other.events)
        self.failed = self.failed or other.failed


class UserMessage:
    """Represents an incoming message and its delivery channel."""

    def __init__(
        self,
        text: str | None = None,
        output_channel: OutputChannel | None = None,
        sender_id: str | None = None,
        parse_data: dict[str, Any] | None = None,
        input_channel: str | None = None,
        message_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        is_voice: bool = False,
        dtmf_field_name: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Create a user message for channel handling."""
        self.text = text.strip() if text else text

        if message_id is not None:
            self.message_id = str(message_id)
        else:
            self.message_id = uuid.uuid4().hex

        if output_channel is not None:
            self.output_channel = output_channel
        else:
            from rasa.api.channels.v1.collector import CollectingOutputChannel

            self.output_channel = CollectingOutputChannel()

        if sender_id is not None:
            self.sender_id = str(sender_id)
        else:
            self.sender_id = DEFAULT_SENDER_ID

        self.input_channel = input_channel
        self.is_voice = is_voice
        self.dtmf_field_name = dtmf_field_name
        self.parse_data = parse_data
        self.metadata = metadata
        self.headers = kwargs.get("headers", None)


OnNewMessageType = Callable[[UserMessage], Awaitable[Any]]

__all__ = [
    "ChannelSettings",
    "OnNewMessageType",
    "OutputDeliveryResult",
    "UserMessage",
]
