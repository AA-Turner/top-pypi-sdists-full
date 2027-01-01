"""Mantle speech provider reconnect contract — version 1.

Reconnecting ASR and TTS provider connections that drop mid-call.

- ``ReconnectConfig``: the ``reconnect`` block of an ASR or TTS config.
- ``ReconnectAttemptsExhausted``: raised when every reconnect attempt failed.

The retry policy itself (which errors to retry, the backoff, and the retry
loop) is internal and version-independent, in ``rasa.api.voice.reconnect``.
"""

from rasa.api.voice.reconnect.v1.config import ReconnectConfig
from rasa.api.voice.reconnect.v1.errors import ReconnectAttemptsExhausted

__all__ = ["ReconnectAttemptsExhausted", "ReconnectConfig"]
