"""TODO: remove this re-export in Rasa 4.0."""

from rasa.api.voice.tts.v1.elevenlabs import ElevenLabsTTS as ElevenLabsTTS
from rasa.api.voice.tts.v1.elevenlabs import ElevenLabsTTSConfig as ElevenLabsTTSConfig
from rasa.api.voice.tts.v1.elevenlabs.constants import (
    DEFAULT_ENDPOINT as ELEVENLABS_TTD_ENDPOINT,
)
from rasa.api.voice.tts.v1.elevenlabs.constants import (
    DEFAULT_MODEL as ELEVENLABS_DEFAULT_MODEL_ID,
)
from rasa.api.voice.tts.v1.elevenlabs.constants import (
    DIALOGUE_MODEL_PREFIXES as ELEVENLABS_DIALOGUE_MODEL_PREFIXES,
)
from rasa.api.voice.tts.v1.elevenlabs.engine import (
    _alignment_timestamps as _alignment_timestamps,
)

__all__ = [
    "ELEVENLABS_DEFAULT_MODEL_ID",
    "ELEVENLABS_DIALOGUE_MODEL_PREFIXES",
    "ELEVENLABS_TTD_ENDPOINT",
    "ElevenLabsTTS",
    "ElevenLabsTTSConfig",
    "_alignment_timestamps",
]
