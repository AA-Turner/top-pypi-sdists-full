"""Playback markers acknowledged before a barge-in."""

import unicodedata
from enum import Enum
from typing import Any, Dict, Final, List, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError

# Shared reads these keys and cannot import the composer, which writes them.
BARGE_IN_PLAYBACK_METADATA_KEY: Final = "playback"
ACKNOWLEDGED_INTERMEDIATE_MARKERS_METADATA_KEY: Final = (
    "acknowledged_intermediate_markers"
)


class PlaybackPositionKind(str, Enum):
    WORD = "word"
    AUDIO_ELAPSED = "audio_elapsed"


class PlaybackPosition(BaseModel):
    """Where playback had reached when an intermediate marker was sent."""

    model_config = ConfigDict(frozen=True)
    kind: PlaybackPositionKind
    offset_ms: int
    word: Optional[str] = None
    start_ms: Optional[int] = None
    timing_source: Optional[str] = None

    @classmethod
    def from_dict(cls, raw_marker: object) -> Optional["PlaybackPosition"]:
        """Return the position, or None when the payload does not match its shape."""
        if not isinstance(raw_marker, dict):
            return None
        try:
            return cls.model_validate(raw_marker)
        except ValidationError:
            return None

    def as_metadata(self) -> Dict[str, Any]:
        """Return the position stored on a barge-in event."""
        return self.model_dump(exclude_none=True)


class PlaybackMarkers(BaseModel):
    """Acknowledged playback positions for one interrupted response."""

    model_config = ConfigDict(frozen=True)

    markers: List[PlaybackPosition] = Field(default_factory=list)

    @classmethod
    def from_metadata(cls, metadata: Optional[Dict[str, Any]]) -> "PlaybackMarkers":
        """Read markers from a barge-in event's metadata."""
        playback = (metadata or {}).get(BARGE_IN_PLAYBACK_METADATA_KEY)
        if not isinstance(playback, dict):
            return cls()
        return cls.from_dicts(
            playback.get(ACKNOWLEDGED_INTERMEDIATE_MARKERS_METADATA_KEY)
        )

    @classmethod
    def from_dicts(cls, raw_markers: object) -> "PlaybackMarkers":
        """Keep marker dicts that match the playback marker shape."""
        if not isinstance(raw_markers, list):
            return cls()
        parsed = (PlaybackPosition.from_dict(raw_marker) for raw_marker in raw_markers)
        return cls(markers=[marker for marker in parsed if marker is not None])

    def heard_text(self) -> Optional[str]:
        """Join acknowledged token text into the reply the user heard.

        Returns:
            The heard text, or None when no marker stored a token. Punctuation
            and whitespace stay attached to the previous token. A letter or
            number after punctuation is separated with a space. Two
            single-character tokens are concatenated. Any longer token is
            separated with a space.
        """
        tokens = [
            marker.word
            for marker in self.markers
            if marker.kind == PlaybackPositionKind.WORD and marker.word
        ]
        return _join_provider_tokens(tokens) if tokens else None


def _join_provider_tokens(tokens: List[str]) -> str:
    """Join provider tokens without knowing whether each one is a word."""
    result = ""
    previous = ""
    for token in tokens:
        separator = " " if _needs_space(previous, token) else ""
        result = f"{result}{separator}{token}"
        previous = token
    return result


def _needs_space(previous: str, token: str) -> bool:
    """Return whether two provider tokens are separate words.

    Punctuation and whitespace stay attached to the previous token. A letter
    or number after a punctuation token starts a new word. Two single
    characters stay concatenated so character timestamps join into a word.
    """
    if not previous or _is_punctuation_token(token):
        return False
    if previous[-1:].isspace() or token[:1].isspace():
        return False
    if _is_punctuation_token(previous):
        return True
    return len(previous) > 1 or len(token) > 1


def _is_punctuation_token(word: str) -> bool:
    """Return whether every character in the token is punctuation."""
    return bool(word) and all(
        unicodedata.category(character).startswith("P") for character in word
    )
