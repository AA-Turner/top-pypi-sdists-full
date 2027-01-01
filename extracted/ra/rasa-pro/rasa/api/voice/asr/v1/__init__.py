"""Mantle ASR engine contract — version 1.

A custom engine that streams over a websocket subclasses
``WebSocketASREngine`` and implements ``name``, ``from_config_dict``,
``get_websocket_url``, ``get_request_headers`` and
``engine_event_to_asr_event``. The base class passes audio bytes through
unchanged; override ``rasa_audio_bytes_to_engine_bytes`` for providers that
need another format. Engines on another transport subclass ``ASREngine``.
Builtin engines are exported for subclasses.

Shared audio types live in ``rasa.api.voice.v1``.
"""

from __future__ import annotations

import importlib
from typing import Any

from rasa.api.voice.asr.v1.base import (
    ASR_METADATA_PROVIDER_KEY,
    ASR_METADATA_REQUEST_ID_KEY,
    ASREngine,
    WebSocketASREngine,
)
from rasa.api.voice.asr.v1.config import (
    ASREngineConfig,
    ASRLanguageMapEntry,
)
from rasa.api.voice.asr.v1.events import (
    ASREvent,
    NewTranscript,
    UserIsSpeaking,
    UserSilence,
)
from rasa.api.voice.asr.v1.exceptions import ASRConfigError, ASRError

_BUILTIN_MODULES = {
    "AzureASR": "rasa.api.voice.asr.v1.azure",
    "AzureASRConfig": "rasa.api.voice.asr.v1.azure",
    "DeepgramASR": "rasa.api.voice.asr.v1.deepgram",
    "DeepgramASRConfig": "rasa.api.voice.asr.v1.deepgram",
    "DeepgramFluxASR": "rasa.api.voice.asr.v1.deepgram_flux",
    "DeepgramFluxASRConfig": "rasa.api.voice.asr.v1.deepgram_flux",
    "ElevenLabsASR": "rasa.api.voice.asr.v1.elevenlabs",
    "ElevenLabsASRConfig": "rasa.api.voice.asr.v1.elevenlabs",
    "AssemblyAIASR": "rasa.api.voice.asr.v1.assemblyai",
    "AssemblyAIASRConfig": "rasa.api.voice.asr.v1.assemblyai",
    "InworldASR": "rasa.api.voice.asr.v1.inworld",
    "InworldASRConfig": "rasa.api.voice.asr.v1.inworld",
    "SpeechmaticsASR": "rasa.api.voice.asr.v1.speechmatics",
    "SpeechmaticsASRConfig": "rasa.api.voice.asr.v1.speechmatics",
    "GradiumASR": "rasa.api.voice.asr.v1.gradium",
    "GradiumASRConfig": "rasa.api.voice.asr.v1.gradium",
}

__all__ = [
    "ASR_METADATA_PROVIDER_KEY",
    "ASR_METADATA_REQUEST_ID_KEY",
    "ASRConfigError",
    "ASREngine",
    "ASREngineConfig",
    "ASRError",
    "ASREvent",
    "ASRLanguageMapEntry",
    "NewTranscript",
    "UserIsSpeaking",
    "UserSilence",
    "WebSocketASREngine",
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
