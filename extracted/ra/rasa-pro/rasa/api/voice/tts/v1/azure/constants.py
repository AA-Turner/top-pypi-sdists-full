"""Azure TTS defaults and endpoint templates."""

# Azure reports audio positions in 100-nanosecond ticks.
TICKS_PER_SECOND = 10_000_000

DEFAULT_REGION = "eastus"

DEFAULT_LANGUAGE = "en-US"

DEFAULT_VOICE = "en-US-JennyNeural"

REST_ENDPOINT_TEMPLATE = (
    "https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
)

WS_ENDPOINT_TEMPLATE = (
    "wss://{region}.tts.speech.microsoft.com/cognitiveservices/websocket/v2"
)
