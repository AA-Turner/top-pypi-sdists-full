"""Deepgram Nova ASR defaults, and protocol values Flux shares."""

from typing import Mapping

from typing_extensions import Literal

from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
)

DEEPGRAM_API_V1: Literal["v1"] = "v1"

DEFAULT_ENDPOINT = "wss://api.deepgram.com/v1/listen"
DEFAULT_NOVA_MODEL = "nova-3"
DEFAULT_MODEL = DEFAULT_NOVA_MODEL
DEFAULT_ENDPOINTING = 400
DEFAULT_SMART_FORMAT = True
DEFAULT_UTTERANCE_END_MS = 1000

DEEPGRAM_REQUEST_ID_HEADER = "dg-request-id"
# Deepgram's name for each channel audio format, on both listen APIs.
AUDIO_ENCODINGS: Mapping[AudioFormat, str] = {
    MULAW_8KHZ: "mulaw",
    L16_16KHZ: "linear16",
    L16_24KHZ: "linear16",
    L16_48KHZ: "linear16",
}
