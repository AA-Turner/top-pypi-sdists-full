"""Frames that carry a running tool's partial result on the sandbox helper's stderr.

The helper's stdout stays reserved for its final response. While an operation runs, it may write
frames: each appends text to string fields of the call's result so far, which a host shows as the
call's partial result. The fields are those of ``FIELDS``, which hosts accept and nothing else;
each holds at most the output limit the operation is given, which hosts enforce too. The final
response replaces what the frames built, so a frame lost on the way, or a field cut at the limit,
shows only until the call ends.

A frame is one whole line: the prefix, then its appends as base64 JSON. Hosts deliver a sandbox's
output line by line and may strip line endings, so a frame never spans lines.
"""

import base64
import binascii
import codecs
import json
import os
from collections.abc import Mapping
from typing import BinaryIO, Protocol

FRAME_PREFIX = "\x1epartial-result "
"""How a frame line starts: an ASCII record separator, which ordinary stderr does not start with."""

FRAME_INTERVAL_SECONDS = 0.25

FIELDS = frozenset({"command", "stdout", "stderr"})
"""The fields a frame may append to, those of `bash`'s result: a host ignores any other name, which
only a command writing frames to the helper's stderr itself could send."""
"""How often an operation forwards what changed in its result since the last frame."""


def encode_frame(appends: Mapping[str, str]) -> str:
    """One frame line that appends each text to its field of the result so far."""

    payload = json.dumps(dict(appends), ensure_ascii=False, separators=(",", ":"))
    return f"{FRAME_PREFIX}{base64.b64encode(payload.encode()).decode('ascii')}\n"


def decode_frame(line: str) -> dict[str, str] | None:
    """The appends a frame line carries; ``None`` when ``line`` is not a frame."""

    if not line.startswith(FRAME_PREFIX):
        return None
    try:
        appends = json.loads(base64.b64decode(line[len(FRAME_PREFIX) :].strip(), validate=True))
    except (binascii.Error, ValueError):
        return None
    if not isinstance(appends, dict) or not all(isinstance(text, str) for text in appends.values()):
        return None
    return appends


def remove_frames(text: str) -> str:
    """``text`` without its frame lines, also one cut short, as by a kill or an output limit."""

    # Split on "\n" only: `str.splitlines` also breaks at the record separator a frame starts
    # with. A cut frame no longer decodes but still holds output base64-encoded past redaction,
    # so a line goes by its prefix alone.
    *lines, unfinished = text.split("\n")
    kept = "".join(f"{line}\n" for line in lines if not line.startswith(FRAME_PREFIX))
    return kept + ("" if unfinished.startswith(FRAME_PREFIX) else unfinished)


class _Frames(Protocol):
    """Where the frames go, such as the helper's stderr."""

    def write(self, text: str, /) -> object: ...

    def flush(self) -> None: ...


class OutputForwarder:
    """Forward what a running command writes to its output files, each file a field of the result.

    The command writes to temporary files, which the operation reads in full once it ends. This
    reads the bytes appended since the previous call, up to ``limit`` bytes per file: the start of
    what the final result keeps, which replaces the partial result once the command ends.
    It reads with ``os.pread``: the command shares each file's offset, which a seek would move.
    Where ``os.pread`` is missing (Windows), nothing is forwarded. ``known_fields`` are the
    result's fields already final when the command starts, such as the command itself: the first
    frame carries each up to ``limit`` characters, so no frame grows past what a host reads; the
    final result keeps them whole.
    """

    def __init__(
        self,
        files: Mapping[str, BinaryIO],
        frames: _Frames,
        *,
        limit: int,
        known_fields: Mapping[str, str],
    ) -> None:
        self._files = files
        self._frames = frames
        self._limit = limit
        self._known_fields = known_fields
        self._read: dict[str, int] = dict.fromkeys(files, 0)
        # Decoding as the bytes arrive keeps a character split across two reads whole.
        self._decoders = {
            field: codecs.getincrementaldecoder("utf-8")("replace") for field in files
        }
        self._sent_any = False

    def forward(self, *, final: bool = False) -> None:
        """Write one frame with what each file gained; ``final`` once the command has ended."""

        if not hasattr(os, "pread"):
            return
        appends: dict[str, str] = (
            {}
            if self._sent_any
            else {field: text[: self._limit] for field, text in self._known_fields.items()}
        )
        for field, handle in self._files.items():
            data = os.pread(handle.fileno(), self._limit - self._read[field], self._read[field])
            self._read[field] += len(data)
            text = self._decoders[field].decode(data, final=final)
            # The first frame names every field, so the partial result has its shape from the start.
            if text or not self._sent_any:
                appends[field] = text
        if not appends:
            return
        self._sent_any = True
        self._frames.write(encode_frame(appends))
        self._frames.flush()
