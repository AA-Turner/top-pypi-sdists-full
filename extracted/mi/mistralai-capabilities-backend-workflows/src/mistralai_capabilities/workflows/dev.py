"""The file-watching loop the worker runs under in development (the app's ``worker.entrypoints.dev``)."""

import signal
import subprocess
import threading
from collections.abc import Sequence
from pathlib import Path

from watchfiles import watch

__all__ = ["serve"]

# How often the worker is checked for an exit while no file changes.
_POLL_MS = 500
# How long the worker gets to shut down after SIGTERM before it is killed; above the SDK's 25 s
# drain so the drain is not cut short.
_STOP_TIMEOUT_SECONDS = 30


def serve(command: Sequence[str], paths: Sequence[str | Path]) -> int:
    """Run ``command``, and restart it whenever a file under ``paths`` changes.

    If the run started at launch exits on its own, return its exit status, so a worker that cannot
    start ends the dev process and ``mistral apps dev`` reports it as exited. If a run started by an
    edit exits, keep waiting and start it again on the next edit, since a save can catch the code
    half-written. SIGINT or SIGTERM stops the run and returns 0. The worker owns SIGTERM itself
    on SDK 4 and drains on it; the stop here sends it, so a SIGINT is what ends a worker that
    ignores it. Call it from the main thread: it installs the handlers while it runs, and puts
    back the ones it found when it returns.
    """
    stopping = threading.Event()
    previous = {
        stop_signal: signal.signal(stop_signal, lambda _signum, _frame: stopping.set())
        for stop_signal in (signal.SIGINT, signal.SIGTERM)
    }
    try:
        return _serve(command, paths, stopping)
    except KeyboardInterrupt:
        return 0
    finally:
        for stop_signal, handler in previous.items():
            signal.signal(stop_signal, handler)


def _serve(command: Sequence[str], paths: Sequence[str | Path], stopping: threading.Event) -> int:
    worker = subprocess.Popen(command)
    edited = False
    try:
        for changes in watch(*paths, stop_event=stopping, rust_timeout=_POLL_MS, yield_on_timeout=True):
            if changes:
                _stop(worker)
                if stopping.is_set():
                    break
                worker = subprocess.Popen(command)
                edited = True
                continue
            # Polled on every tick, so a run an edit started is reaped as soon as it exits. The
            # stop signal's handler has run before this, so a stop-caused exit is not read here.
            if worker.poll() is not None and not edited and not stopping.is_set():
                # A signal death is -N here; report it as a shell would, 128 + N.
                return worker.returncode if worker.returncode >= 0 else 128 - worker.returncode
    finally:
        _stop(worker)
    return 0


def _stop(worker: subprocess.Popen[bytes]) -> None:
    if worker.poll() is not None:
        return
    worker.send_signal(signal.SIGTERM)
    try:
        worker.wait(_STOP_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        worker.kill()
        worker.wait()
