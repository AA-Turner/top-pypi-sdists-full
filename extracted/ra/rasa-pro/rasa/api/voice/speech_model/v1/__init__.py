"""Speech model contract and built-in providers — version 1."""

from __future__ import annotations

import importlib
from typing import Any

from rasa.api.voice.speech_model.v1.constants import DELEGATE_TOOL_NAME
from rasa.api.voice.speech_model.v1.engine import (
    BackgroundInputHandler,
    InterruptPlayback,
    OpenAICompatibleSpeechModel,
    OutputAudioSender,
    RealtimeSpeechModelConfig,
    SpeechModel,
)
from rasa.api.voice.speech_model.v1.exceptions import (
    SpeechModelConfigException,
    SpeechModelConnectionException,
)

_BUILTIN_MODULES = {
    "OpenAILiveConfig": "rasa.api.voice.speech_model.v1.openai_live",
    "OpenAILiveEngine": "rasa.api.voice.speech_model.v1.openai_live",
    "OpenAIRealtimeConfig": "rasa.api.voice.speech_model.v1.openai",
    "OpenAIRealtimeEngine": "rasa.api.voice.speech_model.v1.openai",
    "PolyAIDialogConfig": "rasa.api.voice.speech_model.v1.polyai",
    "PolyAIDialogEngine": "rasa.api.voice.speech_model.v1.polyai",
    "RimePrismConfig": "rasa.api.voice.speech_model.v1.rime_prism",
    "RimePrismEngine": "rasa.api.voice.speech_model.v1.rime_prism",
}

__all__ = [
    "BackgroundInputHandler",
    "DELEGATE_TOOL_NAME",
    "InterruptPlayback",
    "OpenAICompatibleSpeechModel",
    "OutputAudioSender",
    "RealtimeSpeechModelConfig",
    "SpeechModel",
    "SpeechModelConfigException",
    "SpeechModelConnectionException",
    *_BUILTIN_MODULES,
]


def __getattr__(name: str) -> Any:
    """Load a builtin provider on first access so provider SDKs stay lazy."""
    module_name = _BUILTIN_MODULES.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(importlib.import_module(module_name), name)
    globals()[name] = value
    return value
