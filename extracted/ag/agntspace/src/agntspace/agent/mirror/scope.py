"""Surface parsing + owner-scope gate for the unified conversation mirror.

The mirror's load-bearing safety property is the OWNER-SCOPE boundary:

    A message mirrors to the owner's other surfaces if and only if its
    source thread is the owner's OWN agent conversation — a web thread,
    or a channel thread whose chat_id is the owner's registered chat_id.
    Threads where the agent speaks to anyone OTHER than the owner
    (answering / dedicated mode, third-party DMs) must NEVER mirror.

These are pure functions with no I/O beyond the credential-store read
that resolves the owner's per-channel chat id, so they are cheap to call
on the hot chat path and are exhaustively unit-tested.
"""

from __future__ import annotations

import logging

from agntspace.channels.destination import destination_from_conversation
from agntspace.infra.credentials import channel_service_name

log = logging.getLogger(__name__)

# The logical surface name for a browser/web-UI conversation (i.e. any
# conversation id that is NOT a ``channel-<name>-<chat_id>`` thread).
WEB_SURFACE = "web"

_CHANNEL_PREFIX = "channel-"


def parse_surface(conversation_id: str) -> tuple[str, str | None]:
    """Decompose a conversation id into ``(surface, chat_id)``.

    ``"channel-telegram-8784875420"`` -> ``("telegram", "8784875420")``
    ``"channel-telegram--1001234567"`` -> ``("telegram", "-1001234567")``
        (Telegram group ids are negative — the chat_id keeps every ``-``
        after the channel name, so we split only ONCE on ``-``.)
    ``"3f9a…"`` (a web UUID) -> ``("web", None)``

    Channel names never contain ``-`` (telegram, discord, slack, whatsapp,
    whatsapp_cloud uses ``_``, matrix, signal, imessage, teams, messenger),
    so ``split("-", 1)`` on the post-prefix remainder is unambiguous.
    """
    destination = destination_from_conversation(conversation_id)
    return (destination.channel, destination.chat_id) if destination else (WEB_SURFACE, None)


def owner_chat_id(channel: str, *, credential_store: object | None) -> str | None:
    """Return the owner's persisted chat id for ``channel``, or None.

    Sourced from the encrypted per-channel credential record's
    ``owner_chat_id`` field (written by ``save_channel_owner_chat_id``
    once the owner has messaged the channel). Fail-soft.
    """
    if credential_store is None:
        return None
    try:
        record = credential_store.get(channel_service_name(channel))
    except Exception:
        return None
    if not isinstance(record, dict):
        return None
    owner = record.get("owner_chat_id")
    return str(owner) if owner else None


def is_owner_surface(
    channel: str,
    chat_id: str | None,
    *,
    credential_store: object | None,
) -> bool:
    """True iff this surface is the OWNER's own conversation with the agent.

    - The web surface is the owner's by construction (the browser UI is
      the owner's session) -> always True.
    - A channel thread is the owner's iff its ``chat_id`` equals the
      owner's registered ``owner_chat_id`` for that channel. A third
      party's chat id (answering-mode / dedicated threads have a
      DIFFERENT chat_id by construction) -> False, so those never mirror.

    Conservative default: if the owner chat id is unknown for a channel,
    return False. We would rather MISS a mirror than leak the owner's
    conversation to a thread we cannot prove is theirs.
    """
    if channel == WEB_SURFACE:
        return True
    if not chat_id:
        return False
    owner = owner_chat_id(channel, credential_store=credential_store)
    return owner is not None and str(chat_id) == owner
