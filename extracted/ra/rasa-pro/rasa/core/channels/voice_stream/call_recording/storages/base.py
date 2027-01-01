from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

from rasa.core.channels.voice_stream.call_recording.recording_encoder import (
    RECORDING_FILE_EXTENSION,
)

_TIMESTAMP_FORMAT = "%Y%m%dT%H%M%SZ"


@dataclass
class RecordingReference:
    """Reference to a saved call recording."""

    provider: str
    bucket: str
    key: str
    uri: str
    content_type: str
    status: str = "available"


class RecordingStorage(Protocol):
    """Storage backend that persists an encoded call recording."""

    def upload(self, source: Path, started_at: datetime) -> RecordingReference:
        """Persist the encoded recording and return a location reference.

        Args:
            source: Path to the encoded recording file.
            started_at: Time the recording started, used in the storage key.

        Returns:
            Location of the persisted recording.
        """
        ...


def _object_key(prefix: str, started_at: datetime) -> str:
    """Build a unique storage key for a call recording.

    The key has the form ``{prefix}/{timestamp}-{unique_id}.wav``, where the
    timestamp is the recording start time in UTC, so recordings sort by when
    the call started. Conversation and call identifiers can be reused (for
    example a client that sends the same sender ID header for every call), so
    they are left out of the key and travel with the recording events instead.
    The random identifier keeps each recording from overwriting an earlier one.

    Args:
        prefix: Storage prefix from the recording config. Slashes at either end
            are ignored, and an empty prefix places the key at the root.
        started_at: Time the recording started. It must include a time zone.

    Returns:
        Relative storage key for the recording.
    """
    timestamp = started_at.astimezone(timezone.utc).strftime(_TIMESTAMP_FORMAT)
    filename = f"{timestamp}-{_unique_id()}.{RECORDING_FILE_EXTENSION}"
    normalized_prefix = prefix.strip("/")
    return f"{normalized_prefix}/{filename}" if normalized_prefix else filename


def _unique_id() -> str:
    """Return a random identifier that makes a recording key unique."""
    return uuid.uuid4().hex
