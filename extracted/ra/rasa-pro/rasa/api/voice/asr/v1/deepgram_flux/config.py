"""Configuration for the Deepgram Flux ASR engine."""

from typing import Optional

from pydantic import Field
from typing_extensions import Literal

from rasa.api.voice.asr.v1.deepgram.config import DeepgramASRConfigBase
from rasa.api.voice.asr.v1.deepgram_flux.constants import DEEPGRAM_API_V2


class DeepgramFluxASRConfig(DeepgramASRConfigBase):
    """Configuration for Deepgram Flux ASR."""

    version: Literal["v2"] = DEEPGRAM_API_V2
    eot_threshold: Optional[float] = Field(default=None, ge=0, le=1)
    eot_timeout_ms: Optional[int] = Field(default=None, gt=0)
