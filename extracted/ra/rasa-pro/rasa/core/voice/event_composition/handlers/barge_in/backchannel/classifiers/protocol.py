"""The score a backchannel classifier returns to the detector."""

from __future__ import annotations

from typing import Optional, Protocol


class BackchannelClassifier(Protocol):
    """Score how strongly a short transcript is a backchannel.

    Implementations return a value from 0 to 1. A higher score means the
    caller is acknowledging and the agent should keep speaking. ``bot_text``
    is the utterance playing now; an implementation may ignore it.
    """

    def score(self, transcript: str, bot_text: Optional[str]) -> float:
        """Return the backchannel score for ``transcript``."""
        ...
