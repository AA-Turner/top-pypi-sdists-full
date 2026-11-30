# SPDX-FileCopyrightText: Copyright 2025-2026 Arm Limited and/or its affiliates <open-source-office@arm.com>
#
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the License); you may
# not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an AS IS BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Stream QREAD samples from FVP JSON and gzip traces."""
import gzip
import io
import json
import zlib
from collections.abc import Callable
from collections.abc import Generator
from collections.abc import Iterator
from os import fstat
from pathlib import Path
from typing import Any
from typing import cast
from typing import TextIO

_TRACE_CHUNK_SIZE = 65536
_MAX_JSON_VALUE_CHARS = 1024 * 1024


class _JsonStream:
    """Decode individual JSON values with a bounded buffer.

    The traceEvents array is consumed separately, one object at a time. Limit
    each event or other top-level value to avoid buffering an entire malformed
    trace while waiting for JSONDecoder to find a closing delimiter.
    """

    def __init__(self, stream: TextIO, on_read: Callable[[], None] | None = None):
        self._stream = stream
        self._on_read = on_read
        self._buffer = ""
        self._position = 0
        self._eof = False
        self._decoder = json.JSONDecoder(parse_constant=self._invalid_constant)

    @staticmethod
    def _invalid_constant(value: str) -> None:
        raise ValueError(f"Invalid JSON constant: {value}")

    def _extend(self) -> None:
        chunk = self._stream.read(_TRACE_CHUNK_SIZE)
        self._buffer = self._buffer[self._position :] + chunk
        self._position = 0
        self._eof = not chunk
        if self._on_read is not None:
            self._on_read()

    def peek(self) -> str:
        while True:
            while self._position < len(self._buffer):
                char = self._buffer[self._position]
                if char not in " \t\r\n":
                    return char
                self._position += 1
            if self._eof:
                return ""
            self._extend()

    def expect(self, token: str) -> None:
        if self.peek() != token:
            raise ValueError(f"Expected {token!r} in trace JSON, found {self.peek() or 'end of file'!r}")
        self._position += 1

    def value(self) -> Any:
        char = self.peek()
        if not char:
            raise ValueError("Unexpected end of trace JSON")
        number = char in "-0123456789"
        while True:
            try:
                value, end = self._decoder.raw_decode(self._buffer, self._position)
            except json.JSONDecodeError:
                if self._eof:
                    raise
            else:
                # Numbers can end at a chunk boundary or before an incomplete
                # fraction/exponent. Obtain more input before accepting them.
                if not number or self._eof or (end < len(self._buffer) and self._buffer[end] not in ".eE+-0123456789"):
                    if end - self._position > _MAX_JSON_VALUE_CHARS:
                        raise ValueError(f"Trace JSON value exceeds {_MAX_JSON_VALUE_CHARS} characters")
                    self._position = end
                    return value
            if len(self._buffer) - self._position >= _MAX_JSON_VALUE_CHARS:
                raise ValueError(f"Trace JSON value is malformed or exceeds {_MAX_JSON_VALUE_CHARS} characters")
            self._extend()


def _trace_events(stream: TextIO, on_read: Callable[[], None] | None = None) -> Iterator[dict[str, Any]]:
    """Read the top-level event array and validate the rest of the document."""
    reader = _JsonStream(stream, on_read)
    reader.expect("{")
    found = False
    if reader.peek() != "}":
        while True:
            if reader.peek() != '"':
                raise ValueError("Expected a top-level property name in trace JSON")
            key = reader.value()
            reader.expect(":")
            if key == "traceEvents":
                if found:
                    raise ValueError("Trace contains duplicate traceEvents properties")
                found = True
                reader.expect("[")
                if reader.peek() != "]":
                    while True:
                        if reader.peek() != "{":
                            raise ValueError("Each traceEvents entry must be an object")
                        yield reader.value()
                        if reader.peek() == "]":
                            break
                        reader.expect(",")
                reader.expect("]")
            else:
                reader.value()
            if reader.peek() == "}":
                break
            reader.expect(",")
    reader.expect("}")
    if reader.peek():
        raise ValueError("Unexpected data after the trace JSON document")
    if not found:
        raise ValueError("Trace must contain a top-level traceEvents array")


def _counter(value, context: str) -> int:
    # FVP counters are nonnegative integers, sometimes encoded as decimal strings.
    # Reject floats and booleans instead of letting int() silently convert them.
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError(f"{context}: expected an integer, got {value!r}")
    try:
        result = int(value)
    except ValueError as error:
        raise ValueError(f"{context}: expected an integer, got {value!r}") from error
    if result < 0:
        raise ValueError(f"{context}: expected a value >= 0, got {result}")
    return result


def read_trace(path: Path, *, progress: Callable[[int], None] | None = None) -> Generator[tuple[int, int], None, None]:
    """Yield QREAD (byte_offset, timestamp) pairs from a JSON or gzip trace.

    Skip metadata and require one QREAD pid with nondecreasing offsets and
    timestamps. Exhausting the generator validates the rest of the file.
    Closing it releases the file if iteration stops early.
    An optional callback receives increasing integer percentages of file bytes
    read (compressed bytes for gzip). Read-ahead makes this approximate; 100 is
    reported only after successful validation of the complete trace. Progress
    reporting is disabled for non-seekable inputs.
    """
    previous = None
    contexts = set()

    try:
        with path.open("rb") as raw:
            if not raw.seekable():
                progress = None
            total_bytes = fstat(raw.fileno()).st_size if progress is not None else 0
            last_percentage = 0

            def report_progress() -> None:
                nonlocal last_percentage
                percentage = min(99, 100 * raw.tell() // max(total_bytes, 1))
                if progress is not None and percentage > last_percentage:
                    progress(percentage)
                    last_percentage = percentage

            if progress is not None:
                progress(0)
            # Older typing stubs do not narrow gzip.open(fileobj, "rt") to text.
            with (
                cast(TextIO, gzip.open(raw, "rt", encoding="utf-8"))
                if path.suffix == ".gz"
                else io.TextIOWrapper(raw, encoding="utf-8")
            ) as stream:
                for event in _trace_events(stream, report_progress if progress is not None else None):
                    if event.get("ph") == "M" or event.get("tid") != "qread":
                        continue
                    args = event.get("args")
                    if not isinstance(args, dict) or "qread" not in args:
                        raise ValueError("A qread event is missing args.qread")
                    offset = 4 * _counter(args["qread"], "trace args.qread")
                    timestamp = _counter(event.get("ts"), "trace qread timestamp")
                    context = event.get("pid")
                    if context is not None and (isinstance(context, bool) or not isinstance(context, (str, int))):
                        raise ValueError("A qread event has an invalid pid")
                    contexts.add(context)
                    if len(contexts) > 1:
                        raise ValueError(
                            "Multiple qread contexts are not supported; supply one inference and command stream"
                        )
                    if previous is not None:
                        if offset < previous[0]:
                            raise ValueError(
                                "qread offsets reset or decrease; multiple streams/inferences are not supported"
                            )
                        if timestamp < previous[1]:
                            raise ValueError("qread timestamps must be nondecreasing")
                    previous = offset, timestamp
                    yield previous
                if previous is None:
                    raise ValueError("Trace contains no qread events")
        if progress is not None:
            progress(100)
    except (OSError, EOFError, ValueError, RecursionError, zlib.error) as error:
        raise ValueError(f"Cannot read trace {path}: {error}") from error
