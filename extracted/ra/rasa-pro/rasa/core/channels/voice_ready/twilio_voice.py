"""CALM compatibility wrapper for the v1 twilio voice channel."""

from __future__ import annotations

import rasa.api.channels.v1.voice_ready.twilio_voice as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class TwilioVoiceInput(_v1.TwilioVoiceInput, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 TwilioVoiceInput channel."""


class TwilioVoiceCollectingOutputChannel(
    _v1.TwilioVoiceCollectingOutputChannel, OutputChannel
):
    """Compatibility import for the v1 TwilioVoiceCollectingOutputChannel channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
