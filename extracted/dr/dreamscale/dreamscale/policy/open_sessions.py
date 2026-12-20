"""The inference sessions open in this process, by id, and the rollout uploader that must hear of
each one.

Every session registers here, recorded or not; registering creates, imports and starts nothing,
and holds its policy only weakly: a policy dropped without closing is collected as it would be
without this, and its session closes then. Once a recorded session has created the ring's
uploader (`rollout_recorder.ring_uploader`), it attaches: it hears of every session already open
and of each that opens or closes later, so it paces uploads by an open session's live link and
drains unpaced only when none is open.
"""

from __future__ import annotations

import threading
import weakref
from collections.abc import Callable, Mapping
from typing import Any

Telemetry = Callable[[], Mapping[str, Any] | None]


class _WeakTelemetry:
    """A session's telemetry method, held without keeping its policy alive (None once gone)."""

    def __init__(self, method: Any) -> None:
        self._method = weakref.WeakMethod(method)

    def __call__(self) -> Mapping[str, Any] | None:
        method = self._method()
        return method() if method is not None else None

    def __eq__(self, other: object) -> bool:
        if isinstance(other, _WeakTelemetry):
            return self._method == other._method
        method = self._method()
        return method is not None and method == other

    def __hash__(self) -> int:
        return hash(self._method)


_lock = threading.Lock()
_open: dict[str, Telemetry | None] = {}
_uploader: Any = None


# Held while the uploader hears of an open or a close, so it hears of them in the order they
# happened (a replay in `attach` never reopens a session that has since closed).


def weak_telemetry(telemetry: Telemetry | None) -> Telemetry | None:
    """Wrap a bound telemetry method weakly so callers never keep its policy alive."""
    if telemetry is None or isinstance(telemetry, _WeakTelemetry):
        return telemetry
    if getattr(telemetry, "__self__", None) is not None:
        return _WeakTelemetry(telemetry)
    return telemetry


def opened(session_id: str, telemetry: Telemetry | None) -> None:
    owner = getattr(telemetry, "__self__", None)
    if owner is not None:
        telemetry = weak_telemetry(telemetry)
        # Collection can run inside this module's lock: the close waits for it on its own thread.
        weakref.finalize(owner, _close_later, session_id).atexit = False
    with _lock:
        _open[session_id] = telemetry
        if _uploader is not None:
            _uploader.begin_session(session_id, telemetry, recording=False)


def _close_later(session_id: str) -> None:
    threading.Thread(target=closed, args=(session_id,), name="open-sessions-close",
                     daemon=True).start()


def closed(session_id: str) -> None:
    with _lock:
        known = _open.pop(session_id, None) is not None
        if known and _uploader is not None:
            _uploader.end_session(session_id)


def attach(uploader: Any) -> None:
    """The ring's uploader exists: it hears of every session open now and from now on."""
    global _uploader
    with _lock:
        _uploader = uploader
        for session_id, telemetry in _open.items():
            uploader.begin_session(session_id, telemetry, recording=False)
