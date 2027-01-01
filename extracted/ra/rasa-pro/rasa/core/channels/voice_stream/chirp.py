"""CALM compatibility wrapper for the v1 chirp channel."""

from __future__ import annotations

import rasa.api.channels.v1.voice_stream.chirp as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class ChirpOutputChannel(_v1.ChirpOutputChannel, OutputChannel):
    """Compatibility import for the v1 ChirpOutputChannel channel."""


class ChirpInputChannel(_v1.ChirpInputChannel, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 ChirpInputChannel channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
