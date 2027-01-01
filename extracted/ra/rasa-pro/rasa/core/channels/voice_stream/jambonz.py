"""CALM compatibility wrapper for the v1 jambonz channel."""

from __future__ import annotations

import rasa.api.channels.v1.voice_stream.jambonz as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class JambonzStreamOutputChannel(_v1.JambonzStreamOutputChannel, OutputChannel):
    """Compatibility import for the v1 JambonzStreamOutputChannel channel."""


class JambonzStreamInputChannel(  # type: ignore[misc]
    _v1.JambonzStreamInputChannel, InputChannel
):
    """Compatibility import for the v1 JambonzStreamInputChannel channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
