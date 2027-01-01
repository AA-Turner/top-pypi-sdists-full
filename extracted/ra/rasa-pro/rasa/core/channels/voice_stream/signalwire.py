"""CALM compatibility wrapper for the v1 signalwire channel."""

from __future__ import annotations

import rasa.api.channels.v1.voice_stream.signalwire as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class SignalWireOutputChannel(_v1.SignalWireOutputChannel, OutputChannel):
    """Compatibility import for the v1 SignalWireOutputChannel channel."""


class SignalWireInputChannel(  # type: ignore[misc]
    _v1.SignalWireInputChannel, InputChannel
):
    """Compatibility import for the v1 SignalWireInputChannel channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
