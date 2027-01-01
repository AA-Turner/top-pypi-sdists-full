"""CALM compatibility wrapper for the v1 twilio channel."""

from __future__ import annotations

import rasa.api.channels.v1.twilio as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class TwilioOutput(_v1.TwilioOutput, OutputChannel):
    """Compatibility import for the v1 TwilioOutput channel."""


class TwilioInput(_v1.TwilioInput, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 TwilioInput channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
