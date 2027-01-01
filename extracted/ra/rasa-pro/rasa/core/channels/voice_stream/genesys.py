"""CALM compatibility wrapper for the v1 genesys channel."""

from __future__ import annotations

import rasa.api.channels.v1.voice_stream.genesys as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class GenesysOutputChannel(_v1.GenesysOutputChannel, OutputChannel):
    """Compatibility import for the v1 GenesysOutputChannel channel."""


class GenesysInputChannel(_v1.GenesysInputChannel, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 GenesysInputChannel channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
