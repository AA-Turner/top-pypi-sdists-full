"""Configuration for the Rime TTS engine."""

from typing import Optional

from pydantic import Field

from rasa.api.voice.tts.v1.config import TTSEngineConfig


class RimeTTSConfig(TTSEngineConfig):
    """Rime TTS variable parameters.

    See get_default_config() for default values.
    """

    # Rime TTS calls "voice" as "speaker"
    # the voice used for synthesis
    speaker: Optional[str] = None

    # Model ID to be used for synthesis
    model_id: Optional[str] = None

    # Adjusts the speed of speech. Zero or less cannot be a speed; the upper
    # limit is left to Rime.
    speed_alpha: Optional[float] = Field(default=None, gt=0)

    # Controls how text is segmented for synthesis.
    segment: Optional[str] = None

    # Skips text normalization of the input text prior to synthesizing
    # audio. This will reduce latency at the cost of some possible
    # mispronunciation of digits and abbreviations.
    no_text_normalization: Optional[bool] = None
