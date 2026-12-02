"""Stateless outbound channel delivery — send a message to a messaging
integration using only stored credentials, WITHOUT requiring that
channel's live poller / socket to be running in the current process.

Why this exists (unified conversation mirror, 2026-07-06)
--------------------------------------------------------
AgntSpace runs multiplexed: the ``scheduler`` process owns the channel
pollers (``should_run_channels``), while the ``web`` process serves the
chat WebSocket. When the owner composes a turn in the web UI on a
channel-linked thread (``channel-telegram-<chat_id>``), the reply must
reach the phone — but the web process holds no live channel connection.

For the 8 STATELESS channels, sending is a fresh authenticated HTTPS
POST that needs only the stored token + destination chat id — it does
NOT need the ``getUpdates`` loop or a live socket. So the web process
can deliver directly. That is this module's single job.

``REQUIRES_CONNECTION`` channels (WhatsApp Baileys, iMessage) can only
be reached from the process that owns their live bridge/host; those
route through the shared outbound queue (Phase 2), never through here.

Loop-safety note: a bot never receives its own outgoing message back
through its inbound poller, so a stateless send from here cannot echo
back into the mirror. The ``kind="mirrored"`` provenance guard in the
mirror service is the belt-and-braces second line for cross-thread
copies (Phase 3).
"""

from __future__ import annotations

import logging

from agntspace.infra.credentials import channel_service_name, load_channel_credentials

log = logging.getLogger(__name__)

# Channels whose send path REQUIRES a live connection owned by the
# channel-running process (WhatsApp Baileys needs the Node bridge on
# :8787; iMessage needs the macOS host's AppleScript/chat.db). These
# cannot be sent statelessly from an arbitrary process — Phase 2 routes
# them through the shared ``outbound_channel_queue`` drained by the
# scheduler. Kept as the single source of truth for the routing split.
REQUIRES_CONNECTION: frozenset[str] = frozenset({"whatsapp", "imessage"})

# The remaining adapters must run at the channel owner until their stateless
# transport is implemented. Use this same capability boundary for routing.
STATELESS_TEXT_CHANNELS: frozenset[str] = frozenset({"telegram", "discord", "slack"})

# File uploads currently share the same three adapters. Keep the set named
# separately so a future text-only channel does not silently claim documents.
STATELESS_FILE_CHANNELS: frozenset[str] = frozenset({"telegram", "discord", "slack"})


def text_parts(channel: str, text: str) -> list[str]:
    """Protocol-sized text chunks; queue delivery records each accepted part."""
    # Discord's content limit and Slack's recommended text size:
    # https://docs.discord.com/developers/resources/message#create-message
    # https://docs.slack.dev/reference/methods/chat.postMessage/
    limits = {"discord": 2000, "slack": 4000, "telegram": 4096}  # arch:deterministic — provider message limits
    limit = limits.get(channel, max(1, len(text)))
    return [text[start:start + limit] for start in range(0, len(text), limit)]


async def send_stateless(
    channel: str,
    chat_id: str,
    text: str,
    *,
    credential_store: object | None,
    settings_service: object | None = None,
    thread_id: str = "",
) -> bool:
    """Deliver ``text`` to ``chat_id`` on ``channel`` using stored creds.

    Returns True on a successful send, False on any failure (missing
    credentials, unsupported channel, network error). Never raises —
    the mirror path treats a failed send as a per-target failure to log,
    not a reason to abort the owner's turn.

    Telegram, Discord and Slack text are supported. Other stateless
    channels return False with a
    debug log so the caller can record a per-target failure honestly
    rather than silently claim delivery.
    """
    if not chat_id or not text:
        return False
    if thread_id and channel != "slack":
        return False
    if channel in REQUIRES_CONNECTION:
        # Not sendable from here — caller should enqueue instead. Return
        # False so the mirror doesn't record a phantom delivery.
        log.debug("send_stateless: %s requires a live connection; skipping direct send", channel)
        return False

    if channel == "telegram":
        return await _send_telegram(chat_id, text, credential_store=credential_store,
                                    settings_service=settings_service)

    if channel in {"discord", "slack"}:
        try:
            from agntspace.channels.discord import DiscordChannel
            from agntspace.channels.slack import SlackChannel

            creds = load_channel_credentials(
                channel, credential_store=credential_store, settings_service=settings_service,
            )
            token = (creds or {}).get("bot_token", "")
            if not token:
                return False
            if channel == "slack":
                sender = SlackChannel(token)
                for part in text_parts(channel, text):
                    if thread_id:
                        await sender.send_message(chat_id, part, thread_ts=thread_id)
                    else:
                        await sender.send_message(chat_id, part)
            else:
                for part in text_parts(channel, text):
                    await DiscordChannel(token).send_message(chat_id, part)
            return True
        except Exception:
            log.warning("Outbound %s message was not accepted", channel)
            return False

    # Remaining providers are not wired yet. Honest False, not a silent success.
    log.debug("send_stateless: channel %s not yet supported for stateless send", channel)
    return False


async def _send_telegram(
    chat_id: str,
    text: str,
    *,
    credential_store: object | None,
    settings_service: object | None,
) -> bool:
    """Send one Telegram message via a throwaway channel bound only to the
    bot token — no ``connect()``, no poll loop. ``TelegramChannel.send_message``
    is already stateless (it builds its own httpx client and handles the
    4096-char split + Markdown-retry), so we reuse it as the canonical sender.
    """
    try:
        creds = load_channel_credentials(
            "telegram",
            credential_store=credential_store,
            settings_service=settings_service,
        )
    except Exception:
        log.debug("send_stateless(telegram): credential load failed", exc_info=True)
        return False
    token = (creds or {}).get("bot_token", "")
    if not token:
        log.debug("send_stateless(telegram): no bot_token for service %s",
                  channel_service_name("telegram"))
        return False
    try:
        from agntspace.channels.telegram import TelegramChannel

        sender = TelegramChannel(token)
        await sender.send_message(chat_id, text, raise_on_error=True)
        return True
    except Exception:
        log.debug("send_stateless(telegram): send failed", exc_info=True)
        return False


async def send_stateless_document(
    channel: str, chat_id: str, filename: str, content: bytes, *,
    credential_store: object | None, settings_service: object | None = None,
    thread_id: str = "",
) -> bool:
    """Send a generated file without a poller. False leaves its job retryable."""
    if channel not in STATELESS_FILE_CHANNELS or not chat_id or not filename or not content:
        return False
    if thread_id and channel != "slack":
        return False
    try:
        creds = load_channel_credentials(
            channel, credential_store=credential_store, settings_service=settings_service,
        )
        token = (creds or {}).get("bot_token", "")
        if not token:
            return False
        if channel == "telegram":
            from agntspace.channels.telegram import TelegramChannel

            await TelegramChannel(token).send_document(chat_id, filename, content)
        elif channel == "discord":
            from agntspace.channels.discord import DiscordChannel

            await DiscordChannel(token).send_document(chat_id, filename, content)
        else:
            from agntspace.channels.slack import SlackChannel

            await SlackChannel(token).send_document(
                chat_id, filename, content, thread_ts=thread_id,
            )
        return True
    except Exception:
        log.debug("send_stateless_document: %s upload failed", channel, exc_info=True)
        return False


async def send_stateless_buttons(
    channel: str,
    chat_id: str,
    text: str,
    buttons: list,
    *,
    credential_store: object | None,
    settings_service: object | None = None,
) -> bool:
    """``send_stateless`` with an inline keyboard (A2). Telegram only — the
    needs-you notifier's approval buttons; other channels get plain text via
    ``deliver_to_user``. Honest False when unsupported, never a silent drop."""
    if channel != "telegram" or not chat_id or not text:
        return False
    try:
        creds = load_channel_credentials(
            "telegram", credential_store=credential_store, settings_service=settings_service,
        )
    except Exception:
        log.debug("send_stateless_buttons(telegram): credential load failed", exc_info=True)
        return False
    token = (creds or {}).get("bot_token", "")
    if not token:
        return False
    try:
        from agntspace.channels.telegram import TelegramChannel

        sender = TelegramChannel(token)
        return bool(await sender.send_message_with_buttons(chat_id, text, buttons))
    except Exception:
        log.debug("send_stateless_buttons(telegram): send failed", exc_info=True)
        return False
