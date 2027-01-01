"""Azure TTS engine package."""

from rasa.api.voice.tts.v1.azure.config import AzureTTSConfig
from rasa.api.voice.tts.v1.azure.engine import AzureTTS

__all__ = [
    "AzureTTS",
    "AzureTTSConfig",
]
