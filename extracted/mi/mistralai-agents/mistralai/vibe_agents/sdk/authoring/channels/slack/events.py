"""The typed events of the Slack built-ins: what a handler such as ``on_mention`` gets.

Each is built from the event Triggers delivers (``channels.InboundEvent``) by ``from_event``. It keeps the provider
body as ``raw``, for the fields it does not name. Slack names people and conversations by ID only: ``<@U123>`` in a
prompt shows as the person in Slack.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Self

from pydantic import BaseModel, ConfigDict

from ..inbound import InboundEvent


class SlackEvent(BaseModel):
    """What every Slack event a built-in receives has."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    dedup_key: str
    """The same for every delivery of this Slack event."""
    event_type: str | None = None
    """Triggers' kind for the event: ``app_mentioned``, ``message_posted``, ``slash_command`` or ``reaction_added``."""
    team: str | None = None
    """The Slack workspace's ID."""
    app_user: str | None = None
    """The user ID of your Slack app's bot, when Slack names it in the event."""
    starts_session: bool = False
    """Whether this event starts the session for its handlers (``ctx.starts_session``)."""
    raw: dict[str, Any]
    """The provider body, as Triggers delivered it."""


class _MessageEvent(SlackEvent):
    channel: str
    """The conversation's ID."""
    channel_type: str | None = None
    """``channel``, ``group`` (a private channel), ``mpim`` (a group DM) or ``im`` (a DM); None on a mention."""
    user: str | None = None
    """The author's user ID."""
    text: str
    """The message's text, in Slack's markup, with the mention of your app removed."""
    ts: str
    """The message's timestamp, its ID in the conversation."""
    thread_ts: str | None = None
    """The timestamp of the thread's first message, for a message in a thread; None for a message that starts none."""

    @property
    def thread(self) -> str:
        """The thread's first message: ``thread_ts``, or this message's ``ts`` when it starts no thread."""
        return self.thread_ts or self.ts

    @property
    def is_reply(self) -> bool:
        """Whether the message replies in a thread rather than starting one."""
        return self.thread_ts is not None and self.thread_ts != self.ts

    @classmethod
    def from_event(cls, event: InboundEvent[dict[str, Any]], *, starts_session: bool = False) -> Self:
        """The typed event for a delivered Slack message event.

        Args:
            event: The event, as ``receive`` gets it.
            starts_session: Whether this event starts the session for its handlers (``ctx.starts_session``).
        """
        body = event.body
        message = _mapping(body.get("event"))
        app_user = _app_user(body)
        return cls(
            dedup_key=event.dedup_key,
            event_type=event.event_type,
            team=_team(body),
            app_user=app_user,
            starts_session=starts_session,
            raw=body,
            channel=_str(message.get("channel")) or "",
            channel_type=_str(message.get("channel_type")),
            user=_str(message.get("user")),
            text=_strip_mention(_str(message.get("text")) or "", app_user),
            ts=_str(message.get("ts")) or "",
            thread_ts=_str(message.get("thread_ts")),
        )


class Mention(_MessageEvent):
    """A message that mentions your app, in a channel, a private channel or a group DM."""


class DirectMessage(_MessageEvent):
    """A message someone sent your app in a DM."""


class Message(_MessageEvent):
    """A reply in a channel's thread that does not mention your app."""


class ChannelMessage(_MessageEvent):
    """A message in a channel, a private channel or a group DM that does not mention your app."""


class SlashCommand(SlackEvent):
    """Someone ran one of your app's slash commands."""

    command: str
    """The command, such as ``/triage``."""
    text: str
    """What followed the command."""
    channel: str | None = None
    """The ID of the conversation it was run in."""
    channel_name: str | None = None
    """The conversation's name, as Slack sent it."""
    user: str | None = None
    """The user ID of the person who ran it."""
    user_name: str | None = None
    """Their Slack username."""

    @classmethod
    def from_event(cls, event: InboundEvent[dict[str, Any]], *, starts_session: bool = False) -> Self:
        """The typed event for a delivered slash command.

        Args:
            event: The event, as ``receive`` gets it.
            starts_session: Whether this event starts the session for its handlers (``ctx.starts_session``).
        """
        body = event.body
        return cls(
            dedup_key=event.dedup_key,
            event_type=event.event_type,
            team=_team(body),
            starts_session=starts_session,
            raw=body,
            command=_str(body.get("command")) or "",
            text=_str(body.get("text")) or "",
            channel=_str(body.get("channel_id")),
            channel_name=_str(body.get("channel_name")),
            user=_str(body.get("user_id")),
            user_name=_str(body.get("user_name")),
        )


class Reaction(SlackEvent):
    """Someone added an emoji reaction to a message."""

    reaction: str
    """The emoji's name, without colons, such as ``eyes``."""
    user: str | None = None
    """The user ID of the person who reacted."""
    channel: str | None = None
    """The ID of the conversation of the message."""
    message_ts: str | None = None
    """The timestamp of the message the reaction is on."""
    message_user: str | None = None
    """The user ID of the message's author."""

    @classmethod
    def from_event(cls, event: InboundEvent[dict[str, Any]], *, starts_session: bool = False) -> Self:
        """The typed event for a delivered reaction.

        Args:
            event: The event, as ``receive`` gets it.
            starts_session: Whether this event starts the session for its handlers (``ctx.starts_session``).
        """
        body = event.body
        reaction = _mapping(body.get("event"))
        item = _mapping(reaction.get("item"))
        return cls(
            dedup_key=event.dedup_key,
            event_type=event.event_type,
            team=_team(body),
            app_user=_app_user(body),
            starts_session=starts_session,
            raw=body,
            reaction=_str(reaction.get("reaction")) or "",
            user=_str(reaction.get("user")),
            channel=_str(item.get("channel")),
            message_ts=_str(item.get("ts")),
            message_user=_str(reaction.get("item_user")),
        )


def _strip_mention(text: str, app_user: str | None) -> str:
    """``text`` without the mentions of ``app_user``, the app's bot, and the spaces around them."""
    if app_user is None:
        return text.strip()
    return re.sub(rf"<@{re.escape(app_user)}(?:\|[^>]*)?>", "", text).strip()


def _mapping(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _str(value: object) -> str | None:
    return value if isinstance(value, str) and value else None


def _team(body: Mapping[str, Any]) -> str | None:
    # The workspace, read as slack.keys reads it: team_id, or team.id in the payloads that nest it.
    return _str(body.get("team_id")) or _str(_mapping(body.get("team")).get("id"))


def _app_user(body: Mapping[str, Any]) -> str | None:
    # Slack lists the installations the event is visible to, and may leave the bot's out.
    authorizations = body.get("authorizations")
    if not isinstance(authorizations, list):
        return None
    for authorization in authorizations:
        if isinstance(authorization, Mapping) and authorization.get("is_bot") is True:
            return _str(authorization.get("user_id"))
    return None


__all__ = [
    "ChannelMessage",
    "DirectMessage",
    "Mention",
    "Message",
    "Reaction",
    "SlackEvent",
    "SlashCommand",
]
