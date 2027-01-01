"""CALM compatibility wrapper for the v1 jambonz channel."""

from __future__ import annotations

import rasa.api.channels.v1.voice_ready.jambonz as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class JambonzVoiceReadyInput(  # type: ignore[misc]
    _v1.JambonzVoiceReadyInput, InputChannel
):
    """Compatibility import for the v1 JambonzVoiceReadyInput channel."""


class JambonzWebsocketOutput(_v1.JambonzWebsocketOutput, OutputChannel):
    """Compatibility import for the v1 JambonzWebsocketOutput channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
