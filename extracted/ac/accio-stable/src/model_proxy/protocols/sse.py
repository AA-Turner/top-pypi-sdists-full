"""Incremental UTF-8 SSE framing, independent of transport chunk boundaries."""

from __future__ import annotations

import codecs
import json
from dataclasses import dataclass

import httpx2


class IncompleteSSE(ValueError):
    """The stream ended before its current event or protocol response was complete."""


SSE_INTERRUPTION_ERRORS = (httpx2.ReadError, httpx2.RemoteProtocolError, httpx2.ReadTimeout, IncompleteSSE)


@dataclass(frozen=True)
class Event:
    data: str | None
    event: str | None = None
    comment: bool = False


class FrameDecoder:
    """Split raw SSE frames once, preserving every byte and every newline form."""

    def __init__(self) -> None:
        self._buffer = b""
        self._position = 0
        self._line_start = 0

    @property
    def pending(self) -> bytes:
        """Unterminated bytes, for the narrowly scoped Chat statistics recovery."""
        return self._buffer

    def feed(self, chunk: bytes, *, final: bool = False) -> list[bytes]:
        self._buffer += chunk
        frames = []
        while self._position < len(self._buffer):
            positions = [pos for pos in (self._buffer.find(b"\n", self._position),
                                         self._buffer.find(b"\r", self._position)) if pos >= 0]
            if not positions:
                self._position = len(self._buffer)
                break
            position = min(positions)
            if self._buffer[position:] == b"\r" and not final:
                self._position = position
                break
            width = 2 if self._buffer[position:position + 2] == b"\r\n" else 1
            end = position + width
            if end > 8 * 1024 * 1024:
                raise ValueError("Upstream SSE event exceeds the supported size.")
            if position == self._line_start:
                frames.append(self._buffer[:end])
                self._buffer = self._buffer[end:]
                self._position = self._line_start = 0
            else:
                self._position = self._line_start = end
        if len(self._buffer) > 8 * 1024 * 1024:
            raise ValueError("Upstream SSE event exceeds the supported size.")
        if final and self._buffer:
            raise IncompleteSSE("Upstream SSE event is incomplete.")
        return frames


class Decoder:
    def __init__(self) -> None:
        self._decoder = codecs.getincrementaldecoder("utf-8-sig")("strict")
        self._frames = FrameDecoder()

    def feed(self, chunk: bytes, *, final: bool = False) -> list[Event]:
        events = []
        for frame in self._frames.feed(chunk, final=final):
            lines = self._decoder.decode(frame).replace("\r\n", "\n").replace("\r", "\n").split("\n")
            if any(lines):
                events.append(_event(lines))
        if final:
            self._decoder.decode(b"", final=True)
        return events


def _event(lines: list[str]) -> Event:
    data = []
    event = None
    for line in lines:
        field, _, value = line.partition(":")
        value = value.removeprefix(" ")
        if field == "data":
            data.append(value)
        elif field == "event":
            event = value
    return Event("\n".join(data) if data else None, event, any(line.startswith(":") for line in lines))


def encode(payload: dict | str, event: str | None = None) -> bytes:
    data = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    prefix = f"event: {event}\n" if event else ""
    lines = "".join(f"data: {line}\n" for line in data.split("\n"))
    return f"{prefix}{lines}\n".encode("utf-8")
