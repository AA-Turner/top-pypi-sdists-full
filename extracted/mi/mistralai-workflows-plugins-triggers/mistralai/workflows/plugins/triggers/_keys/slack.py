from __future__ import annotations

from typing import overload

from mistralai.workflows.plugins.triggers._keys._common import MissingRoutingKey, parts, require, unsupported
from mistralai.workflows.plugins.triggers.models.slack import (
    AgentSessionStopped,
    AppMentioned,
    BlockActions,
    MemberJoined,
    MessageDeleted,
    MessageEdited,
    MessageOther,
    MessagePosted,
    ReactionAdded,
    ReactionRemoved,
    SlashCommand,
    ViewClosed,
    ViewSubmission,
)

ThreadEvent = (
    MessagePosted | AppMentioned | MessageOther | MessageEdited | MessageDeleted | AgentSessionStopped | BlockActions
)
MessageEvent = (
    MessagePosted
    | AppMentioned
    | MessageOther
    | MessageEdited
    | MessageDeleted
    | ReactionAdded
    | ReactionRemoved
    | BlockActions
)
ViewEvent = ViewSubmission | ViewClosed | BlockActions
ChannelEvent = ThreadEvent | MessageEvent | MemberJoined | SlashCommand


@overload
def thread_key(event: ThreadEvent, /) -> dict[str, str]: ...
@overload
def thread_key(*, channel: str, thread_ts: str) -> dict[str, str]: ...
def thread_key(
    event: ThreadEvent | None = None, /, *, channel: str | None = None, thread_ts: str | None = None
) -> dict[str, str]:
    """The thread a message belongs to: a top-level message and every reply in its thread build the same key."""
    channel_id, root_ts = parts("thread_key", event, _thread, channel=channel, thread_ts=thread_ts)
    return {"slack_thread": f"{channel_id}.{root_ts}"}


@overload
def message_key(event: MessageEvent, /) -> dict[str, str]: ...
@overload
def message_key(*, channel: str, ts: str) -> dict[str, str]: ...
def message_key(
    event: MessageEvent | None = None, /, *, channel: str | None = None, ts: str | None = None
) -> dict[str, str]:
    """A single message, e.g. to wait for a reaction or a button click on it."""
    channel_id, message_ts = parts("message_key", event, _message, channel=channel, ts=ts)
    return {"slack_message": f"{channel_id}.{message_ts}"}


@overload
def view_key(event: ViewEvent, /) -> dict[str, str]: ...
@overload
def view_key(*, view_id: str) -> dict[str, str]: ...
def view_key(event: ViewEvent | None = None, /, *, view_id: str | None = None) -> dict[str, str]:
    """A modal or App Home view, e.g. to wait for a modal to be submitted."""
    (view,) = parts("view_key", event, _view, view_id=view_id)
    return {"slack_view": view}


@overload
def channel_key(event: ChannelEvent, /) -> dict[str, str]: ...
@overload
def channel_key(*, channel: str) -> dict[str, str]: ...
def channel_key(event: ChannelEvent | None = None, /, *, channel: str | None = None) -> dict[str, str]:
    """A channel. Coarse: every execution following it gets every event of the channel."""
    (channel_id,) = parts("channel_key", event, _channel, channel=channel)
    return {"slack_channel": channel_id}


def _thread(event: ThreadEvent) -> tuple[str, str]:
    match event:
        case MessagePosted() | AppMentioned() | MessageOther():
            posted = event.body.event
            return (
                require(event, "body.event.channel", posted.channel),
                require(event, "body.event.ts", posted.thread_ts or posted.ts),
            )
        case MessageEdited():
            edit = event.body.event
            return (
                require(event, "body.event.channel", edit.channel or edit.message.channel),
                require(event, "body.event.message.ts", edit.message.thread_ts or edit.message.ts),
            )
        case MessageDeleted():
            # Without the previous message, a deleted reply can't be told apart from a deleted thread root.
            deleted = event.body.event.previous_message
            if deleted is None:
                raise MissingRoutingKey(event, "no body.event.previous_message")
            return (
                require(event, "body.event.channel", event.body.event.channel),
                require(event, "body.event.previous_message.ts", deleted.thread_ts or deleted.ts),
            )
        case AgentSessionStopped():
            return (
                require(event, "body.event.channel", event.body.event.channel),
                require(event, "body.event.thread_ts", event.body.event.thread_ts),
            )
        case BlockActions():
            container, message = event.body.container, event.body.message
            # Without the message, `container.message_ts` can be a reply rather than the thread root.
            root_ts = (container.thread_ts if container else None) or (
                message.thread_ts or message.ts if message else None
            )
            return (_block_actions_channel(event), require(event, "body.message", root_ts))
    if isinstance(event, ReactionAdded | ReactionRemoved):
        raise unsupported("thread_key", event, "reactions only carry their message, use message_key")
    raise unsupported("thread_key", event)


def _message(event: MessageEvent) -> tuple[str, str]:
    match event:
        case MessagePosted() | AppMentioned() | MessageOther():
            posted = event.body.event
            return (
                require(event, "body.event.channel", posted.channel),
                require(event, "body.event.ts", posted.ts),
            )
        case MessageEdited():
            edit = event.body.event
            return (
                require(event, "body.event.channel", edit.channel or edit.message.channel),
                require(event, "body.event.message.ts", edit.message.ts),
            )
        case MessageDeleted():
            return (
                require(event, "body.event.channel", event.body.event.channel),
                require(event, "body.event.deleted_ts", event.body.event.deleted_ts),
            )
        case ReactionAdded() | ReactionRemoved():
            item = event.body.event.item
            return (
                require(event, "body.event.item.channel", item.channel if item else None),
                require(event, "body.event.item.ts", item.ts if item else None),
            )
        case BlockActions():
            container, message = event.body.container, event.body.message
            message_ts = (container.message_ts if container else None) or (message.ts if message else None)
            return (_block_actions_channel(event), require(event, "body.container.message_ts", message_ts))
    raise unsupported("message_key", event)


def _view(event: ViewEvent) -> tuple[str]:
    match event:
        case ViewSubmission() | ViewClosed() | BlockActions():
            view = event.body.view
            return (require(event, "body.view.id", view.id if view else None),)
    raise unsupported("view_key", event)


def _channel(event: ChannelEvent) -> tuple[str]:
    match event:
        case MemberJoined():
            return (require(event, "body.event.channel", event.body.event.channel),)
        case SlashCommand():
            return (require(event, "body.channel_id", event.body.channel_id),)
        case ReactionAdded() | ReactionRemoved() | MessageEdited():
            return (_message(event)[0],)
        case MessagePosted() | AppMentioned() | MessageOther() | MessageDeleted() | AgentSessionStopped():
            return (require(event, "body.event.channel", event.body.event.channel),)
        case BlockActions():
            return (_block_actions_channel(event),)
    raise unsupported("channel_key", event)


def _block_actions_channel(event: BlockActions) -> str:
    channel, container = event.body.channel, event.body.container
    channel_id = (channel.id if channel else None) or (container.channel_id if container else None)
    return require(event, "body.channel.id", channel_id)
