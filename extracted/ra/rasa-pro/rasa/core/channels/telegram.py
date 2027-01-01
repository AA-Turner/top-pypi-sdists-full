"""CALM compatibility wrapper for the v1 telegram channel."""

from __future__ import annotations

import rasa.api.channels.v1.telegram as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class TelegramOutput(_v1.TelegramOutput, OutputChannel):
    """Compatibility import for the v1 TelegramOutput channel."""


class TelegramInput(_v1.TelegramInput, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 TelegramInput channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
