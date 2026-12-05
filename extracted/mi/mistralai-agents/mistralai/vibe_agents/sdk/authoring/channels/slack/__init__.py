"""The built-in Slack inbounds, for your own Slack app: ``mistralai.agents.experimental.channels.slack``.

- inbounds: ``Mentions``, ``DirectMessages``, ``Messages``, ``ChannelMessages``, ``SlashCommands``, ``Reactions``;
- their typed events: ``Mention``, ``DirectMessage``, ``Message``, ``ChannelMessage``, ``SlashCommand``, ``Reaction``;
- ``keys``: session keys, such as ``slack.keys.thread``;
- ``fixtures``: mock events, for tests.
"""

from . import fixtures, keys
from .events import ChannelMessage, DirectMessage, Mention, Message, Reaction, SlackEvent, SlashCommand
from .inbounds import ChannelMessages, DirectMessages, Mentions, Messages, Reactions, SlashCommands

__all__ = [
    "ChannelMessage",
    "ChannelMessages",
    "DirectMessage",
    "DirectMessages",
    "Mention",
    "Mentions",
    "Message",
    "Messages",
    "Reaction",
    "Reactions",
    "SlackEvent",
    "SlashCommand",
    "SlashCommands",
    "fixtures",
    "keys",
]
