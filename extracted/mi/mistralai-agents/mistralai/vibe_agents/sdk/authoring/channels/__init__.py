"""Channels: the events an agent receives from Slack, GitHub or any webhook, the session each reaches, and where a
session's events go.

Experimental: ``mistralai.agents.experimental.channels`` is the public name.
"""

from .declaration import Channels
from .errors import ChannelError, ChannelErrorCode, InboundError, OutboundError
from .inbound import (
    Inbound,
    InboundContext,
    InboundEvent,
    InboundSession,
    InboundState,
    Subscription,
    Webhook,
    literal,
)
from .outbound import CallbackAnswer, CallbackCard, CallbackEvent, Interactive, Outbound, OutboundContext, OutboundState
from .rules import Key, SessionRule, key, new_session, per, this_session
from .session_inbounds import SessionChannels, SessionInbounds
from .session_outbounds import SessionOutbounds

__all__ = [
    "CallbackAnswer",
    "CallbackCard",
    "CallbackEvent",
    "ChannelError",
    "ChannelErrorCode",
    "Channels",
    "Inbound",
    "InboundContext",
    "InboundError",
    "InboundEvent",
    "InboundSession",
    "InboundState",
    "Interactive",
    "Key",
    "Outbound",
    "OutboundContext",
    "OutboundError",
    "OutboundState",
    "SessionChannels",
    "SessionInbounds",
    "SessionOutbounds",
    "SessionRule",
    "Subscription",
    "Webhook",
    "key",
    "literal",
    "new_session",
    "per",
    "this_session",
]
