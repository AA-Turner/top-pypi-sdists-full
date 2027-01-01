from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import pathname2url

from rasa.core.channels.voice_stream.call_recording.recording_encoder import (
    RECORDING_CONTENT_TYPE,
)
from rasa.core.channels.voice_stream.call_recording.storages.base import (
    RecordingReference,
    _object_key,
)
from rasa.core.config.available_endpoints import RecordingConfig


class LocalRecordingStorage:
    """Write call recordings to a configured local directory."""

    def __init__(self, config: RecordingConfig) -> None:
        if config.local is None:
            raise ValueError(
                "Local recording storage requires recordings.local config."
            )
        self._directory = Path(config.local.path).expanduser().resolve()

    def upload(self, source: Path, started_at: datetime) -> RecordingReference:
        """Copy the recording into the configured local directory.

        Args:
            source: Path to the encoded recording file.
            started_at: Time the recording started, used in the storage key.

        Returns:
            Location of the copied recording.
        """
        self._directory.mkdir(parents=True, exist_ok=True)
        key = _object_key("", started_at)
        destination = self._directory / key
        shutil.copy2(source, destination)
        return RecordingReference(
            provider="local",
            bucket="",
            key=key,
            uri=_file_uri(destination),
            content_type=RECORDING_CONTENT_TYPE,
        )


def _file_uri(path: Path) -> str:
    """Return a file:// URI for an absolute filesystem path."""
    return urljoin("file:", pathname2url(str(path)))
