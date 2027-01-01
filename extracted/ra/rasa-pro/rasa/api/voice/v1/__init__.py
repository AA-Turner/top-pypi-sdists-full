"""Mantle shared voice types — version 1.

Audio types used by ASR and TTS signatures live here so those engines can
version independently of each other.
"""

from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioEncoding,
    AudioFormat,
    CurrentLanguageConfig,
    RasaAudioBytes,
    get_supported_audio_formats,
    is_supported_audio_format,
)

__all__ = [
    "AudioEncoding",
    "AudioFormat",
    "CurrentLanguageConfig",
    "L16_16KHZ",
    "L16_24KHZ",
    "L16_48KHZ",
    "MULAW_8KHZ",
    "RasaAudioBytes",
    "get_supported_audio_formats",
    "is_supported_audio_format",
]
