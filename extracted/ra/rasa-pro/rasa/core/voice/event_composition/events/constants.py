"""Metadata keys used by voice event composition."""

from typing import Final

TOTAL_AUDIO_DURATION_MS_METADATA_KEY: Final = "total_audio_duration_ms"
BOT_TEXT_METADATA_KEY: Final = "bot_text"
# Event id of the ``BotUttered`` a playback marker or barge-in belongs to.
RESPONSE_EVENT_ID_METADATA_KEY: Final = "response_event_id"
RESPONSE_UNHEARD_METADATA_KEY: Final = "voice_response_unheard"
