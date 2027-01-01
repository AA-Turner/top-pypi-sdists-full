"""Configuration for the Azure TTS engine."""

from typing import ClassVar, FrozenSet, Optional

from rasa.api.voice.tts.v1.azure.constants import DEFAULT_REGION
from rasa.api.voice.tts.v1.config import TTSEngineConfig


class AzureTTSConfig(TTSEngineConfig):
    """Configuration for Azure TTS.

    Attributes:
        speech_region: Azure speech service region.
        endpoint: Custom REST endpoint URL, ``http://`` or ``https://``. If
            None, constructed from speech_region.
        ws_endpoint: Custom Speech SDK websocket URL. If None, constructed
            from speech_region.
        timeout: Request timeout in seconds.
    """

    endpoint_schemes: ClassVar[FrozenSet[str]] = frozenset({"http", "https"})

    speech_region: str = DEFAULT_REGION
    ws_endpoint: Optional[str] = None
