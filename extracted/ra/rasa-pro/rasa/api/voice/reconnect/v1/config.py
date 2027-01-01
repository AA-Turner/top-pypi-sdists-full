"""The ``reconnect`` block of an ASR or TTS engine config."""

from pydantic import BaseModel, ConfigDict, Field


class ReconnectConfig(BaseModel):
    """Reconnect settings for an engine's provider connection.

    Set as the ``reconnect`` block of an ASR or TTS config, e.g.::

        asr:
          name: deepgram
          reconnect:
            max_attempts: 5

    Omitted fields keep their defaults, so reconnecting is on unless
    ``max_attempts`` is ``0``.

    Attributes:
        max_attempts: How many times to try reconnecting after the provider
            connection drops unexpectedly. ``0`` disables reconnecting.
        initial_backoff: Seconds to wait before the second attempt. The first
            attempt starts immediately; the wait doubles after each failed
            attempt.
        max_backoff: Upper bound in seconds for the wait between attempts.
        attempt_timeout: Seconds one attempt may take before it is abandoned
            and counted as failed. Without it, a provider that accepts the
            connection but never completes the handshake would hold the
            caller in silence for the client library's own timeout (10-30s)
            per attempt.
    """

    max_attempts: int = Field(default=3, ge=0)
    initial_backoff: float = Field(default=0.2, ge=0)
    max_backoff: float = Field(default=2.0, ge=0)
    attempt_timeout: float = Field(default=3.0, gt=0)

    # Reject typos such as ``max_attempt`` instead of silently using defaults.
    model_config = ConfigDict(frozen=True, extra="forbid")
