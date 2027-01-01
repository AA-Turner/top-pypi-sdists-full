"""Speechmatics ASR engine package."""

from rasa.api.voice.asr.v1.speechmatics.config import SpeechmaticsASRConfig
from rasa.api.voice.asr.v1.speechmatics.engine import SpeechmaticsASR

__all__ = [
    "SpeechmaticsASR",
    "SpeechmaticsASRConfig",
]
