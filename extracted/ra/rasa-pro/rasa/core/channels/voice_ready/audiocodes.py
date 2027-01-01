"""CALM compatibility wrapper for the v1 audiocodes channel."""

from __future__ import annotations

import rasa.api.channels.v1.voice_ready.audiocodes as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class AudiocodesInput(_v1.AudiocodesInput, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 AudiocodesInput channel."""


class AudiocodesOutput(_v1.AudiocodesOutput, OutputChannel):
    """Compatibility import for the v1 AudiocodesOutput channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
