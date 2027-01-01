"""CALM compatibility wrapper for the v1 slack channel."""

from __future__ import annotations

import rasa.api.channels.v1.slack as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class SlackBot(_v1.SlackBot, OutputChannel):
    """Compatibility import for the v1 SlackBot channel."""


class SlackInput(_v1.SlackInput, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 SlackInput channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
