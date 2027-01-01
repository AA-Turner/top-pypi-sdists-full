"""CALM compatibility wrapper for the v1 vier cvg channel."""

from __future__ import annotations

import rasa.api.channels.v1.vier_cvg as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class CVGOutput(_v1.CVGOutput, OutputChannel):
    """Compatibility import for the v1 CVGOutput channel."""


class CVGInput(_v1.CVGInput, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 CVGInput channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
