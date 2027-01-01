"""CALM compatibility wrapper for the v1 twilio media streams channel."""

from __future__ import annotations

import rasa.api.channels.v1.voice_stream.twilio_media_streams as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class TwilioMediaStreamsOutputChannel(
    _v1.TwilioMediaStreamsOutputChannel, OutputChannel
):
    """Compatibility import for the v1 TwilioMediaStreamsOutputChannel channel."""


class TwilioMediaStreamsInputChannel(  # type: ignore[misc]
    _v1.TwilioMediaStreamsInputChannel, InputChannel
):
    """Compatibility import for the v1 TwilioMediaStreamsInputChannel channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
