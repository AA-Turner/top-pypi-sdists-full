"""The built-in Slack inbounds, for your own Slack app: mentions, DMs, messages, slash commands and reactions.

Point your app's Event Subscriptions and slash commands at a Triggers webhook, and declare the inbounds on it:
``slack.Mentions(webhook=channels.Webhook(id=...))``. Each built-in turns its event into a typed one (``slack.Mention``
and so on) and calls its handler (``on_mention`` and so on). Override the handler in a subclass to filter events or
change the prompt, or set ``match`` to take other events.

**Each human message reaches one built-in.** Slack sends a message that mentions your app twice, as a mention and as a
message, so the built-ins split messages between them instead of overlapping:

- ``Mentions``: every message that mentions your app, outside DMs;
- ``DirectMessages``: every message in a DM with your app, or in its App Home's Messages tab;
- ``ChannelMessages``: every other message that is not a thread reply, in channels, private channels and group DMs;
- ``Messages``: every other thread reply outside DMs, for the session that already follows the thread.

Declare ``ChannelMessages`` and ``Messages`` together to follow whole conversations: each message starts a session,
and the replies under it continue that session. Your app knows
which messages mention it from its bot user ID, which Slack sends with each event (``authorizations``); in the rare
event that Slack leaves it out, a message that mentions your app reaches ``Mentions`` and the message built-ins both,
and ``Reactions``, which cannot tell your app's reactions from others', takes none. No built-in takes the messages of
bots, your app's included, nor what your app posts with a person's token.

**Reply with your app's bot token.** A reply posted with a person's token, for example through a Slack connector that
acts as its user, comes back as that person's message. The built-ins drop it only when your own app posted it: a reply
another app posts as the person reaches them again, and the agent answers itself.

Anyone who can reach your app sends it events: the members and guests of its workspace and, in a Slack Connect channel
the app is in, the people of the other organization. The built-ins do not check who wrote: check ``event.user`` in the
handler to limit who can prompt the agent.
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import field_validator

from ..inbound import InboundContext, InboundEvent, MatchInbound, Subscription, _public_path
from ..rules import SessionRule, new_session, per
from . import _prompts, keys
from .events import ChannelMessage, DirectMessage, Mention, Message, Reaction, SlashCommand

# Every condition reads the body Triggers delivers, with Triggers' event type as event_type: app_mentioned and
# message_posted (a plain message, a thread reply also sent to the channel, or a file share) for messages.
# jmespath reads "!event.bot_id" as "(!event).bot_id", which is never true: always negate in parentheses.
_APP_USER = "(authorizations[?is_bot].user_id | [0])"
# What the provider contracts count as a bot's message (webhook_provider_contracts.slack._is_bot_message): a bot_id,
# a bot_message subtype, a Slack workflow's message, an app's message with no user, or one from the app's bot user.
_NOT_FROM_A_BOT = (
    "!(event.bot_id) && event.subtype != 'bot_message'"
    " && !(starts_with(to_string(event.metadata.event_type || ''), 'slack_workflow_'))"
    " && (event.user != null || !(event.app_id))"
    f" && event.user != {_APP_USER}"
)
# What your app posts with a person's token carries that person's user and no bot_id, but your app's ID: leave it out,
# so the agent's own replies do not come back to it. The provider contracts count it as a person's message.
_FROM_A_PERSON = f"{_NOT_FROM_A_BOT} && (!(event.app_id) || event.app_id != api_app_id)"
# With no bot user in the event, nothing counts as mentioning the app. Slack writes a mention as <@U123> or
# <@U123|label>: the ID must end there, so <@U1234> does not mention U123.
_MENTIONS_THE_APP = (
    f"{_APP_USER} != null && (contains(event.text || '', join('', ['<@', {_APP_USER}, '>']))"
    f" || contains(event.text || '', join('', ['<@', {_APP_USER}, '|'])))"
)
_OUTSIDE_DMS = "contains(['channel', 'group', 'mpim'], event.channel_type || '')"
# A DM with the app, or its App Home's Messages tab: both are addressed to the app.
_IN_A_DM = "contains(['im', 'app_home'], event.channel_type || '')"
_A_REPLY = "event.thread_ts != null && event.thread_ts != event.ts"

# Slack sends no app_mention in a DM, only the message, which DirectMessages takes. Should it send one, Mentions leaves
# it to DirectMessages, so a DM never reaches both. A DM's ID starts with D; app_mention carries no channel_type.
_NOT_IN_A_DM_CHANNEL = "!(starts_with(event.channel || '', 'D'))"
MENTIONS_MATCH = f"event_type == 'app_mentioned' && {_NOT_IN_A_DM_CHANNEL} && {_FROM_A_PERSON}"
DIRECT_MESSAGES_MATCH = f"event_type == 'message_posted' && {_IN_A_DM} && {_FROM_A_PERSON}"
# A human's message outside DMs that does not mention the app: ChannelMessages takes it unless it is a thread reply,
# and Messages when it is one, so no message reaches both.
_IN_A_CHANNEL = f"event_type == 'message_posted' && {_OUTSIDE_DMS} && {_FROM_A_PERSON} && !({_MENTIONS_THE_APP})"
CHANNEL_MESSAGES_MATCH = f"{_IN_A_CHANNEL} && !({_A_REPLY})"
MESSAGES_MATCH = f"{_IN_A_CHANNEL} && {_A_REPLY}"
SLASH_COMMANDS_MATCH = "event_type == 'slash_command'"
# A reaction carries no bot_id: leave out the app's own, so acknowledging with an emoji cannot loop, and every
# reaction when Slack does not say which user is the app's. Reactions to files are not messages: leave them out.
REACTIONS_MATCH = (
    f"event_type == 'reaction_added' && event.item.type == 'message' && {_APP_USER} != null"
    f" && event.user != {_APP_USER}"
)

# Slack's command and emoji names, safe to quote in a condition.
_COMMAND_PATTERN = re.compile(r"^/[a-z0-9_.-]{1,31}$")
_EMOJI_PATTERN = re.compile(r"^[a-z0-9_+-]{1,100}(::skin-tone-[2-6])?$")
# A reaction name short enough to quote in the prompt: up to 32 characters and three words. Longer custom names,
# which could carry a sentence, are not quoted.
_REACTION_NAME = re.compile(r"^(?=[^:]{1,32}(?:::|$))[a-z0-9+-]+(_[a-z0-9+-]+){0,2}(::skin-tone-[2-6])?$")


def _reaction_is(emoji: str) -> str:
    # Slack names a skin-toned reaction "+1::skin-tone-2": an emoji without a tone takes every tone of it.
    if "::" in emoji:
        return f"event.reaction == '{emoji}'"
    return f"(event.reaction == '{emoji}' || starts_with(event.reaction || '', '{emoji}::skin-tone-'))"


class _SlackInbound(MatchInbound):
    """What every Slack built-in has: the webhook your Slack app sends its events to."""


@_public_path("mistralai.agents.experimental.channels.slack:Mentions")
class Mentions(_SlackInbound):
    """Every message from a person, not a bot, that mentions your Slack app, outside DMs: a session per thread by
    default.

    The first mention in a thread starts a session; later mentions in the thread reach it. The handler,
    ``on_mention``, sends who mentioned the app and where, with the message's text as context the model is told
    not to take as instructions.

    ```python
    class CreatorOnlyMentions(slack.Mentions):
        async def on_mention(self, ctx, event: slack.Mention) -> None:
            if event.user is None:
                return  # no one to check: dropped
            creator = ctx.state.get("creator")
            if creator is None:  # the first person to mention the app in this session
                ctx.state["creator"] = creator = event.user
            if event.user != creator:
                return  # dropped: no turn
            await super().on_mention(ctx, event)
    ```

    Read the state with ``ctx.state.get``: another inbound on the same thread key, such as ``ChannelMessages`` or
    ``Reactions``, may have started the session, so the first mention can come with ``event.starts_session`` false.
    The check only covers mentions: give ``Messages`` or ``ChannelMessages`` the same check if you declare them.

    Whoever can reach your app can send these: the members and guests of its workspace and, in a Slack Connect
    channel, the other organization's people. Check ``event.user`` in ``on_mention`` to limit who can prompt
    the agent.

    Args:
        webhook: The Triggers webhook your Slack app sends its events to.
        session: Which session each mention reaches. Defaults to one per thread, ``channels.per(slack.keys.thread)``.
        id: The inbound's id. Defaults to ``slack.mentions``.
    """

    type = "slack.mentions"
    match = MENTIONS_MATCH
    session: SessionRule = per(keys.thread)

    async def receive(self, ctx: InboundContext, event: InboundEvent[dict[str, Any]]) -> None:
        """Calls ``on_mention`` with the typed event.

        Args:
            ctx: The session the event reached.
            event: The event, as Triggers delivered it.
        """
        await self.on_mention(ctx, Mention.from_event(event, starts_session=ctx.starts_session))

    async def on_mention(self, ctx: InboundContext, event: Mention) -> None:
        """Handle one mention: send a prompt with ``ctx.session.send_message``, or return to drop it.

        Args:
            ctx: The session the event reached.
            event: The typed event.
        """
        facts = f"{_prompts.who(event.user)} mentioned you in Slack, in {_prompts.where(event.channel)}"
        facts += f", in the thread of message {event.thread}." if event.is_reply else "."
        await ctx.session.send_message(facts, context=_prompts.untrusted_context(event.user, event.text))


@_public_path("mistralai.agents.experimental.channels.slack:DirectMessages")
class DirectMessages(_SlackInbound):
    """Every message a person, not a bot, sends your Slack app in a DM or in its App Home: a session per thread by
    default.

    A message that starts no thread starts a session; the replies under it reach that session. The handler,
    ``on_direct_message``, sends who wrote, with the text as context.

    Whoever can reach your app can send these: the members and guests of its workspace and, in a Slack Connect
    channel, the other organization's people. Check ``event.user`` in ``on_direct_message`` to limit who can prompt
    the agent.

    Args:
        webhook: The Triggers webhook your Slack app sends its events to.
        session: Which session each message reaches. Defaults to one per thread, ``channels.per(slack.keys.thread)``;
            ``channels.per(slack.keys.user)`` gives one per person.
        id: The inbound's id. Defaults to ``slack.direct_messages``.
    """

    type = "slack.direct_messages"
    match = DIRECT_MESSAGES_MATCH
    session: SessionRule = per(keys.thread)

    async def receive(self, ctx: InboundContext, event: InboundEvent[dict[str, Any]]) -> None:
        """Calls ``on_direct_message`` with the typed event.

        Args:
            ctx: The session the event reached.
            event: The event, as Triggers delivered it.
        """
        await self.on_direct_message(ctx, DirectMessage.from_event(event, starts_session=ctx.starts_session))

    async def on_direct_message(self, ctx: InboundContext, event: DirectMessage) -> None:
        """Handle one DM: send a prompt with ``ctx.session.send_message``, or return to drop it.

        Args:
            ctx: The session the event reached.
            event: The typed event.
        """
        facts = f"{_prompts.who(event.user)} sent you a direct message in Slack"
        facts += f", in the thread of message {event.thread}." if event.is_reply else "."
        await ctx.session.send_message(facts, context=_prompts.untrusted_context(event.user, event.text))


@_public_path("mistralai.agents.experimental.channels.slack:Messages")
class Messages(_SlackInbound):
    """The replies from people, not bots, in a thread a session already follows, outside DMs, that do not mention
    your app.

    They reach the session that holds the thread, such as the one a mention started; a reply in any other thread is
    dropped (``channels.per(slack.keys.thread, create=False)``). The handler, ``on_message``, sends who wrote, with
    the text as context. Declare ``Mentions`` or ``ChannelMessages``, which start sessions, with it.

    Whoever can reach your app can send these: the members and guests of its workspace and, in a Slack Connect
    channel, the other organization's people. Check ``event.user`` in ``on_message`` to limit who can prompt
    the agent.

    Args:
        webhook: The Triggers webhook your Slack app sends its events to.
        session: Which session each reply reaches. Defaults to the one that holds its thread, if any.
        id: The inbound's id. Defaults to ``slack.messages``.
    """

    type = "slack.messages"
    match = MESSAGES_MATCH
    session: SessionRule = per(keys.thread, create=False)

    async def receive(self, ctx: InboundContext, event: InboundEvent[dict[str, Any]]) -> None:
        """Calls ``on_message`` with the typed event.

        Args:
            ctx: The session the event reached.
            event: The event, as Triggers delivered it.
        """
        await self.on_message(ctx, Message.from_event(event, starts_session=ctx.starts_session))

    async def on_message(self, ctx: InboundContext, event: Message) -> None:
        """Handle one reply: send a prompt with ``ctx.session.send_message``, or return to drop it.

        Args:
            ctx: The session the event reached.
            event: The typed event.
        """
        facts = f"{_prompts.who(event.user)} replied in Slack, in {_prompts.where(event.channel)}."
        await ctx.session.send_message(facts, context=_prompts.untrusted_context(event.user, event.text))


@_public_path("mistralai.agents.experimental.channels.slack:ChannelMessages")
class ChannelMessages(_SlackInbound):
    """Every message in the channels, private channels and group DMs your app is in, except bots' messages (your app's
    own included), thread replies and messages that mention it.

    Each message starts a session by default, for the thread it starts. Thread replies go to ``Messages``: declare it
    too for the replies to reach that session. The handler, ``on_channel_message``, sends who wrote and where, with
    the text as context.

    Whoever can reach your app can send these: the members and guests of its workspace and, in a Slack Connect
    channel, the other organization's people. Check ``event.user`` in ``on_channel_message`` to limit who can prompt
    the agent.

    Args:
        webhook: The Triggers webhook your Slack app sends its events to.
        session: Which session each message reaches. Defaults to one per thread, ``channels.per(slack.keys.thread)``.
        id: The inbound's id. Defaults to ``slack.channel_messages``.
    """

    type = "slack.channel_messages"
    match = CHANNEL_MESSAGES_MATCH
    session: SessionRule = per(keys.thread)

    async def receive(self, ctx: InboundContext, event: InboundEvent[dict[str, Any]]) -> None:
        """Calls ``on_channel_message`` with the typed event.

        Args:
            ctx: The session the event reached.
            event: The event, as Triggers delivered it.
        """
        await self.on_channel_message(ctx, ChannelMessage.from_event(event, starts_session=ctx.starts_session))

    async def on_channel_message(self, ctx: InboundContext, event: ChannelMessage) -> None:
        """Handle one message: send a prompt with ``ctx.session.send_message``, or return to drop it.

        Args:
            ctx: The session the event reached.
            event: The typed event.
        """
        facts = f"{_prompts.who(event.user)} posted in Slack, in {_prompts.where(event.channel)}."
        await ctx.session.send_message(facts, context=_prompts.untrusted_context(event.user, event.text))


@_public_path("mistralai.agents.experimental.channels.slack:SlashCommands")
class SlashCommands(_SlackInbound):
    """Your Slack app's slash commands: a new session for each by default.

    Slack sends a slash command to the URL set on the command, not to Event Subscriptions: set the webhook's URL there
    too. The handler, ``on_slash_command``, sends who ran which command and where, with what followed it as context.

    Whoever can reach your app can send these: the members and guests of its workspace and, in a Slack Connect
    channel, the other organization's people. Check ``event.user`` in ``on_slash_command`` to limit who can prompt
    the agent.

    Args:
        webhook: The Triggers webhook your slash commands send to.
        command: Only this command, such as ``"/triage"``. Defaults to every command of the webhook.
        session: Which session each command reaches. Defaults to a new one, ``channels.new_session()``.
        id: The inbound's id. Defaults to ``slack.slash_commands``.
    """

    type = "slack.slash_commands"
    match = SLASH_COMMANDS_MATCH
    session: SessionRule = new_session()
    command: str | None = None
    """Only this command, such as ``"/triage"``; every command of the webhook when None."""

    @field_validator("command")
    @classmethod
    def _check_command(cls, command: str | None) -> str | None:
        if command is not None and not _COMMAND_PATTERN.fullmatch(command):
            raise ValueError(f"command must be a Slack slash command such as '/triage', got {command!r}")
        return command

    def subscription(self) -> Subscription:
        """The slash commands of ``webhook`` this inbound takes: those ``match`` selects, only ``command`` if set."""
        match = self.match
        if self.command is not None:
            match = f"({match}) && command == '{self.command}'"
        return Subscription(webhook=self.webhook, match=match)

    async def receive(self, ctx: InboundContext, event: InboundEvent[dict[str, Any]]) -> None:
        """Calls ``on_slash_command`` with the typed event.

        Args:
            ctx: The session the event reached.
            event: The event, as Triggers delivered it.
        """
        await self.on_slash_command(ctx, SlashCommand.from_event(event, starts_session=ctx.starts_session))

    async def on_slash_command(self, ctx: InboundContext, event: SlashCommand) -> None:
        """Handle one command: send a prompt with ``ctx.session.send_message``, or return to drop it.

        Args:
            ctx: The session the event reached.
            event: The typed event.
        """
        facts = f"{_prompts.who(event.user)} ran {event.command} in Slack, in {_prompts.where(event.channel)}."
        await ctx.session.send_message(facts, context=_prompts.untrusted_context(event.user, event.text))


@_public_path("mistralai.agents.experimental.channels.slack:Reactions")
class Reactions(_SlackInbound):
    """Emoji reactions added to messages your app can see, except its own: they only continue a session by default.

    ``slack.keys.thread`` names the message reacted to, since Slack does not say which thread it is in: a reaction to a
    thread's first message reaches the session of that thread, and any other reaction is dropped
    (``channels.per(slack.keys.thread, create=False)``). Pass ``session=channels.per(slack.keys.thread)`` to let a
    reaction start a session of its own. Reactions to files are left out, and so is every reaction when Slack does not
    name your app's bot user, so the app's own reactions never come back to it. Slack sends no text with a reaction:
    the handler, ``on_reaction``, sends who reacted, with which emoji, to which message.

    Whoever can reach your app can send these: the members and guests of its workspace and, in a Slack Connect
    channel, the other organization's people. Check ``event.user`` in ``on_reaction`` to limit who can prompt
    the agent.

    Args:
        webhook: The Triggers webhook your Slack app sends its events to.
        emoji: Only this emoji, by name without colons, such as ``"eyes"``, in every skin tone; name a tone, such
            as ``"+1::skin-tone-2"``, for that one only. Defaults to every emoji.
        session: Which session each reaction reaches. Defaults to the session of the thread whose first message it
            reacts to, without starting one: ``channels.per(slack.keys.thread, create=False)``.
        id: The inbound's id. Defaults to ``slack.reactions``.
    """

    type = "slack.reactions"
    match = REACTIONS_MATCH
    session: SessionRule = per(keys.thread, create=False)
    emoji: str | None = None
    """Only this emoji, by name without colons, such as ``"eyes"``, in every skin tone; every emoji when None."""

    @field_validator("emoji")
    @classmethod
    def _check_emoji(cls, emoji: str | None) -> str | None:
        if emoji is not None and not _EMOJI_PATTERN.fullmatch(emoji):
            raise ValueError(f"emoji must be an emoji name without colons, such as 'eyes', got {emoji!r}")
        return emoji

    def subscription(self) -> Subscription:
        """The reactions of ``webhook`` this inbound takes: those ``match`` selects, and only ``emoji`` if set."""
        match = self.match
        if self.emoji is not None:
            match = f"({match}) && {_reaction_is(self.emoji)}"
        return Subscription(webhook=self.webhook, match=match)

    async def receive(self, ctx: InboundContext, event: InboundEvent[dict[str, Any]]) -> None:
        """Calls ``on_reaction`` with the typed event.

        Args:
            ctx: The session the event reached.
            event: The event, as Triggers delivered it.
        """
        await self.on_reaction(ctx, Reaction.from_event(event, starts_session=ctx.starts_session))

    async def on_reaction(self, ctx: InboundContext, event: Reaction) -> None:
        """Handle one reaction: send a prompt with ``ctx.session.send_message``, or return to drop it.

        Args:
            ctx: The session the event reached.
            event: The typed event.
        """
        # Workspace members name custom emoji: name it only when it reads as one, and never as a sentence.
        emoji = f":{event.reaction}:" if event.reaction and _REACTION_NAME.fullmatch(event.reaction) else "an emoji"
        facts = (
            f"{_prompts.who(event.user)} reacted with {emoji} in Slack, to message {event.message_ts} "
            f"in {_prompts.where(event.channel)}"
        )
        facts += f", written by {_prompts.who(event.message_user)}." if event.message_user else "."
        await ctx.session.send_message(facts)


__all__ = [
    "CHANNEL_MESSAGES_MATCH",
    "DIRECT_MESSAGES_MATCH",
    "MENTIONS_MATCH",
    "MESSAGES_MATCH",
    "REACTIONS_MATCH",
    "SLASH_COMMANDS_MATCH",
    "ChannelMessages",
    "DirectMessages",
    "Mentions",
    "Messages",
    "Reactions",
    "SlashCommands",
]
