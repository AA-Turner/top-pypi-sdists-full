"""Deepgram Flux ASR defaults and protocol values."""

from typing_extensions import Literal

DEEPGRAM_API_V2: Literal["v2"] = "v2"

DEFAULT_ENDPOINT = "wss://api.deepgram.com/v2/listen"
DEFAULT_MODEL = "flux-general-en"
