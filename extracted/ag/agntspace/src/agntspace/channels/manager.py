"""Channel manager: registers and manages messaging channels."""

from __future__ import annotations

import logging
from collections.abc import Callable

from agntspace.channels.base import Channel

log = logging.getLogger(__name__)


class ChannelManager:
    """Manages all connected messaging channels."""

    def __init__(self) -> None:
        self._channels: dict[str, Channel] = {}
        self._message_handler: Callable | None = None
        self._callback_handler: Callable | None = None
        self._register_hook: Callable | None = None

    def set_register_hook(self, hook: Callable | None) -> None:
        """Run ``hook(channel)`` after every later ``register``.

        Used to attach the inbound-file router to a channel connected from
        Settings after boot. A hook error is logged and does not undo the
        registration.
        """
        self._register_hook = hook

    def register(self, channel: Channel) -> None:
        """Register a channel."""
        self._channels[channel.name] = channel
        if self._message_handler:
            channel.on_message(self._message_handler)
        if self._callback_handler and callable(getattr(channel, "on_callback", None)):
            channel.on_callback(self._callback_handler)
        hook = self._register_hook
        if hook is not None:
            try:
                hook(channel)
            except Exception:
                log.exception("channel register hook failed for %s", channel.name)
        log.debug("Channel registered: %s", channel.name)

    def set_message_handler(self, handler: Callable) -> None:
        """Set the callback for incoming messages across all channels."""
        self._message_handler = handler
        for channel in self._channels.values():
            channel.on_message(handler)

    def set_callback_handler(self, handler: Callable) -> None:
        """Inline-keyboard presses (A2): bound on every channel that supports
        them now AND on any channel registered later — the Settings connect
        route builds a fresh TelegramChannel, and a one-shot boot binding
        left its buttons dead until a restart."""
        self._callback_handler = handler
        for channel in self._channels.values():
            if callable(getattr(channel, "on_callback", None)):
                channel.on_callback(handler)

    async def connect_all(self) -> None:
        """Connect all registered channels."""
        for name, channel in self._channels.items():
            try:
                await channel.connect()
                log.info("Channel connected: %s", name)
            except Exception:
                log.exception("Failed to connect channel: %s", name)

    async def disconnect_all(self) -> None:
        """Disconnect all channels."""
        for name, channel in self._channels.items():
            try:
                await channel.disconnect()
            except Exception:
                log.exception("Failed to disconnect channel: %s", name)

    async def broadcast(self, text: str) -> dict:
        """Best-effort delivery, with a truthful per-target result."""
        outcomes = []
        for channel in self._channels.values():
            if channel.is_connected and hasattr(channel, "_chat_id") and channel._chat_id:
                try:
                    await channel.send_notification(channel._chat_id, text)
                    outcomes.append({"channel": channel.name, "status": "accepted"})
                except Exception:
                    log.warning("Broadcast not accepted by %s", channel.name)
                    outcomes.append({"channel": channel.name, "status": "failed"})
            else:
                outcomes.append({"channel": channel.name, "status": "unavailable"})
        accepted = sum(item["status"] == "accepted" for item in outcomes)
        failed = sum(item["status"] == "failed" for item in outcomes)
        return {"accepted": accepted, "failed": failed, "targets": outcomes}

    def get_channel(self, name: str) -> Channel | None:
        return self._channels.get(name)

    def list_channels(self) -> list[dict]:
        """List all channels with status."""
        return [
            {
                "name": ch.name,
                "connected": ch.is_connected,
            }
            for ch in self._channels.values()
        ]

    @property
    def connected_count(self) -> int:
        return sum(1 for ch in self._channels.values() if ch.is_connected)
