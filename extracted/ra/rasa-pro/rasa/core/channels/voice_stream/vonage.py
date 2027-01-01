"""CALM compatibility wrapper for the v1 vonage channel."""

from __future__ import annotations

import rasa.api.channels.v1.voice_stream.vonage as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class VonageOutputChannel(_v1.VonageOutputChannel, OutputChannel):
    """Compatibility import for the v1 VonageOutputChannel channel."""


class VonageInputChannel(_v1.VonageInputChannel, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 VonageInputChannel channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
