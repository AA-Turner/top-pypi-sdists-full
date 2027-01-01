"""CALM compatibility wrapper for the v1 audiocodes channel."""

from __future__ import annotations

import rasa.api.channels.v1.voice_stream.audiocodes as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class AudiocodesVoiceOutputChannel(_v1.AudiocodesVoiceOutputChannel, OutputChannel):
    """Compatibility import for the v1 AudiocodesVoiceOutputChannel channel."""


class AudiocodesVoiceInputChannel(  # type: ignore[misc]
    _v1.AudiocodesVoiceInputChannel, InputChannel
):
    """Compatibility import for the v1 AudiocodesVoiceInputChannel channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
