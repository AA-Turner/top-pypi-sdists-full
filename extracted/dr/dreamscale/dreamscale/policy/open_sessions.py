"""The inference sessions open in this process, by id, and every background uploader that must
hear of each one.

Every session registers here, recorded or not; registering creates, imports and starts nothing,
and holds its policy only weakly: a policy dropped without closing is collected as it would be
without this, and its session closes then. Multiple background uploaders (for example, a user
dataset recorder and a separate provider archival ring) can attach concurrently without
detaching one another.

Each open session also tracks whether inference is currently ``active`` (default ``True``).
When all open sessions are inactive (e.g. between episodes or during human teleop takeover),
uploaders may drain unpaced and re-engage pacing/pause immediately when any session flips back
to ``active=True``.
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
_active: dict[str, bool] = {}
_teleop_active: bool = False
_teleop_telemetry: Telemetry | None = None
_yield_to_monitoring: bool = False
_uploaders: list[Any] = []


# Held while uploaders hear of an open, activity change or close, so each hears of them in the
# order they happened (a replay in `attach` never reopens a session that has since closed).


def weak_telemetry(telemetry: Telemetry | None) -> Telemetry | None:
    """Wrap a bound telemetry method weakly so callers never keep its policy alive."""
    if telemetry is None or isinstance(telemetry, _WeakTelemetry):
        return telemetry
    if getattr(telemetry, "__self__", None) is not None:
        return _WeakTelemetry(telemetry)
    return telemetry


def _notify_begin(
    uploader: Any,
    session_id: str,
    telemetry: Telemetry | None,
    *,
    active: bool,
) -> None:
    try:
        uploader.begin_session(session_id, telemetry, recording=False, active=active)
    except TypeError:
        uploader.begin_session(session_id, telemetry, recording=False)
        setter = getattr(uploader, "set_session_active", None)
        if setter is not None:
            setter(session_id, active)


def opened(session_id: str, telemetry: Telemetry | None, *, active: bool = True) -> None:
    owner = getattr(telemetry, "__self__", None)
    if owner is not None:
        telemetry = weak_telemetry(telemetry)
        # Collection can run inside this module's lock: the close waits for it on its own thread.
        weakref.finalize(owner, _close_later, session_id).atexit = False
    is_active = bool(active)
    with _lock:
        _open[session_id] = telemetry
        _active[session_id] = is_active
        for uploader in list(_uploaders):
            _notify_begin(uploader, session_id, telemetry, active=is_active)


def set_active(session_id: str, active: bool) -> None:
    """Update whether an open session is actively running inference on the uplink."""
    is_active = bool(active)
    with _lock:
        if session_id not in _open:
            return
        _active[session_id] = is_active
        for uploader in list(_uploaders):
            setter = getattr(uploader, "set_session_active", None)
            if setter is not None:
                setter(session_id, is_active)


def set_teleop_active(active: bool, telemetry: Telemetry | None = None) -> None:
    """Update whether human tele-op is actively using the robot's uplink."""
    global _teleop_active, _teleop_telemetry
    is_active = bool(active)
    if is_active and telemetry is not None:
        owner = getattr(telemetry, "__self__", None)
        if owner is not None:
            telemetry = weak_telemetry(telemetry)
    with _lock:
        _teleop_active = is_active
        _teleop_telemetry = telemetry if is_active else None
        for uploader in list(_uploaders):
            setter = getattr(uploader, "set_teleop_active", None)
            if setter is not None:
                setter(is_active, _teleop_telemetry)


def is_teleop_active() -> bool:
    """Whether human tele-op is currently active in this process."""
    with _lock:
        return _teleop_active


def set_yield_to_monitoring(active: bool) -> None:
    """Inform attached uploaders whether watched live monitoring is bandwidth-constrained."""
    global _yield_to_monitoring
    is_active = bool(active)
    with _lock:
        if _yield_to_monitoring == is_active:
            return
        _yield_to_monitoring = is_active
        for uploader in list(_uploaders):
            setter = getattr(uploader, "set_yield_to_monitoring", None)
            if setter is not None:
                setter(is_active)


def _close_later(session_id: str) -> None:
    threading.Thread(
        target=closed,
        args=(session_id,),
        name="open-sessions-close",
        daemon=True,
    ).start()


def closed(session_id: str) -> None:
    with _lock:
        known = session_id in _open
        _open.pop(session_id, None)
        _active.pop(session_id, None)
        if known:
            for uploader in list(_uploaders):
                uploader.end_session(session_id)


def attach(uploader: Any) -> None:
    """Register an uploader: it hears of every session open now and from now on."""
    with _lock:
        if any(existing is uploader for existing in _uploaders):
            return
        _uploaders.append(uploader)
        for session_id, telemetry in _open.items():
            _notify_begin(
                uploader,
                session_id,
                telemetry,
                active=_active.get(session_id, True),
            )
        if _teleop_active:
            setter = getattr(uploader, "set_teleop_active", None)
            if setter is not None:
                setter(True, _teleop_telemetry)
        if _yield_to_monitoring:
            setter = getattr(uploader, "set_yield_to_monitoring", None)
            if setter is not None:
                setter(True)


def detach(uploader: Any) -> None:
    """Unregister a previously attached uploader."""
    with _lock:
        _uploaders[:] = [existing for existing in _uploaders if existing is not uploader]
