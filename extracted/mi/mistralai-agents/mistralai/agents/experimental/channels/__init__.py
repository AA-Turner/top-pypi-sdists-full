"""Channels: the events an agent receives from a webhook, and which session each one reaches.

Declare inbounds with ``Agent(channels=channels.Channels(inbounds=[...]))``. ``agents serve`` and ``agents deploy``
register them; the platform then starts or continues a session for each event, as the agent's service account, and
the inbound's handler turns the event into a prompt or drops it. A session adds inbounds of its own, whose rule is
``channels.this_session()``, with ``ctx.session.channels.inbounds.add(...)`` in a tool or a hook.

Outbounds are where a session's events go, such as a Slack thread: declare them with
``channels.Channels(outbounds=[...])``, and a session changes its own with ``ctx.session.channels.outbounds``. An
outbound can post a card for each approval; when its class sets ``interactive``, a click on the card answers it.

This module is experimental: a minor release may change it. Importing it gives no warning; ``Agent(channels=...)``
warns ``ExperimentalWarning`` once per process.
"""

from mistralai.agents import _silence

# A direct `import mistralai.agents.experimental.channels` bypasses the parent packages'
# lazy `__getattr__`, so it imports through `sdk_imports()` here too.
with _silence.sdk_imports():
    from mistralai.agents.experimental.channels import fixtures, github, slack, testing
    from mistralai.vibe_agents.sdk.authoring.channels import (
        CallbackAnswer,
        CallbackCard,
        CallbackEvent,
        ChannelError,
        ChannelErrorCode,
        Channels,
        Inbound,
        InboundContext,
        InboundError,
        InboundEvent,
        InboundSession,
        InboundState,
        Interactive,
        Key,
        Outbound,
        OutboundContext,
        OutboundError,
        OutboundState,
        SessionChannels,
        SessionInbounds,
        SessionOutbounds,
        SessionRule,
        Subscription,
        Webhook,
        key,
        literal,
        new_session,
        per,
        this_session,
    )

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
    "fixtures",
    "github",
    "key",
    "literal",
    "new_session",
    "per",
    "slack",
    "testing",
    "this_session",
]
