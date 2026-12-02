"""Durable destinations and backward-compatible channel conversation IDs."""
from __future__ import annotations

import base64
import json
import re
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ChannelDestination:
    channel: str
    chat_id: str
    thread_id: str = ""
    version: int = 1

    def __post_init__(self) -> None:
        if type(self.version) is not int or self.version != 1 or not isinstance(self.channel, str) or not re.fullmatch(r"[a-z][a-z_]*", self.channel):
            raise ValueError("Unsupported channel destination")
        if not isinstance(self.chat_id, str) or not self.chat_id or len(self.chat_id) > 1024:
            raise ValueError("Invalid channel destination")
        if not isinstance(self.thread_id, str) or (self.thread_id and (self.channel != "slack" or not re.fullmatch(r"\d+\.\d+", self.thread_id))):
            raise ValueError("Invalid channel thread")

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict) -> ChannelDestination:
        if not isinstance(value, dict) or set(value) != {"version", "channel", "chat_id", "thread_id"}:
            raise ValueError("Invalid destination envelope")
        return cls(**value)

    def conversation_id(self) -> str:
        if not self.thread_id:
            return f"channel-{self.channel}-{self.chat_id}"
        encoded = base64.urlsafe_b64encode(
            json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":")).encode(),
        ).decode().rstrip("=")
        return f"channel-{self.channel}-v1:{encoded}"


def channel_conversation_id(channel: str, metadata: dict) -> str:
    """Unthreaded channels retain their existing IDs, including Telegram."""
    return ChannelDestination(
        channel, str(metadata.get("chat_id", "default")),
        str(metadata.get("thread_ts") or "") if channel == "slack" else "",
    ).conversation_id()


def destination_from_conversation(conversation_id: str) -> ChannelDestination | None:
    if not conversation_id or not conversation_id.startswith("channel-"):
        return None
    channel, separator, chat_id = conversation_id[len("channel-"):].partition("-")
    if not separator:
        return None
    try:
        if channel == "slack" and chat_id.startswith("v1:"):
            encoded = chat_id[3:]
            if len(encoded) > 4096:
                return None
            data = json.loads(base64.b64decode(encoded + "=" * (-len(encoded) % 4), altchars=b"-_", validate=True))
            destination = ChannelDestination.from_dict(data)
            return destination if destination.channel == channel else None
        return ChannelDestination(channel, chat_id)
    except (ValueError, TypeError, UnicodeError):
        return None
