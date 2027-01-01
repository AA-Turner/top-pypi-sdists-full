"""Builtin ASR short names for the current published version."""

from __future__ import annotations

from typing import Callable, Dict, Type

from rasa.api.voice.asr.v1.base import ASREngine


def load_azure() -> Type[ASREngine]:
    from rasa.api.voice.asr.v1.azure import AzureASR

    return AzureASR


def load_deepgram() -> Type[ASREngine]:
    from rasa.api.voice.asr.v1.deepgram import DeepgramASR

    return DeepgramASR


def load_speechmatics() -> Type[ASREngine]:
    from rasa.api.voice.asr.v1.speechmatics import SpeechmaticsASR

    return SpeechmaticsASR


def load_elevenlabs() -> Type[ASREngine]:
    from rasa.api.voice.asr.v1.elevenlabs import ElevenLabsASR

    return ElevenLabsASR


def load_assemblyai() -> Type[ASREngine]:
    from rasa.api.voice.asr.v1.assemblyai import AssemblyAIASR

    return AssemblyAIASR


def load_inworld() -> Type[ASREngine]:
    from rasa.api.voice.asr.v1.inworld import InworldASR

    return InworldASR


def load_deepgram_flux() -> Type[ASREngine]:
    from rasa.api.voice.asr.v1.deepgram_flux import DeepgramFluxASR

    return DeepgramFluxASR


def load_gradium() -> Type[ASREngine]:
    from rasa.api.voice.asr.v1.gradium import GradiumASR

    return GradiumASR


BUILT_IN_ASR_ENGINES: Dict[str, Callable[..., Type[ASREngine]]] = {
    "azure": load_azure,
    "deepgram": load_deepgram,
    "speechmatics": load_speechmatics,
    "elevenlabs": load_elevenlabs,
    "assemblyai": load_assemblyai,
    "inworld": load_inworld,
    "deepgram_flux": load_deepgram_flux,
    "gradium": load_gradium,
}
