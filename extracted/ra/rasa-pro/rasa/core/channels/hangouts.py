"""CALM compatibility wrapper for the v1 hangouts channel."""

from __future__ import annotations

import rasa.api.channels.v1.hangouts as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class HangoutsOutput(_v1.HangoutsOutput, OutputChannel):
    """Compatibility import for the v1 HangoutsOutput channel."""


class HangoutsInput(_v1.HangoutsInput, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 HangoutsInput channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
