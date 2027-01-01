"""CALM compatibility wrapper for the v1 webexteams channel."""

from __future__ import annotations

import rasa.api.channels.v1.webexteams as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class WebexTeamsBot(_v1.WebexTeamsBot, OutputChannel):
    """Compatibility import for the v1 WebexTeamsBot channel."""


class WebexTeamsInput(_v1.WebexTeamsInput, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 WebexTeamsInput channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
