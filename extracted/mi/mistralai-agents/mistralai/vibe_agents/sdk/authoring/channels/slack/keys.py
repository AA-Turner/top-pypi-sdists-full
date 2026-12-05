"""Session keys for the Slack built-ins: ``channels.per(slack.keys.thread)`` and the others.

Each key is a ``channels.Key``: a jmespath expression on the body Triggers delivers, with ``event_type`` at its top
level. They read every body the Slack built-ins receive: an Events API callback (the message under ``event``, or the
message a reaction is on under ``event.item``) and a slash command's form (``channel_id``, ``user_id`` at the top).
Each starts with the workspace, so the same IDs in two workspaces name two sessions. A key that has no value
for an event, such as ``thread`` on a slash command, gives it no session.
"""

from __future__ import annotations

from ..rules import Key, key

# Slack IDs belong to a workspace, and one app's webhook can hear several: every key starts with the workspace, in
# the shape the platform gives its own Slack routing keys (slack:team:<T>:channel:<C>:thread:<ts>).
thread: Key = key(
    "join('', ['slack:team:', team_id || team.id, ':channel:', event.channel || event.item.channel, "
    "':thread:', event.thread_ts || event.ts || event.item.ts])"
)
"""The thread, as ``slack:team:<workspace>:channel:<channel>:thread:<ts>``: a reply names its thread's first message,
and a message that starts no thread names itself, so a mention and the replies under it share a key. A reaction
names the message it is on, so a reaction on a thread's first message shares the thread's key."""

channel: Key = key(
    "join('', ['slack:team:', team_id || team.id, ':channel:', event.channel || event.item.channel || channel_id])"
)
"""The conversation, as ``slack:team:<workspace>:channel:<channel>``: a channel, a private channel, a group DM or a
DM."""

user: Key = key("join('', ['slack:team:', team_id || team.id, ':user:', event.user || user_id])")
"""The person who wrote the message, reacted or ran the command, as ``slack:team:<workspace>:user:<user>``."""

__all__ = ["channel", "thread", "user"]
