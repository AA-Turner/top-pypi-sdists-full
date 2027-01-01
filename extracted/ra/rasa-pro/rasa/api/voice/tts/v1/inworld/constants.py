"""Inworld TTS defaults and protocol limits."""

from typing import Final

DEFAULT_ENDPOINT = "wss://api.inworld.ai/tts/v1/voice:streamBidirectional"

DEFAULT_MODEL = "inworld-tts-2"

MAX_TEXT_UNITS = 2000

DEFAULT_VOICE = "Ashley"

DEFAULT_AUTO_MODE = True

DEFAULT_AUTO_MODE_STRATEGY: Final = "SENTENCE_BOUNDARY"
