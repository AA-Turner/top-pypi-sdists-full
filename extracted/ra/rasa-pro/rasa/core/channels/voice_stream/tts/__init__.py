"""TODO: remove this re-export in Rasa 4.0."""

from rasa.api.voice.tts._builtins import (
    BUILT_IN_TTS_ENGINES as BUILT_IN_TTS_ENGINES,
)
from rasa.api.voice.tts._builtins import load_azure as load_azure
from rasa.api.voice.tts._builtins import load_cartesia as load_cartesia
from rasa.api.voice.tts._builtins import load_deepgram as load_deepgram
from rasa.api.voice.tts._builtins import load_deepgram_flux as load_deepgram_flux
from rasa.api.voice.tts._builtins import load_elevenlabs as load_elevenlabs
from rasa.api.voice.tts._builtins import load_rime as load_rime
from rasa.api.voice.tts.v1 import (
    TTSConfigError as TTSConfigError,
)
from rasa.api.voice.tts.v1 import (
    TTSEngine as TTSEngine,
)
from rasa.api.voice.tts.v1 import (
    TTSEngineConfig as TTSEngineConfig,
)
from rasa.api.voice.tts.v1 import (
    TTSError as TTSError,
)
from rasa.core.channels.voice_stream.tts.tts_cache import TTSCache as TTSCache

__all__ = [
    "BUILT_IN_TTS_ENGINES",
    "TTSCache",
    "TTSConfigError",
    "TTSEngine",
    "TTSEngineConfig",
    "TTSError",
]
