"""CALM compatibility wrapper for the v1 botframework channel."""

from __future__ import annotations

import rasa.api.channels.v1.botframework as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class BotFramework(_v1.BotFramework, OutputChannel):
    """Compatibility import for the v1 BotFramework channel."""


class BotFrameworkInput(_v1.BotFrameworkInput, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 BotFrameworkInput channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
