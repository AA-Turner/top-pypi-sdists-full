"""Actions, playback markers and media modes used by the voice channel."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import (
    Any,
    Dict,
    Optional,
)

from pydantic import BaseModel

from rasa.core.channels.voice_stream.audio_bytes import RasaAudioBytes
from rasa.core.voice.event_composition.events.input_events import MarkerType
from rasa.shared.core.playback_marker import PlaybackPosition


@dataclass
class VoiceChannelAction:
    pass


@dataclass
class NewAudioAction(VoiceChannelAction):
    audio_bytes: RasaAudioBytes


@dataclass
class EndConversationAction(VoiceChannelAction):
    pass


@dataclass
class ContinueConversationAction(VoiceChannelAction):
    pass


@dataclass
class TextInputAction(VoiceChannelAction):
    text: str


@dataclass
class DTMFInputAction(VoiceChannelAction):
    digit: str


@dataclass
class PlaybackMarkerAckAction(VoiceChannelAction):
    """The client echoed a playback marker back to the channel."""

    marker_id: str


@dataclass
class BotPlaybackStartedAction(VoiceChannelAction):
    """The client reported that bot audio playback started (non-marker channels)."""


@dataclass
class BotPlaybackStoppedAction(VoiceChannelAction):
    """The client reported that bot audio playback finished (non-marker channels)."""


class MarkerInput(BaseModel):
    recipient_id: str
    marker_type: MarkerType
    position: Optional[PlaybackPosition] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class MarkerMessageOutput:
    message_id: str
    message: str


class VoiceMediaMode(str, Enum):
    CASCADED = "cascaded"
    SPEECH_MODEL = "speech_model"
