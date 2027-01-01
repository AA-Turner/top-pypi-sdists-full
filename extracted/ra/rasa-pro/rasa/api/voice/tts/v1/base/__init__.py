"""Base classes for TTS engines.

``TTSEngine`` (``engine``) is the contract every engine implements.
``WebSocketTTSEngine`` (``websocket_engine``) adds the connection handling for
providers that stream over one websocket. Both are importable from here and
from ``rasa.api.voice.tts.v1``.

The types that ``rasa.api.voice.tts.v1.base`` defined before it became a
package (errors, configs, timestamps, ``StreamState``, ``TTSResponse``) are
importable from here too, so existing imports keep working. New code imports
them from ``rasa.api.voice.tts.v1``.
"""

from rasa.api.voice.tts.v1.base.engine import TTSEngine
from rasa.api.voice.tts.v1.base.websocket_engine import WebSocketTTSEngine
from rasa.api.voice.tts.v1.config import TTSEngineConfig, TTSLanguageMapEntry
from rasa.api.voice.tts.v1.exceptions import (
    TTS_PROVIDER_FAILURES,
    TTSConfigError,
    TTSError,
)
from rasa.api.voice.tts.v1.response import TTSResponse
from rasa.api.voice.tts.v1.types import (
    StreamState,
    TTSWordTimestamp,
    TTSWordTimestamps,
)

__all__ = [
    "TTS_PROVIDER_FAILURES",
    "StreamState",
    "TTSConfigError",
    "TTSEngine",
    "TTSEngineConfig",
    "TTSError",
    "TTSLanguageMapEntry",
    "TTSResponse",
    "TTSWordTimestamp",
    "TTSWordTimestamps",
    "WebSocketTTSEngine",
]
