"""Constants shared by the voice input and output channels."""

from __future__ import annotations

DEFAULT_MIN_DELAY_BETWEEN_BOT_MESSAGES_SECONDS = 1
DEFAULT_MIN_DELAY_AFTER_FILLER_BOT_MESSAGES_SECONDS = 0.8
SPEECH_MODEL_CALL_ID_METADATA_KEY = "speech_model_call_id"

# Grace period for the agent task to drain remaining events
# (notably SessionEndedInputEvent) before being cancelled on shutdown.
AGENT_SHUTDOWN_GRACE_PERIOD_SECONDS = 30.0

# Interrupted deliveries normally settle within milliseconds. A stuck delivery
# (e.g. a hung TTS websocket) must not keep the user's next turn waiting.
RESUME_RESPONSE_DELIVERY_TIMEOUT_SECONDS = 2.0
