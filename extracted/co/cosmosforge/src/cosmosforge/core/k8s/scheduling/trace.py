"""Compact Claude thinking-token checkpoints without dropping agent events."""

import json
import os
import re
import stat
from pathlib import Path
from uuid import uuid4

_EVENT = re.compile(
    rb'\{"type":"system","subtype":"thinking_tokens","estimated_tokens":(0|[1-9][0-9]{0,28}),'
    rb'"estimated_tokens_delta":(0|[1-9][0-9]{0,28}),"session_id":"([a-zA-Z0-9_-]+)",'
    rb'"uuid":"[a-zA-Z0-9_-]+"(?:,"aggregated_count":([1-9][0-9]{0,28}))?\}\n'
)
_FIELDS = {
    "type",
    "subtype",
    "estimated_tokens",
    "estimated_tokens_delta",
    "session_id",
    "uuid",
    "aggregated_count",
}


def _counter(line):
    match = _EVENT.fullmatch(line)
    if match:
        return match[3], int(match[2]), int(match[4] or b"1")
    if b"thinking_tokens" not in line:
        return None
    try:
        event = json.loads(line)
    except (ValueError, RecursionError):
        return None
    if (
        not isinstance(event, dict)
        or event.get("type") != "system"
        or event.get("subtype") != "thinking_tokens"
        or event.keys() - _FIELDS
    ):
        return None
    session, estimate = event.get("session_id"), event.get("estimated_tokens")
    delta, count = event.get("estimated_tokens_delta"), event.get("aggregated_count", 1)
    if (
        not isinstance(session, str)
        or not session
        or not all(
            type(value) is int and 0 <= value < 10**30
            for value in (estimate, delta, count)
        )
        or not count
    ):
        return None
    return session.encode("utf-8", "surrogatepass"), delta, count


class ThinkingTokenCoalescer:
    """Stream complete JSONL lines and combine adjacent counter updates per session."""

    def __init__(self):
        self.buffer = bytearray()
        self.pending = None
        self.session = None
        self.delta = self.count = self.records = 0
        self.merged = False

    def _flush(self):
        if self.records == 1:
            out = self.pending
        else:
            event = json.loads(self.pending)
            event["estimated_tokens_delta"] = self.delta
            event["aggregated_count"] = self.count
            out = json.dumps(event, separators=(",", ":")).encode() + b"\n"
        self.pending = self.session = None
        self.delta = self.count = self.records = 0
        return out

    def _line(self, line):
        counter = _counter(line)
        out = bytearray()
        if self.pending is not None and (counter is None or counter[0] != self.session):
            out.extend(self._flush())
        if counter is None:
            out.extend(line)
        else:
            self.session, delta, count = counter
            self.pending = line
            self.delta += delta
            self.count += count
            self.records += 1
            self.merged |= self.records > 1
        return bytes(out)

    def feed(self, chunk):
        if b"\n" not in chunk:
            self.buffer.extend(chunk)
            return b""
        parts = (bytes(self.buffer) + chunk).split(b"\n")
        self.buffer = bytearray(parts.pop())
        out = bytearray()
        for line in parts:
            out.extend(self._line(line + b"\n"))
        return bytes(out)

    def finish(self):
        out = bytearray()
        if self.buffer:
            # Preserve an unterminated/truncated final line byte-for-byte.
            out.extend(self._flush() if self.pending is not None else b"")
            out.extend(self.buffer)
            self.buffer.clear()
        elif self.pending is not None:
            out.extend(self._flush())
        return bytes(out)


def compacted_prefix_matches(checkpoint, source):
    """Check that a compacted checkpoint represents a prefix of the raw stream."""
    try:
        if not stat.S_ISREG(checkpoint.lstat().st_mode) or not stat.S_ISREG(
            source.lstat().st_mode
        ):
            return False
        with checkpoint.open("rb") as saved, source.open("rb") as raw:
            for stored in saved:
                counter = _counter(stored)
                if counter is None or not stored.endswith(b"\n"):
                    if raw.read(len(stored)) != stored:
                        return False
                    continue
                try:
                    summary = json.loads(stored)
                except (ValueError, RecursionError):
                    return False
                count = summary.get("aggregated_count", 1)
                if type(count) is not int or count < 1:
                    return False
                total_delta = 0
                for _ in range(count):
                    original = raw.readline()
                    update = _counter(original)
                    if update is None or update[0] != counter[0]:
                        return False
                    total_delta += update[1]
                final = json.loads(original)
                if (
                    total_delta != summary.get("estimated_tokens_delta")
                    or final.get("estimated_tokens") != summary.get("estimated_tokens")
                    or final.get("uuid") != summary.get("uuid")
                ):
                    return False
        return True
    except (OSError, ValueError, RecursionError):
        return False


def compact_file(source, destination):
    """Atomically write a coalesced copy, preserving all non-counter lines."""
    source, destination = Path(source), Path(destination)
    temp = destination.with_name("." + destination.name + ".compact-" + uuid4().hex)
    info = source.stat()
    mode = info.st_mode & 0o777
    stream = ThinkingTokenCoalescer()
    try:
        with source.open("rb") as inp, temp.open("xb") as out:
            os.fchmod(out.fileno(), mode)
            while chunk := inp.read(1024 * 1024):
                out.write(stream.feed(chunk))
            out.write(stream.finish())
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, destination)
        fd = os.open(destination.parent, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return {"merged": stream.merged}
    except BaseException:
        temp.unlink(missing_ok=True)
        raise
