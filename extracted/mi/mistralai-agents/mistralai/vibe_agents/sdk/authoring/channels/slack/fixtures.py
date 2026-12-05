"""Mock Slack events, as Triggers delivers them: for tests that deliver events to an in-process agent.

Each function builds one event your Slack app would send, in the body Slack sends and Triggers delivers, with the
event type and the dedup key Triggers gives it. Name the fields a test cares about and leave the rest: every call
makes a new message timestamp and event ID, so two calls are two events. The bodies follow the provider contracts
Mistral's webhook ingest parses Slack with.

```python
opened = await hub.deliver(slack.fixtures.mention("deploy please"))
reply = await hub.deliver(slack.fixtures.message("and staging", thread=opened_ts))
```
"""

from __future__ import annotations

import itertools
import threading
from collections.abc import Mapping
from typing import Any, Final
from urllib.parse import urlencode
from uuid import UUID

from mistralai.vibe_agents.channel_routing import decode_body

from ..fixtures import WebhookEvent
from ..inbound import Webhook

TEAM: Final = "T0000000001"
"""The workspace of the mock events, unless a call names another."""
APP: Final = "A0000000001"
"""Your Slack app's ID in the mock events."""
APP_USER: Final = "U00000APP01"
"""Your Slack app's bot user, which a mention mentions."""
USER: Final = "U0000000001"
"""The person who writes, reacts or runs the command, unless a call names another."""
CHANNEL: Final = "C0000000001"
"""The channel of the mock events, unless a call names another."""
DM_CHANNEL: Final = "D0000000001"
"""The DM between ``USER`` and your app."""

_BASE_TIME: Final = 1_700_000_000
_sequence = itertools.count(1)
_sequence_lock = threading.Lock()


def _next() -> int:
    with _sequence_lock:
        return next(_sequence)


def _ts(n: int) -> str:
    return f"{_BASE_TIME + n}.{n:06d}"


def _webhook_id(webhook: Webhook | UUID | str | None) -> UUID | None:
    if webhook is None or isinstance(webhook, UUID):
        return webhook
    if isinstance(webhook, Webhook):
        return webhook.id
    return UUID(webhook)


def _fields(fields: Mapping[str, Any] | None, fixed: Mapping[str, str]) -> dict[str, Any]:
    """The extra fields, refused when one would change what the event's type or dedup key is made from."""
    extra = dict(fields or {})
    for name, why in fixed.items():
        if name in extra:
            raise ValueError(f"fields= cannot set {name!r}: {why}")
    return extra


_EVENT_TYPE: Final = {"type": "it decides the event type; call the fixture for that type instead"}


def _callback(
    kind: str,
    event: dict[str, Any],
    *,
    n: int,
    team: str,
    app: str,
    app_user: str | None,
    webhook: Webhook | UUID | str | None,
) -> WebhookEvent:
    event_id = f"Ev{n:010d}"
    body: dict[str, Any] = {
        "token": "fixture-verification-token",
        "team_id": team,
        "api_app_id": app,
        "event": event,
        "type": "event_callback",
        "event_id": event_id,
        "event_time": _BASE_TIME + n,
        "authorizations": (
            [
                {
                    "enterprise_id": None,
                    "team_id": team,
                    "user_id": app_user,
                    "is_bot": True,
                    "is_enterprise_install": False,
                }
            ]
            if app_user
            else []
        ),
        "is_ext_shared_channel": False,
    }
    return WebhookEvent(
        webhook_id=_webhook_id(webhook),
        provider="slack",
        event_type=kind,
        # As Mistral's webhook ingest keys a Slack event: by the app and Slack's event ID.
        dedup_key=f"slack:app:{app}:event:{event_id}",
        body=body,
    )


def _message_event(
    event_type: str,
    *,
    text: str,
    channel: str,
    channel_type: str | None,
    user: str,
    ts: str,
    thread: str | None,
    bot_id: str | None,
    team: str,
    fields: Mapping[str, Any] | None,
) -> dict[str, Any]:
    event: dict[str, Any] = {
        "type": event_type,
        "user": user,
        "text": text,
        "ts": ts,
        "team": team,
        "channel": channel,
        "event_ts": ts,
    }
    if event_type == "message":
        event["client_msg_id"] = f"fixture-{ts.replace('.', '-')}"
    if channel_type is not None:
        event["channel_type"] = channel_type
    if thread is not None:
        event["thread_ts"] = thread
    if bot_id is not None:
        event["bot_id"] = bot_id
    return event | _fields(fields, _EVENT_TYPE)


def mention(
    text: str = "hello",
    *,
    thread: str | None = None,
    channel: str = CHANNEL,
    user: str = USER,
    ts: str | None = None,
    team: str = TEAM,
    app: str = APP,
    app_user: str | None = APP_USER,
    webhook: Webhook | UUID | str | None = None,
    fields: Mapping[str, Any] | None = None,
) -> WebhookEvent:
    """A message that mentions your app, for ``slack.Mentions``: ``<@app_user> text``.

    Args:
        text: What follows the mention.
        thread: The timestamp of the thread's first message, for a mention in a thread; None when it starts one.
        channel: The channel's ID.
        user: The author's user ID.
        ts: The message's timestamp; a new one by default.
        team: The workspace's ID.
        app: Your Slack app's ID.
        app_user: Your app's bot user ID, which Slack lists in ``authorizations``; None leaves it out.
        webhook: The webhook it came from; None for any.
        fields: Fields to set on the Slack event (``body["event"]``), over the ones above; not ``type``.
    """
    n = _next()
    mentioned = f"<@{app_user or APP_USER}> {text}"
    event = _message_event(
        "app_mention",
        text=mentioned,
        channel=channel,
        channel_type=None,
        user=user,
        ts=ts or _ts(n),
        thread=thread,
        bot_id=None,
        team=team,
        fields=fields,
    )
    return _callback("app_mentioned", event, n=n, team=team, app=app, app_user=app_user, webhook=webhook)


def direct_message(
    text: str = "hello",
    *,
    thread: str | None = None,
    channel: str = DM_CHANNEL,
    user: str = USER,
    ts: str | None = None,
    bot_id: str | None = None,
    team: str = TEAM,
    app: str = APP,
    app_user: str | None = APP_USER,
    webhook: Webhook | UUID | str | None = None,
    fields: Mapping[str, Any] | None = None,
) -> WebhookEvent:
    """A message in a DM with your app, for ``slack.DirectMessages``.

    Args:
        text: The message's text.
        thread: The timestamp of the thread's first message, for a reply; None for a message that starts a thread.
        channel: The DM's ID.
        user: The author's user ID.
        ts: The message's timestamp; a new one by default.
        bot_id: A bot's ID, for a message a bot posted.
        team: The workspace's ID.
        app: Your Slack app's ID.
        app_user: Your app's bot user ID, which Slack lists in ``authorizations``; None leaves it out.
        webhook: The webhook it came from; None for any.
        fields: Fields to set on the Slack event (``body["event"]``), over the ones above; not ``type``.
    """
    n = _next()
    event = _message_event(
        "message",
        text=text,
        channel=channel,
        channel_type="im",
        user=user,
        ts=ts or _ts(n),
        thread=thread,
        bot_id=bot_id,
        team=team,
        fields=fields,
    )
    return _callback("message_posted", event, n=n, team=team, app=app, app_user=app_user, webhook=webhook)


def channel_message(
    text: str = "hello",
    *,
    thread: str | None = None,
    channel: str = CHANNEL,
    channel_type: str = "channel",
    user: str = USER,
    ts: str | None = None,
    bot_id: str | None = None,
    team: str = TEAM,
    app: str = APP,
    app_user: str | None = APP_USER,
    webhook: Webhook | UUID | str | None = None,
    fields: Mapping[str, Any] | None = None,
) -> WebhookEvent:
    """A message in a channel, for ``slack.ChannelMessages``, or, with ``thread``, ``slack.Messages``.

    Args:
        text: The message's text.
        thread: The timestamp of the thread's first message, for a reply; None for a message that starts a thread.
        channel: The conversation's ID.
        channel_type: ``channel``, ``group`` (a private channel) or ``mpim`` (a group DM).
        user: The author's user ID.
        ts: The message's timestamp; a new one by default.
        bot_id: A bot's ID, for a message a bot posted.
        team: The workspace's ID.
        app: Your Slack app's ID.
        app_user: Your app's bot user ID, which Slack lists in ``authorizations``; None leaves it out.
        webhook: The webhook it came from; None for any.
        fields: Fields to set on the Slack event (``body["event"]``), over the ones above; not ``type``.
    """
    n = _next()
    event = _message_event(
        "message",
        text=text,
        channel=channel,
        channel_type=channel_type,
        user=user,
        ts=ts or _ts(n),
        thread=thread,
        bot_id=bot_id,
        team=team,
        fields=fields,
    )
    return _callback("message_posted", event, n=n, team=team, app=app, app_user=app_user, webhook=webhook)


def message(
    text: str = "hello",
    *,
    thread: str,
    channel: str = CHANNEL,
    channel_type: str = "channel",
    user: str = USER,
    ts: str | None = None,
    bot_id: str | None = None,
    team: str = TEAM,
    app: str = APP,
    app_user: str | None = APP_USER,
    webhook: Webhook | UUID | str | None = None,
    fields: Mapping[str, Any] | None = None,
) -> WebhookEvent:
    """A reply in a channel's thread, for ``slack.Messages``: ``channel_message`` with a ``thread``.

    Args:
        text: The message's text.
        thread: The timestamp of the thread's first message.
        channel: The conversation's ID.
        channel_type: ``channel``, ``group`` (a private channel) or ``mpim`` (a group DM).
        user: The author's user ID.
        ts: The message's timestamp; a new one by default.
        bot_id: A bot's ID, for a message a bot posted.
        team: The workspace's ID.
        app: Your Slack app's ID.
        app_user: Your app's bot user ID, which Slack lists in ``authorizations``; None leaves it out.
        webhook: The webhook it came from; None for any.
        fields: Fields to set on the Slack event (``body["event"]``), over the ones above; not ``type``.
    """
    return channel_message(
        text,
        thread=thread,
        channel=channel,
        channel_type=channel_type,
        user=user,
        ts=ts,
        bot_id=bot_id,
        team=team,
        app=app,
        app_user=app_user,
        webhook=webhook,
        fields=fields,
    )


def slash_command(
    command: str = "/agent",
    text: str = "",
    *,
    channel: str = CHANNEL,
    channel_name: str = "general",
    user: str = USER,
    user_name: str = "someone",
    team: str = TEAM,
    app: str = APP,
    webhook: Webhook | UUID | str | None = None,
    fields: Mapping[str, str] | None = None,
) -> WebhookEvent:
    """A slash command of your app, for ``slack.SlashCommands``: the form Slack posts, decoded as Triggers decodes
    it, so every field is a string.

    Args:
        command: The command, such as ``/triage``.
        text: What followed the command.
        channel: The ID of the conversation it was run in.
        channel_name: The conversation's name.
        user: The user ID of the person who ran it.
        user_name: Their Slack username.
        team: The workspace's ID.
        app: Your Slack app's ID.
        webhook: The webhook it came from; None for any.
        fields: Form fields to set on the body, as strings, over the ones above; not ``api_app_id``,
            ``trigger_id`` or ``payload``.
    """
    n = _next()
    trigger_id = f"{_BASE_TIME + n}.{n}.fixture"
    form: dict[str, Any] = {
        "token": "fixture-verification-token",
        "team_id": team,
        "team_domain": "fixture",
        "channel_id": channel,
        "channel_name": channel_name,
        "user_id": user,
        "user_name": user_name,
        "command": command,
        "text": text,
        "api_app_id": app,
        "is_enterprise_install": "false",
        "response_url": f"https://hooks.slack.com/commands/{team}/{n}/fixture",
        "trigger_id": trigger_id,
    } | _fields(
        fields,
        {
            "api_app_id": "it is part of the dedup key; pass app= instead",
            "trigger_id": "it is part of the dedup key, a new one for each call",
            "payload": "a form with a payload field is an interaction, not a slash command",
        },
    )
    if not_strings := sorted(name for name, value in form.items() if not isinstance(value, str)):
        raise ValueError(
            f"a slash command's fields must be strings, as in the form Slack posts: {', '.join(not_strings)}"
        )
    # Slack posts the command as a form, which Triggers delivers as is: decode it as the control plane does.
    # `str.__str__` posts a str enum's value, as Slack would, not its name.
    posted = urlencode({name: str.__str__(value) for name, value in form.items()})
    body = decode_body(posted.encode(), provider="slack", event_type="slash_command")
    if body is None:  # pragma: no cover - a form without a payload field always decodes
        raise AssertionError("a slash command's form did not decode")
    return WebhookEvent(
        webhook_id=_webhook_id(webhook),
        provider="slack",
        event_type="slash_command",
        # A slash command has no event ID: Mistral's webhook ingest keys it by its trigger ID.
        dedup_key=f"slack:app:{app}:event:slash_command:{trigger_id}",
        body=body,
    )


def reaction(
    emoji: str = "eyes",
    *,
    message_ts: str,
    channel: str = CHANNEL,
    user: str = USER,
    message_user: str | None = None,
    team: str = TEAM,
    app: str = APP,
    app_user: str | None = APP_USER,
    webhook: Webhook | UUID | str | None = None,
    fields: Mapping[str, Any] | None = None,
) -> WebhookEvent:
    """An emoji reaction added to a message, for ``slack.Reactions``.

    Args:
        emoji: The emoji's name, without colons.
        message_ts: The timestamp of the message reacted to.
        channel: The ID of the message's conversation.
        user: The user ID of the person who reacted.
        message_user: The user ID of the message's author.
        team: The workspace's ID.
        app: Your Slack app's ID.
        app_user: Your app's bot user ID, which Slack lists in ``authorizations``; None leaves it out.
        webhook: The webhook it came from; None for any.
        fields: Fields to set on the Slack event (``body["event"]``), over the ones above; not ``type``.
    """
    n = _next()
    event: dict[str, Any] = {
        "type": "reaction_added",
        "user": user,
        "reaction": emoji,
        "item": {"type": "message", "channel": channel, "ts": message_ts},
        "event_ts": _ts(n),
    }
    if message_user is not None:
        event["item_user"] = message_user
    event |= _fields(fields, _EVENT_TYPE)
    return _callback("reaction_added", event, n=n, team=team, app=app, app_user=app_user, webhook=webhook)


__all__ = [
    "APP",
    "APP_USER",
    "CHANNEL",
    "DM_CHANNEL",
    "TEAM",
    "USER",
    "channel_message",
    "direct_message",
    "mention",
    "message",
    "reaction",
    "slash_command",
]
