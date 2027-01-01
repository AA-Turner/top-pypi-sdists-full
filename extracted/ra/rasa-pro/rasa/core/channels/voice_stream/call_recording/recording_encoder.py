"""Encoders that turn interleaved stereo PCM16 into a call-recording file."""

from __future__ import annotations

import struct
from pathlib import Path

# PCM WAV: RIFF/WAVE + 16-byte fmt + data chunk. Offset must stay even so
# int16 memmap of the data region is aligned.
_WAV_HEADER = struct.Struct("<4sI4s4sIHHIIHH4sI")
STEREO_PCM16_FRAME_BYTES = 4
WAV_DATA_OFFSET = _WAV_HEADER.size


class WavEncoder:
    """Write interleaved stereo PCM16 as a WAV file."""

    CONTENT_TYPE = "audio/wav"
    FILE_EXTENSION = "wav"
    DATA_OFFSET = WAV_DATA_OFFSET

    def prepare_file(self, output_path: Path, sample_rate: int, nframes: int) -> None:
        """Create a zero-filled stereo PCM16 WAV sized for ``nframes``.

        The data region is extended with ``truncate`` so a mixer can memmap it
        without allocating the full recording as a Python ``bytes`` object.

        Args:
            output_path: Destination WAV path.
            sample_rate: Frames per second stored in the fmt chunk.
            nframes: Number of stereo frames in the data chunk.

        Raises:
            ValueError: If ``nframes`` is negative.
        """
        if nframes < 0:
            raise ValueError("WAV nframes must be >= 0.")
        data_size = nframes * STEREO_PCM16_FRAME_BYTES
        header = _WAV_HEADER.pack(
            b"RIFF",
            36 + data_size,
            b"WAVE",
            b"fmt ",
            16,
            1,
            2,
            sample_rate,
            sample_rate * STEREO_PCM16_FRAME_BYTES,
            STEREO_PCM16_FRAME_BYTES,
            16,
            b"data",
            data_size,
        )
        with output_path.open("wb") as wav_file:
            wav_file.write(header)
            wav_file.truncate(self.DATA_OFFSET + data_size)


# Default is WavEncoder (stdlib). Swap to WebmOpusEncoder when ffmpeg is available.
RecordingEncoder = WavEncoder
RECORDING_CONTENT_TYPE = RecordingEncoder.CONTENT_TYPE
RECORDING_FILE_EXTENSION = RecordingEncoder.FILE_EXTENSION
