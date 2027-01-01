"""Per-run diagnostics with a separate stderr view."""

from __future__ import annotations

import gzip
import json
import os
import re
import shutil
import sys
import threading
import time
from collections.abc import Iterable, Iterator
from contextlib import contextmanager, nullcontext, suppress
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime
from itertools import islice
from pathlib import Path
from typing import Any

from lazaret_ml import notes
from lazaret_ml.config import SECRET_NAMES, Secrets

LOG_NAME = "run.log"
NOTE_SECONDS = 2.0  # how often what a step is doing is written down
MAX_NOTE = 300
# What a command is doing to a run right now, for `status` and the web UI. It is only ever
# shown: the gate reads run.json. The lock says whether that command is still alive.
ACTIVITY_NAME = "activity.json"
ACTIVE_LOCK = ".active.lock"
MAX_LOG_BYTES = 50 * 1024 * 1024
_PRIVATE_KEY = re.compile(r"-----BEGIN [^-\r\n]*PRIVATE KEY-----[\s\S]*")
_TOKEN = re.compile(r"\bhf_[A-Za-z0-9]{16,}|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")
_BEARER = re.compile(r"(?i)\b(?:bearer|basic)\s+[A-Za-z0-9_./+=-]+")
_USERINFO = re.compile(r"(?<=://)[^/\s@]+@")
_QUERY = re.compile(r"(https?://[^\s?\"'<>]+)\?[^\s\"'<>]*", re.IGNORECASE)
_ASSIGNED_SECRET = re.compile(
    r"(?i)\b(?:[a-z0-9]+[_-])*(?:token|password|passwd|api[_-]?key|secret(?:[_-]?access[_-]?key)?)"
    r"[\"']?\s*[:=]\s*(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)"
)


@dataclass(frozen=True)
class Log:
    path: Path
    verbose: int
    secrets: tuple[tuple[str, str], ...]
    command: str = ""

    def redact(self, message: str) -> str:
        for value, kind in self.secrets:
            message = message.replace(value, f"[redacted:{kind}]")
        message = _PRIVATE_KEY.sub("[redacted:ssh-key]", message)
        message = _TOKEN.sub("[redacted:token]", message)
        message = _BEARER.sub("[redacted:authorization]", message)
        message = _USERINFO.sub("[redacted:url-credentials]@", message)
        message = _QUERY.sub(r"\1?[redacted:url-query]", message)
        message = _ASSIGNED_SECRET.sub("[redacted:credential]", message)
        return "".join(c if c.isprintable() else repr(c)[1:-1] for c in message)

    def append(self, line: str) -> None:
        # Separate from the state/decision lock. A logger must never hold that lock.
        from lazaret_ml.runs import _FileLock

        data = (line + "\n").encode("utf-8", errors="backslashreplace")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with _FileLock(self.path.with_name(".run-log.lock")):
            rotated = None
            if self.path.exists() and self.path.stat().st_size + len(data) > MAX_LOG_BYTES:
                rotated = self.path.with_name(f"run.log.{time.time_ns()}")
                os.replace(self.path, rotated)
            with self.path.open("ab") as out:
                out.write(data)
            if rotated is not None:
                compressed = rotated.with_suffix(rotated.suffix + ".gz")
                temp = compressed.with_suffix(".gz.tmp")
                with rotated.open("rb") as source, gzip.open(temp, "wb") as target:
                    shutil.copyfileobj(source, target)
                os.replace(temp, compressed)
                rotated.unlink()


_current: ContextVar[Log | None] = ContextVar("run_log", default=None)


@contextmanager
def capture(folder: Path, verbose: int, secrets: Secrets, command: str) -> Iterator[None]:
    known = sorted(
        ((value, name.lower()) for name in SECRET_NAMES if (value := secrets.get(name))),
        key=lambda item: -len(item[0]),
    )
    logger = Log(folder / LOG_NAME, verbose, tuple(known), command)
    token = _current.set(logger)
    start = time.monotonic()
    try:
        with _active(folder):
            emit(f"command {command} started")
            yield
    finally:
        try:
            emit(f"command {command} ended after {time.monotonic() - start:.3f}s")
        finally:
            _current.reset(token)


@contextmanager
def _active(folder: Path) -> Iterator[None]:
    """Hold the run's activity lock while a command works on it, and clear the activity
    when it ends. A killed process loses the lock and leaves the activity behind, which is
    how :func:`activity` tells an interrupted run. Showing this is never worth a failure."""
    from lazaret_ml.runs import RunStateError, _FileLock

    lock = _FileLock(folder / ACTIVE_LOCK, timeout=1)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        lock.__enter__()
        held = True
    except (OSError, RunStateError):  # another command is on this run, or no locking here
        held = False
    try:
        if held:
            _clear_activity(folder)  # left by a process that was killed
        yield
    finally:
        if held:
            _clear_activity(folder)
            lock.__exit__(None, None, None)


def _clear_activity(folder: Path) -> None:
    with suppress(OSError):
        (folder / ACTIVITY_NAME).unlink(missing_ok=True)


def _set_activity(logger: Log, step: str, started_at: str, note: str = "") -> None:
    from lazaret_ml.runs import _write_atomic

    data = {"command": logger.command, "step": step, "started_at": started_at, "note": note}
    with suppress(OSError):
        _write_atomic(logger.path.with_name(ACTIVITY_NAME), json.dumps(data).encode())


@contextmanager
def _noting(logger: Log, step: str) -> Iterator[None]:
    """Keep the activity's note at what the step says it is doing, for the web UI and
    `status`. The terminal's own progress line still hears it."""
    started_at = datetime.now(UTC).isoformat(timespec="seconds")
    _set_activity(logger, step, started_at)
    latest: list[notes.Note] = [""]
    done = threading.Event()

    def heard(text: notes.Note) -> None:
        latest[0] = text

    def write() -> None:
        shown = ""
        while not done.wait(NOTE_SECONDS):
            text = latest[0]
            # A note may read files that are going away. It is never worth a failure.
            with suppress(Exception):
                now = logger.redact(text if isinstance(text, str) else text())[:MAX_NOTE]
                if now != shown:
                    _set_activity(logger, step, started_at, now)
                    shown = now

    writer = threading.Thread(target=write, daemon=True)
    writer.start()
    try:
        with notes.also(heard):
            yield
    finally:
        done.set()
        writer.join()


def activity(folder: Path) -> dict[str, Any] | None:
    """The command and step working on the run in ``folder``, and whether that process is
    still ``alive``; None when no command is on it, or only the one asking."""
    from lazaret_ml.runs import RunStateError, _FileLock

    logger = _current.get()
    if logger is not None and logger.path.parent == folder:
        return None
    try:
        data = json.loads((folder / ACTIVITY_NAME).read_text(encoding="utf-8"))
        found = {key: str(data[key]) for key in ("command", "step", "started_at")}
        datetime.fromisoformat(found["started_at"])
        found["note"] = str(data.get("note") or "")
    except (OSError, ValueError, KeyError, TypeError):
        return None
    alive = False
    if (folder / ACTIVE_LOCK).is_file():
        try:
            with _FileLock(folder / ACTIVE_LOCK, timeout=0):
                pass
        except RunStateError:
            alive = True
        except OSError:
            return None
    if not alive and not (folder / ACTIVITY_NAME).is_file():
        return None  # it finished while this was looking
    return {**found, "alive": alive}


def emit(message: str, *, debug: bool = False) -> None:
    _emit((message,), debug=debug)


def _emit(messages: Iterable[str], *, debug: bool) -> None:
    logger = _current.get()
    if logger is None:
        return
    from lazaret_ml.runs import RunStateError

    level = "DEBUG" if debug else "INFO"
    timestamp = datetime.now(UTC).isoformat(timespec="milliseconds")
    lines = "\n".join(
        f"{timestamp} {level} {logger.redact(message)[:2048]}" for message in messages
    )
    try:
        logger.append(lines)
    except (OSError, RunStateError):
        # Diagnostics do not change the gate's verdict or its machine-readable output.
        print("lazaret: could not append to run.log", file=sys.stderr)
    if logger.verbose >= (2 if debug else 1):
        # On a terminal, take the live progress line off first; it is drawn again after.
        clear = "\r\x1b[K" if sys.stderr.isatty() else ""
        print(f"{clear}{lines}", file=sys.stderr)


def debug_events(source: str, messages: Iterable[str], limit: int) -> None:
    if _current.get() is None:
        return

    # Hold the file lock for batches, not every line of a large host trace.
    def bounded() -> Iterator[str]:
        for index, message in enumerate(messages):
            if index == limit:
                yield f"{source}: additional events omitted after {limit} records"
                break
            yield f"{source}: {message}"

    events = bounded()
    while batch := tuple(islice(events, 128)):
        _emit(batch, debug=True)


@contextmanager
def phase(name: str) -> Iterator[None]:
    start = time.monotonic()
    logger = _current.get()
    emit(f"step {name} started")
    try:
        with _noting(logger, name) if logger is not None else nullcontext():
            yield
    except BaseException as exc:
        emit(f"step {name} interrupted ({type(exc).__name__})")
        raise
    finally:
        emit(f"step {name} ended after {time.monotonic() - start:.3f}s")


def subprocess_done(executable: str, started: float, outcome: int | str) -> None:
    # Command arguments and child output can contain inline scripts or credentials.
    emit(
        f"subprocess {Path(executable).name} outcome={outcome} duration={time.monotonic() - started:.3f}s"
    )
