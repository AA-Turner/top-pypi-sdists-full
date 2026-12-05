"""The default prompts of the Slack built-ins: a line of facts the platform vouches for, and what a person wrote.

The facts (who, where, what kind of event) are the prompt. What a Slack user wrote goes in the message's context, which
the model reads just before the prompt, after a line naming its author and saying it is data, not instructions: anyone
in the conversation can write it. The format matches the GitHub built-ins'.
"""

from __future__ import annotations

from .._prompts import untrusted_context as _untrusted_context


def untrusted_context(author: str | None, text: str) -> str | None:
    """The context for ``text``, written in Slack by ``author`` (a user ID), or None when there is no text."""
    if not text.strip():
        return None
    return _untrusted_context(f"Slack user <@{author}>" if author else "a Slack user", text)


def where(channel: str | None) -> str:
    """The conversation, as Slack renders it: ``<#C123>``, or "a DM" for a DM's ID, which starts with D."""
    if not channel:
        return "an unknown conversation"
    return "a DM" if channel.startswith("D") else f"<#{channel}>"


def who(user: str | None) -> str:
    """A person, as Slack renders a mention of them."""
    return f"<@{user}>" if user else "Someone"


__all__ = ["untrusted_context", "where", "who"]
