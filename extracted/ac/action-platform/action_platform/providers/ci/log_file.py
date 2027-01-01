"""A CI log kept in a temporary file, so that only the window asked for is in memory."""

from __future__ import annotations

import tempfile
import threading

CHUNK = 1024 * 1024


class LogFile:
    def __init__(self) -> None:
        self.size = 0
        self._file = tempfile.TemporaryFile()  # noqa: SIM115
        self._lock = threading.Lock()

    def __enter__(self) -> LogFile:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        self._file.close()

    def write(self, data: bytes) -> None:
        with self._lock:
            self._file.seek(self.size)
            self._file.write(data)
            self.size += len(data)

    def read(self, start: int, length: int) -> bytes:
        with self._lock:
            start = min(start, self.size)
            self._file.seek(start)

            return self._file.read(max(0, min(length, self.size - start)))

    def append(self, other: LogFile, keep: int) -> None:
        """Write the last `keep` bytes of `other`, a chunk at a time."""
        start = max(0, other.size - keep)

        while chunk := other.read(start, CHUNK):
            self.write(chunk)
            start += len(chunk)


class Tails:
    """The ends of several logs that together fit in `room`, the longest trimmed first and a shorter one leaving its share to the others. What is trimmed is copied away only once the files hold twice the room."""

    def __init__(self, room: int) -> None:
        self.room = room
        self.files: list[LogFile] = []
        self.lengths: list[int] = []

    def add(self, data: bytes) -> None:
        self.files.append(LogFile())
        self.lengths.append(len(data))
        self.files[-1].write(data)
        self._trim()

        if sum(file.size for file in self.files) > 2 * self.room:
            self._compact()

    def close(self) -> None:
        for file in self.files:
            file.close()

    def _trim(self) -> None:
        left = self.room

        for index, length in enumerate(sorted(self.lengths)):
            share = left // (len(self.lengths) - index)

            if length > share:
                self.lengths = [min(kept, share) for kept in self.lengths]

                return

            left -= length

    def _compact(self) -> None:
        for index, (file, length) in enumerate(
            zip(self.files, self.lengths, strict=True)
        ):
            if file.size <= length:
                continue

            smaller = LogFile()

            try:
                smaller.append(file, length)
            except BaseException:
                smaller.close()
                raise

            self.files[index] = smaller
            file.close()
