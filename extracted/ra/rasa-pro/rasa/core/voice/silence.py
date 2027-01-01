"""Engine-neutral contract for per-step silence timeouts in the voice layer."""

from __future__ import annotations

from enum import Enum
from typing import Awaitable, Callable, Optional


class SilenceTimeoutSource(str, Enum):
    """Where an armed silence timeout comes from."""

    STEP = "step"
    """The step the caller is answering sets the timeout."""

    CHANNEL = "channel"
    """The voice channel's ``silence_timeout`` applies."""

    AGENT = "agent"
    """``voice.silence_timeout`` in ``agent.yml`` applies."""

    DEFAULT = "default"
    """Nothing is configured, so the global default applies."""


StepSilenceTimeoutResolver = Callable[[str], Awaitable[Optional[float]]]
"""Return the silence timeout of the step a caller is answering, in seconds.

Takes the sender id. Returns ``None`` when that step sets no timeout.
"""
