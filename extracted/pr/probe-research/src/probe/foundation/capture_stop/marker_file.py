"""Writing an agent's `.disabled`: one reason added or ended at a time, each in one locked, atomic write, so a command cut
off anywhere leaves the record before it or after it."""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .capture_stop import CaptureMarker, StopKind, StopReason, to_iso

#: The writers' lock, in the tap's folder beside the marker.
_LOCK_NAME = "capture-stop"


@contextmanager
def hold_marker(path: Path) -> Iterator[None]:
    """No other command writes `path` meanwhile. Taken after settings.json's lock, never before it. Makes the folder."""
    from probe.foundation.transcripts import capture_gate

    with capture_gate.locked(_LOCK_NAME, sessions=path.parent):
        yield


def has_folder(path: Path) -> bool:
    """Did a tap ever run where `path` is? Raises OSError where that cannot be told (`is_dir` would say no)."""
    try:
        path.parent.stat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    return True


def add_reason(path: Path, reason: StopReason) -> None:
    """The chats stop for `reason` too, from now. Raises OSError."""
    add_stop(path, CaptureMarker(to_iso(time.time()), (reason,)))


def add_stop(path: Path, stop: CaptureMarker) -> None:
    """The chats stopped for `stop`'s reasons too, since its moment. The tap's folder is made where no tap ran yet.
    Raises OSError, also where the file there cannot be read: nothing was added then."""
    with hold_marker(path):
        current = CaptureMarker.read_or_raise(path)
        marker = CaptureMarker(stop.at) if current is None else current
        for reason in stop.reasons:
            marker = marker.add(reason, stop.at)
        _write(path, current, marker)


def end_reasons(path: Path, *kinds: StopKind, computer: str | None = None) -> None:
    """The cause of `kinds` came: those reasons go and nothing else, and the chats stay stopped until `lift_marker`.
    Raises OSError, also where the file cannot be read, unless that is what ends (UNREADABLE: an install)."""
    if not has_folder(path):
        return
    with hold_marker(path):
        current = CaptureMarker.read(path) if StopKind.UNREADABLE in kinds else CaptureMarker.read_or_raise(path)
        if current is not None:
            _write(path, current, current.end(*kinds, computer=computer))


def put_back(path: Path, marker: CaptureMarker) -> None:
    """A lift could not seal: the chats are stopped as they were, unless another command stopped them since. Raises
    OSError."""
    with hold_marker(path):
        if not path.exists():
            _write(path, None, marker)


def _write(path: Path, current: CaptureMarker | None, marker: CaptureMarker) -> None:
    from probe.foundation.durable import durable

    if marker != current:
        durable.write_text_atomic(path, marker.to_text())
