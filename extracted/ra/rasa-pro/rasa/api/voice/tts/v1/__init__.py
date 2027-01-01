"""Mantle TTS engine contract — version 1.

A custom engine subclasses ``TTSEngine`` and implements ``name`` and
``from_config_dict``. The base class provides one-shot streaming and wraps
audio bytes in ``RasaAudioBytes`` by default; override those methods when a
provider needs different behavior. Builtin engines are exported for subclasses.

An engine whose provider streams over one websocket subclasses
``WebSocketTTSEngine`` instead. It implements ``get_websocket_url``,
``get_request_headers``, ``send_text_chunk``, ``signal_text_done``,
``signal_interrupt`` and ``stream_audio_events``, writing them with
``send_messages`` and ``read_messages`` / ``read_json_messages``. The base class
opens, closes and reconnects the websocket.

Shared audio types live in ``rasa.api.voice.v1``.
"""

from __future__ import annotations

import importlib
from typing import Any

from rasa.api.voice.tts.v1.base.engine import TTSEngine
from rasa.api.voice.tts.v1.base.websocket_engine import WebSocketTTSEngine
from rasa.api.voice.tts.v1.config import (
    StreamingConfig,
    TTSEngineConfig,
    TTSLanguageMapEntry,
)
from rasa.api.voice.tts.v1.exceptions import TTSConfigError, TTSError
from rasa.api.voice.tts.v1.response import TTSResponse
from rasa.api.voice.tts.v1.types import StreamState, TTSWordTimestamp, TTSWordTimestamps

_BUILTIN_MODULES = {
    "AzureTTS": "rasa.api.voice.tts.v1.azure",
    "AzureTTSConfig": "rasa.api.voice.tts.v1.azure",
    "CartesiaTTS": "rasa.api.voice.tts.v1.cartesia",
    "CartesiaTTSConfig": "rasa.api.voice.tts.v1.cartesia",
    "DeepgramFluxTTS": "rasa.api.voice.tts.v1.deepgram_flux",
    "DeepgramFluxTTSConfig": "rasa.api.voice.tts.v1.deepgram_flux",
    "DeepgramTTS": "rasa.api.voice.tts.v1.deepgram",
    "DeepgramTTSConfig": "rasa.api.voice.tts.v1.deepgram",
    "ElevenLabsTTS": "rasa.api.voice.tts.v1.elevenlabs",
    "ElevenLabsTTSConfig": "rasa.api.voice.tts.v1.elevenlabs",
    "AssemblyAITTS": "rasa.api.voice.tts.v1.assemblyai",
    "AssemblyAITTSConfig": "rasa.api.voice.tts.v1.assemblyai",
    "InworldTTS": "rasa.api.voice.tts.v1.inworld",
    "InworldTTSConfig": "rasa.api.voice.tts.v1.inworld",
    "RimeTTS": "rasa.api.voice.tts.v1.rime",
    "RimeTTSConfig": "rasa.api.voice.tts.v1.rime",
    "GradiumTTS": "rasa.api.voice.tts.v1.gradium",
    "GradiumTTSConfig": "rasa.api.voice.tts.v1.gradium",
}

__all__ = [
    "StreamState",
    "StreamingConfig",
    "TTSConfigError",
    "TTSEngine",
    "TTSEngineConfig",
    "TTSError",
    "TTSLanguageMapEntry",
    "TTSResponse",
    "TTSWordTimestamp",
    "TTSWordTimestamps",
    "WebSocketTTSEngine",
    *_BUILTIN_MODULES,
]


def __getattr__(name: str) -> Any:
    """Load a builtin engine on first access so optional SDKs stay lazy."""
    module_name = _BUILTIN_MODULES.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(importlib.import_module(module_name), name)
    globals()[name] = value
    return value
