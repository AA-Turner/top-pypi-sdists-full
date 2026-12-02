"""Run one FFmpeg child with progress and a cancel that really stops it
(VID1-01 section 7).

``run_ffmpeg`` starts the child with ``-progress pipe:1`` parsing, polls
``cancelled()`` at least every ``poll_seconds``, and when it answers True
stops the child AND its tree (``infra.process_tree.terminate_tree``) — from
the flag to "no FFmpeg left" is bounded by one poll plus the kill, measured
by the pid no longer existing.

Blocking ``subprocess.Popen`` with reader threads, never asyncio
subprocesses: a Windows event loop that is not a Proactor (uvicorn can run a
Selector loop) cannot spawn asyncio children, and the worker must not care.
"""

from __future__ import annotations

import asyncio
import subprocess
import sys
import threading
import time
from collections import deque
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs
from agntspace.infra.process_tree import kill_tree, pid_exists, terminate_tree

__all__ = ["FfmpegResult", "run_ffmpeg", "parse_progress_seconds"]

ProgressCb = Callable[[float], Awaitable[None] | None]
CancelCb = Callable[[], Awaitable[bool] | bool]
ProcessObserver = Callable[[subprocess.Popen[bytes] | None], None]


@dataclass
class FfmpegResult:
    returncode: int | None
    cancelled: bool = False
    stderr_tail: str = ""
    stdout: str = ""
    pid: int | None = None
    elapsed: float = 0.0
    progress_lines: int = 0
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.cancelled and self.returncode == 0


def parse_progress_seconds(line: str) -> float | None:
    """``out_time_us=12345678`` / ``out_time_ms=…`` (both microseconds in
    FFmpeg's progress output) / ``out_time=00:00:12.34`` → seconds."""
    key, _, value = line.strip().partition("=")
    value = value.strip()
    try:
        if key in ("out_time_us", "out_time_ms"):
            v = int(value)
            return v / 1_000_000 if v >= 0 else None
        if key == "out_time":
            h, m, s = value.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    except (ValueError, TypeError):
        return None
    return None


async def _maybe(result: Any) -> Any:
    if asyncio.iscoroutine(result) or isinstance(result, Awaitable):
        return await result
    return result


async def run_ffmpeg(
    argv: list[str],
    *,
    duration_s: float | None = None,
    on_progress: ProgressCb | None = None,
    cancelled: CancelCb | None = None,
    poll_seconds: float = 0.5,
    capture_stdout: bool = False,
    timeout_s: float | None = None,
    stderr_lines: int | None = 60,
    process_observer: ProcessObserver | None = None,
) -> FfmpegResult:
    """Run ``argv`` (list form; ``argv[0]`` from ``infra.ffmpeg``). With
    ``duration_s`` set, ``-progress pipe:1 -nostats`` is inserted after the
    binary and ``on_progress`` receives 0..1. ``capture_stdout`` keeps stdout
    (for ffprobe / filters that print) instead of parsing progress.
    ``stderr_lines=None`` keeps every stderr line (``silencedetect`` logs
    there)."""
    want_progress = duration_s is not None and duration_s > 0 and not capture_stdout
    full = list(argv)
    if want_progress:
        full = [full[0], "-progress", "pipe:1", "-nostats", *full[1:]]
    kwargs: dict[str, Any] = dict(no_window_kwargs())
    if sys.platform != "win32":
        kwargs["start_new_session"] = True  # its own process group, so the cancel reaches every child
    started = time.monotonic()
    proc = subprocess.Popen(  # noqa: S603 — list-form argv, binary from the resolver
        full, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs,
    )
    if process_observer is not None:
        process_observer(proc)
    tail: deque[str] = deque(maxlen=stderr_lines)
    out_chunks: list[str] = []
    latest = {"seconds": 0.0, "lines": 0}

    def _drain_stderr() -> None:
        assert proc.stderr is not None
        for raw in iter(proc.stderr.readline, b""):
            tail.append(raw.decode("utf-8", "replace").rstrip())

    def _drain_stdout() -> None:
        assert proc.stdout is not None
        for raw in iter(proc.stdout.readline, b""):
            text = raw.decode("utf-8", "replace")
            if capture_stdout:
                out_chunks.append(text)
                continue
            secs = parse_progress_seconds(text)
            if secs is not None:
                latest["seconds"] = secs
                latest["lines"] += 1

    threads = [threading.Thread(target=_drain_stderr, daemon=True), threading.Thread(target=_drain_stdout, daemon=True)]
    for t in threads:
        t.start()

    was_cancelled = False
    last_reported = -1.0
    try:
        while proc.poll() is None:
            await asyncio.sleep(poll_seconds)
            if cancelled is not None and await _maybe(cancelled()):
                was_cancelled = True
                break
            if timeout_s is not None and time.monotonic() - started > timeout_s:
                tail.append(f"[agntspace] stopped after {timeout_s:.0f} s")
                break
            if want_progress and on_progress is not None and latest["seconds"] != last_reported:
                last_reported = latest["seconds"]
                await _maybe(on_progress(max(0.0, min(1.0, latest["seconds"] / float(duration_s)))))
    except asyncio.CancelledError:
        was_cancelled = True
        raise
    finally:
        if proc.poll() is None:
            terminate_tree(proc, tree=True, group=True)
            # Cancellation is promised to remove the child within two seconds.
            # Leave budget for the poll interval, forced group kill and reap;
            # a two-second SIGTERM grace consumed the whole public bound under
            # CI load and left the FFmpeg pid observable after Cancel returned.
            deadline = time.monotonic() + 0.25
            while proc.poll() is None and time.monotonic() < deadline:
                await asyncio.sleep(0.05)
            if proc.poll() is None:
                kill_tree(proc, tree=True, group=True)
            # Prove it: a cancel is measured by the pid no longer existing.
            deadline = time.monotonic() + 1.0
            while pid_exists(proc.pid) and time.monotonic() < deadline:
                proc.poll()  # reap an exited direct child instead of counting its zombie pid
                await asyncio.sleep(0.05)
        for t in threads:
            t.join(timeout=2.0)
        if process_observer is not None:
            process_observer(None)
    if not was_cancelled and cancelled is not None:
        # An owner may have force-stopped the registered child directly while
        # this task was asleep. Preserve the durable cancellation outcome even
        # when proc.poll() observes that exit before the next loop callback.
        was_cancelled = bool(await _maybe(cancelled()))
    if want_progress and on_progress is not None and not was_cancelled and proc.returncode == 0:
        await _maybe(on_progress(1.0))
    return FfmpegResult(
        returncode=proc.returncode,
        cancelled=was_cancelled,
        stderr_tail="\n".join(tail),
        stdout="".join(out_chunks),
        pid=proc.pid,
        elapsed=time.monotonic() - started,
        progress_lines=int(latest["lines"]),
    )
