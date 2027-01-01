"""Rime TTS defaults."""

DEFAULT_ENDPOINT = "wss://users-ws.rime.ai/ws3"

DEFAULT_MODEL = "coda"

DEFAULT_LANGUAGE = "en"

DEFAULT_VOICE = "astra"

DEFAULT_SPEED_ALPHA = 1.0

# Synthesize immediately for low latency.
DEFAULT_SEGMENT = "immediate"

DEFAULT_NO_TEXT_NORMALIZATION = False

# Highest sample rate Rime produces. Channel audio above it is requested at this
# rate and resampled up (L16 48 kHz).
MAX_SAMPLE_RATE = 24000
