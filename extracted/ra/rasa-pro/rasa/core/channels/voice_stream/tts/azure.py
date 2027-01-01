"""TODO: remove this re-export in Rasa 4.0."""

from rasa.api.voice.tts.v1.azure import AzureTTS as AzureTTS
from rasa.api.voice.tts.v1.azure import AzureTTSConfig as AzureTTSConfig
from rasa.api.voice.tts.v1.azure.engine import (
    _AudioOutputCallback as _AudioOutputCallback,
)
from rasa.api.voice.tts.v1.azure.engine import (
    word_boundary_to_timestamps as word_boundary_to_timestamps,
)
