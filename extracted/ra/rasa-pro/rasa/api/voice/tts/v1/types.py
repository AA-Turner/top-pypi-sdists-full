"""Runtime types a TTS engine emits while streaming a response."""

import enum
import math
from typing import List, Optional, Union

from pydantic import (
    BaseModel,
    ConfigDict,
    field_validator,
    model_validator,
)

from rasa.api.voice.v1.audio import RasaAudioBytes


class TTSWordTimestamp(BaseModel):
    """Represent a provider-neutral word boundary for one synthesis segment."""

    word: str
    start_seconds: float
    end_seconds: float

    model_config = ConfigDict(frozen=True)

    @classmethod
    def from_provider_values(
        cls, word: object, start: object, end: object
    ) -> "TTSWordTimestamp":
        """Build one word boundary from a provider row."""
        if not isinstance(word, str):
            raise ValueError("word must be a string")
        return cls.model_validate(
            {"word": word, "start_seconds": start, "end_seconds": end}
        )

    @field_validator("start_seconds", "end_seconds", mode="before")
    @classmethod
    def _validate_timestamp_value(cls, value: object) -> float:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
        ):
            raise ValueError("timestamp must be a non-negative finite number")
        return float(value)

    @model_validator(mode="after")
    def _validate_bounds(self) -> "TTSWordTimestamp":
        if self.end_seconds < self.start_seconds:
            raise ValueError("word end is before its start")
        return self


class TTSWordTimestamps(BaseModel):
    """Represent word boundaries emitted for one synthesis segment."""

    timestamps: List[TTSWordTimestamp]

    model_config = ConfigDict(frozen=True)

    @classmethod
    def parse(
        cls, words: object, starts: object, ends: object
    ) -> Optional["TTSWordTimestamps"]:
        """Build timestamps when the three lists match and every row is valid.

        ``words``, ``starts``, and ``ends`` are parallel. Each row is one word
        and its start and end in seconds.
        """
        if not (
            isinstance(words, list)
            and isinstance(starts, list)
            and isinstance(ends, list)
            and len(words) == len(starts) == len(ends)
        ):
            return None

        timestamps: List[TTSWordTimestamp] = []
        for word, start, end in zip(words, starts, ends):
            try:
                timestamps.append(
                    TTSWordTimestamp.from_provider_values(word, start, end)
                )
            except ValueError:
                return None
        return cls(timestamps=timestamps)

    def shifted(self, offset_seconds: float) -> "TTSWordTimestamps":
        """Return timestamps moved onto the response clock.

        Providers that synthesize a response in several runs measure each run's
        timestamps from the start of that run's audio. Adding the audio already
        received puts every run on one clock counted from the response start.
        """
        if offset_seconds == 0:
            return self
        return TTSWordTimestamps(
            timestamps=[
                timestamp.model_copy(
                    update={
                        "start_seconds": timestamp.start_seconds + offset_seconds,
                        "end_seconds": timestamp.end_seconds + offset_seconds,
                    }
                )
                for timestamp in self.timestamps
            ]
        )


TTSStreamEvent = Union[RasaAudioBytes, TTSWordTimestamps]


class StreamState(enum.Enum):
    NO_STREAMING = "no_streaming"
    SENDING_RESPONSE_CHUNKS = "sending_response_chunks"
    RESPONSE_CHUNKS_SENT = "response_chunks_sent"
    INTERRUPTED = "interrupted"
