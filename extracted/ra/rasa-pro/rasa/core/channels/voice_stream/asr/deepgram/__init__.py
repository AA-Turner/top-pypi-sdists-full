"""TODO: remove this re-export in Rasa 4.0."""

from rasa.api.voice.asr.v1.deepgram import (
    DEEPGRAM_API_V1 as DEEPGRAM_API_V1,
)
from rasa.api.voice.asr.v1.deepgram import (
    DEFAULT_ENDPOINT as DEFAULT_ENDPOINT,
)
from rasa.api.voice.asr.v1.deepgram import (
    DEFAULT_ENDPOINTING as DEFAULT_ENDPOINTING,
)
from rasa.api.voice.asr.v1.deepgram import (
    DEFAULT_MODEL as DEFAULT_MODEL,
)
from rasa.api.voice.asr.v1.deepgram import (
    DEFAULT_SMART_FORMAT as DEFAULT_SMART_FORMAT,
)
from rasa.api.voice.asr.v1.deepgram import (
    DEFAULT_UTTERANCE_END_MS as DEFAULT_UTTERANCE_END_MS,
)
from rasa.api.voice.asr.v1.deepgram import (
    DeepgramASR as DeepgramASR,
)
from rasa.api.voice.asr.v1.deepgram import (
    DeepgramASRConfig as DeepgramASRConfig,
)
from rasa.api.voice.asr.v1.deepgram import (
    DeepgramASRConfigBase as DeepgramASRConfigBase,
)
from rasa.api.voice.asr.v1.deepgram import (
    DeepgramV1ASRConfig as DeepgramV1ASRConfig,
)
from rasa.api.voice.asr.v1.deepgram_flux import (
    DEEPGRAM_API_V2 as DEEPGRAM_API_V2,
)
from rasa.api.voice.asr.v1.deepgram_flux import (
    DeepgramFluxASR as DeepgramFluxASR,
)
from rasa.api.voice.asr.v1.deepgram_flux import (
    DeepgramFluxASRConfig as DeepgramFluxASRConfig,
)
from rasa.api.voice.asr.v1.deepgram_flux import constants as _flux_constants

# Flux defaults kept under the names they had before Flux got its own package.
DEFAULT_FLUX_ENDPOINT = _flux_constants.DEFAULT_ENDPOINT
DEFAULT_FLUX_MODEL = _flux_constants.DEFAULT_MODEL
