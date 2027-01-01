"""Builtin TTS short names for the current published version."""

from __future__ import annotations

from typing import Callable, Dict, Type

from rasa.api.voice.tts.v1.base.engine import TTSEngine
from rasa.api.voice.tts.v1.config import TTSEngineConfig


def load_azure() -> Type[TTSEngine]:
    from rasa.api.voice.tts.v1.azure import AzureTTS

    return AzureTTS


def load_cartesia() -> Type[TTSEngine]:
    from rasa.api.voice.tts.v1.cartesia import CartesiaTTS

    return CartesiaTTS


def load_deepgram() -> Type[TTSEngine]:
    from rasa.api.voice.tts.v1.deepgram import DeepgramTTS

    return DeepgramTTS


def load_elevenlabs() -> Type[TTSEngine]:
    from rasa.api.voice.tts.v1.elevenlabs import ElevenLabsTTS

    return ElevenLabsTTS


def load_assemblyai() -> Type[TTSEngine]:
    from rasa.api.voice.tts.v1.assemblyai import AssemblyAITTS

    return AssemblyAITTS


def load_deepgram_flux() -> Type[TTSEngine]:
    from rasa.api.voice.tts.v1.deepgram_flux import DeepgramFluxTTS

    return DeepgramFluxTTS


def load_rime() -> Type[TTSEngine]:
    from rasa.api.voice.tts.v1.rime import RimeTTS

    return RimeTTS


def load_gradium() -> Type[TTSEngine]:
    from rasa.api.voice.tts.v1.gradium import GradiumTTS

    return GradiumTTS


def load_inworld() -> Type[TTSEngine]:
    from rasa.api.voice.tts.v1.inworld import InworldTTS

    return InworldTTS


BUILT_IN_TTS_ENGINES: Dict[str, Callable[..., Type[TTSEngine[TTSEngineConfig]]]] = {
    "azure": load_azure,
    "cartesia": load_cartesia,
    "deepgram": load_deepgram,
    "deepgram_flux": load_deepgram_flux,
    "elevenlabs": load_elevenlabs,
    "assemblyai": load_assemblyai,
    "inworld": load_inworld,
    "rime": load_rime,
    "gradium": load_gradium,
}
