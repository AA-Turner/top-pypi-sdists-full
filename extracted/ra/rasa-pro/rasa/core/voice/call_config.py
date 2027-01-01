"""Voice settings a channel resolves for each call."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from rasa.core.voice.interruptions import InterruptionConfig
from rasa.core.voice.silence import SilenceTimeoutSource


class CallSilenceTimeout(BaseModel):
    """The silence timeout a call starts with, and where it was configured."""

    model_config = ConfigDict(frozen=True)

    timeout: float
    """Seconds of silence before the call's silence timeout fires."""

    source: SilenceTimeoutSource
    """The channel, the agent, or the default. Never ``step``."""


class VoiceCallConfig(BaseModel):
    """Voice settings configured for one call.

    Built at the start of a call from the channel and ``agent.yml``, and passed
    to the engine so a new per-call setting does not need new parameters. It
    holds what was configured, not runtime state: the silence timeout in effect
    can change during a call and lives on the call state.
    """

    model_config = ConfigDict(frozen=True)

    silence_timeout: float
    """Silence timeout configured for the call, in seconds."""

    silence_timeout_source: SilenceTimeoutSource
    """Where ``silence_timeout`` was set: the channel, the agent, or the default.

    Never ``step``: a step's timeout is resolved per turn, not per call.
    """

    interruptions: InterruptionConfig
