"""Which channel a chat is on, from its `channel_id` (Instagram TDD §5).

`Chat.channel_id` is required, written once when the chat is created (from its account) and never changes:
`whatsapp_<phone_number_id>` or `instagram_<ig_id>`. This is the ONLY function that reads the prefix, so the day
a `channel` field exists it changes here and nowhere else.

Anything that is not an Instagram id is WhatsApp: every chat written before Instagram existed is a WhatsApp chat,
whatever its `channel_id` looks like.
"""
from ..utils.types.channel_types import Channel

INSTAGRAM_CHANNEL_PREFIX = "instagram_"


def channel_of(channel_id: str) -> Channel:
    if channel_id and channel_id.startswith(INSTAGRAM_CHANNEL_PREFIX):
        return Channel.INSTAGRAM
    return Channel.WHATSAPP


def instagram_channel_id(ig_id: str) -> str:
    """The `Chat.channel_id` of a chat of the Instagram account `ig_id`."""
    return f"{INSTAGRAM_CHANNEL_PREFIX}{ig_id}"
