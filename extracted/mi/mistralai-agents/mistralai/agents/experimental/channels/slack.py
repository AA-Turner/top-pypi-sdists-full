"""The built-in Slack inbounds, for your own Slack app.

Point your Slack app's Event Subscriptions (and its slash commands) at a Triggers webhook, then declare what the agent
takes from it:

```python
from mistralai.agents.experimental import channels
from mistralai.agents.experimental.channels import slack

webhook = channels.Webhook(id="...")
agent = agents.Agent(
    ...,
    channels=channels.Channels(inbounds=[slack.Mentions(webhook=webhook), slack.Messages(webhook=webhook)]),
)
```

Each human message reaches one built-in: ``Mentions`` takes the messages that mention your app, ``DirectMessages``
the DMs, ``ChannelMessages`` the other messages that start a thread or stand alone, and ``Messages`` the other
thread replies. ``slack.keys`` names the
session keys, and ``slack.fixtures`` builds mock events for tests.

**Who can send events.** Anyone who can reach your app: the members and guests of its workspace and, in a Slack Connect
channel the app is in, the people of the other organization. The built-ins do not check who wrote: each event they take
starts or continues a session that runs as the agent's service account, with its tools and connectors. To limit who can
prompt the agent, check ``event.user`` in the handler:

```python
ALLOWED = {"U0123ABCD", "U0456EFGH"}


class TeamMentions(slack.Mentions):
    async def on_mention(self, ctx, event: slack.Mention) -> None:
        if event.user not in ALLOWED:
            return  # dropped: no turn
        await super().on_mention(ctx, event)
```

**Reply with your app's bot token.** A reply posted with a person's token, for example through a Slack connector that
acts as its user, comes back as that person's message, and the agent answers itself. The built-ins drop such a reply
only when your own app posted it.

This module is experimental: a minor release may change it.
"""

from mistralai.agents import _silence

# A direct import bypasses the parent packages' lazy `__getattr__`, so it imports through `sdk_imports()` too.
with _silence.sdk_imports():
    from mistralai.vibe_agents.sdk.authoring.channels.slack import (
        ChannelMessage,
        ChannelMessages,
        DirectMessage,
        DirectMessages,
        Mention,
        Mentions,
        Message,
        Messages,
        Reaction,
        Reactions,
        SlackEvent,
        SlashCommand,
        SlashCommands,
        fixtures,
        keys,
    )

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
