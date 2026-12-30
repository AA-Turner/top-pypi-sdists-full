from __future__ import annotations

import datetime
import gc
import os
import sys
import sysconfig
import threading
import time
import types
from collections.abc import Callable, Iterable, Mapping
from typing import Any

from bitfab import patch_points
from bitfab.sandbox import (
    DATETIME_SANDBOX_NAME,
    current_session,
    leaves_calls_to_the_service,
)

DATE_LIBRARIES = (
    "arrow",
    "croniter",
    "dateparser",
    "dateutil",
    "delorean",
    "django.utils.timezone",
    "humanize",
    "maya",
    "parsedatetime",
    "pendulum",
    "pytz",
    "tzlocal",
)
INSTALLED_FOLDERS = ("/site-packages/", "/dist-packages/")
MICROSECOND = datetime.timedelta(microseconds=1)
EPOCH = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc)

_TYPE_READS = (
    (datetime.datetime, "now"),
    (datetime.datetime, "utcnow"),
    (datetime.date, "today"),
)
_points = {
    (owner, name): patch_points.PatchPoint("datetime", owner.__name__, name)
    for owner, name in _TYPE_READS
}
patch_points.expect(DATETIME_SANDBOX_NAME, _points.values())

_lock = threading.Lock()
_replacements: dict[Any, Callable[[], Any]] = {}
_scanned: set[str] = set()


def _normal(path: str) -> str:
    return path.replace("\\", "/")


_STDLIB_FOLDERS = tuple(
    f"{_normal(folder).rstrip('/')}/"
    for folder in {
        os.path.dirname(os.__file__),
        *(sysconfig.get_path(name) or "" for name in ("stdlib", "platstdlib")),
    }
    if folder
)


def _within(module: str, packages: Iterable[str]) -> bool:
    return any(module == p or module.startswith(f"{p}.") for p in packages)


def _is_installed(module: str, file: Any) -> bool:
    if _within(module, ("bitfab",)):
        return True
    if not isinstance(file, str):
        return module.partition(".")[0] in sys.stdlib_module_names
    path = _normal(file)
    return path.startswith(_STDLIB_FOLDERS) or any(
        folder in path for folder in INSTALLED_FOLDERS
    )


def _module_of(scope: Mapping[str, Any]) -> str:
    name = scope.get("__name__")
    return name if isinstance(name, str) else ""


def _is_their_code(scope: Mapping[str, Any], packages: Iterable[str]) -> bool:
    module = _module_of(scope)
    return _within(module, packages) or not _is_installed(module, scope.get("__file__"))


def _read_by_their_code(frame: types.FrameType | None, packages: Iterable[str]) -> bool:
    while frame is not None and _within(_module_of(frame.f_globals), DATE_LIBRARIES):
        frame = frame.f_back
    return frame is not None and _is_their_code(frame.f_globals, packages)


def _replay_time() -> datetime.datetime | None:
    session = current_session()
    sandbox = session.datetime_sandbox() if session is not None else None
    if session is None or sandbox is None or leaves_calls_to_the_service(sandbox):
        return None
    if not _read_by_their_code(sys._getframe(2), sandbox.packages):
        return None
    return session.now()


def _on_the_type(owner: type, name: str, make: Callable[[Any], Any]) -> bool:
    original = owner.__dict__.get(name)
    if original is None:
        return False
    replacement = classmethod(make(original))
    captured = original.__get__(None, owner)
    try:
        try:
            setattr(owner, name, replacement)
        except TypeError:
            import ctypes

            members = gc.get_referents(owner.__dict__)[0]
            members[name] = replacement
            ctypes.pythonapi.PyType_Modified(ctypes.py_object(owner))
    except Exception:
        return False
    if owner.__dict__.get(name) is not replacement:
        return False
    _replacements[captured] = lambda: getattr(owner, name)
    return True


def _now(original: Any) -> Any:
    def now(cls: Any, tz: datetime.tzinfo | None = None) -> Any:
        moment = _replay_time()
        if moment is None:
            return original.__get__(None, cls)(tz)
        return cls.fromtimestamp(moment.timestamp(), tz)

    return now


def _utcnow(original: Any) -> Any:
    def utcnow(cls: Any) -> Any:
        moment = _replay_time()
        if moment is None:
            return original.__get__(None, cls)()
        return cls.fromtimestamp(moment.timestamp(), datetime.timezone.utc).replace(
            tzinfo=None
        )

    return utcnow


def _today(original: Any) -> Any:
    def today(cls: Any) -> Any:
        moment = _replay_time()
        if moment is None:
            return original.__get__(None, cls)()
        return cls.fromtimestamp(moment.timestamp())

    return today


def _seconds(original: Any) -> Any:
    def read() -> float:
        moment = _replay_time()
        return original() if moment is None else moment.timestamp()

    return read


def _nanoseconds(original: Any) -> Any:
    def read() -> int:
        moment = _replay_time()
        return original() if moment is None else (moment - EPOCH) // MICROSECOND * 1_000

    return read


def _of_seconds(original: Any) -> Any:
    def read(seconds: float | None = None, /) -> Any:
        moment = _replay_time() if seconds is None else None
        return original(seconds if moment is None else moment.timestamp())

    return read


def _of_local_time(local_time: Any, takes_format: bool) -> Callable[[Any], Any]:
    def make(original: Any) -> Any:
        def read(*args: Any) -> Any:
            moment = _replay_time() if len(args) == int(takes_format) else None
            if moment is None:
                return original(*args)
            return original(*args, local_time(moment.timestamp()))

        return read

    return make


def _on_the_time_module(name: str, make: Callable[[Any], Any]) -> None:
    original = getattr(time, name)
    replacement = make(original)
    replacement.__name__ = name
    replacement.__doc__ = original.__doc__
    setattr(time, name, replacement)
    _replacements[original] = lambda: replacement


def _patch() -> None:
    makers = {"now": _now, "utcnow": _utcnow, "today": _today}
    for owner, name in _TYPE_READS:
        patch_points.record(
            _points[(owner, name)], _on_the_type(owner, name, makers[name])
        )
    local_time = time.localtime
    _on_the_time_module("time", _seconds)
    _on_the_time_module("time_ns", _nanoseconds)
    _on_the_time_module("localtime", _of_seconds)
    _on_the_time_module("gmtime", _of_seconds)
    _on_the_time_module("ctime", _of_seconds)
    _on_the_time_module("asctime", _of_local_time(local_time, takes_format=False))
    _on_the_time_module("strftime", _of_local_time(local_time, takes_format=True))


def _replace_captured(packages: Iterable[str]) -> None:
    for module in list(sys.modules.values()):
        scope = getattr(module, "__dict__", None)
        if not isinstance(scope, dict):
            continue
        if not _within(_module_of(scope), DATE_LIBRARIES) and not _is_their_code(
            scope, packages
        ):
            continue
        for name, value in list(scope.items()):
            if type(value) is types.BuiltinFunctionType and value in _replacements:
                scope[name] = _replacements[value]()


def install(packages: Iterable[str] = ()) -> None:
    wanted = {"", *packages}
    with _lock:
        if not _replacements:
            _patch()
        if not wanted <= _scanned:
            _replace_captured(wanted)
            _scanned.update(wanted)
