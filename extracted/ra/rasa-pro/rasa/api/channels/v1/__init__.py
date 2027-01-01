"""Mantle channel contract — version 1.

Public surface for custom input and output channels.

Publishing this package under ``rasa.api.channels.v1`` is enough for the
versioning framework to discover it — no registration call is required.
Connectors a builder can subclass live in sibling modules, for example
``rasa.api.channels.v1.rest.RestInput`` and
``rasa.api.channels.v1.twilio.TwilioInput``. Subclass ``InputChannel`` or that
builtin and override the method you want to change.
"""

from __future__ import annotations

from rasa.api.channels._response import ResponseWriter
from rasa.api.channels.v1.base import InputChannel, OutputChannel
from rasa.api.channels.v1.collector import CollectingOutputChannel
from rasa.api.channels.v1.types import (
    ChannelSettings,
    OnNewMessageType,
    OutputDeliveryResult,
    UserMessage,
)

__all__ = [
    "ChannelSettings",
    "CollectingOutputChannel",
    "InputChannel",
    "OnNewMessageType",
    "OutputChannel",
    "OutputDeliveryResult",
    "ResponseWriter",
    "UserMessage",
]
