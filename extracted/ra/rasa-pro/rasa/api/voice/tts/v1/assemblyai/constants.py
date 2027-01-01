"""AssemblyAI TTS defaults and protocol limits."""

DEFAULT_ENDPOINT = "wss://tts.us.assemblyai.com/v1/ws"

DEFAULT_VOICE = "aai-jane"

MAX_GENERATE_TEXT_LENGTH = 2000

KEEP_ALIVE_INTERVAL_SECONDS = 60

# AssemblyAI sends a request's word boundaries after its FlushDone, and
# sometimes not at all. Live they arrived within 15 ms; the wait is kept
# short because a missing frame delays the next bot message by this much.
# https://www.assemblyai.com/docs/tts/word-boundaries
WORD_BOUNDARIES_TIMEOUT_SECONDS = 0.1

LANGUAGE_NAMES = {
    "de": "german",
    "en": "english",
    "es": "spanish",
    "fr": "french",
    "it": "italian",
    "pt": "portuguese",
}
