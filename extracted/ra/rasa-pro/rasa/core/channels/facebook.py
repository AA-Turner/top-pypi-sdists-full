"""CALM compatibility wrapper for the v1 facebook channel."""

from __future__ import annotations

import rasa.api.channels.v1.facebook as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class MessengerBot(_v1.MessengerBot, OutputChannel):
    """Compatibility import for the v1 MessengerBot channel."""


class FacebookInput(_v1.FacebookInput, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 FacebookInput channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
