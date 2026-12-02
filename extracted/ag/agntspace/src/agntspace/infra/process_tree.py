"""Stop a child process AND everything under it — the one implementation.

Shared by the multiplexer (whose children are launchers with their own
server child) and the video editor's FFmpeg runner (VID1-01: a cancel must
leave no FFmpeg behind). Windows: ``taskkill /T /F`` (TerminateProcess has
no cascade). POSIX: the child's process group when it was started with
``start_new_session=True`` (``group=True``), else a plain SIGTERM, which a
launcher forwards to its own child (``cli._relay_child``).
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs

__all__ = ["kill_tree", "pid_exists", "terminate_tree"]


def terminate_tree(proc: Any, *, tree: bool = True, group: bool = False) -> None:
    """Best effort; never raises. ``tree=False`` (a test double, or a process
    known to have no children) falls straight to ``proc.terminate()``."""
    pid = getattr(proc, "pid", None)
    if tree and sys.platform == "win32" and pid:
        try:
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(pid)],
                capture_output=True, text=True, timeout=15, **no_window_kwargs(),
            )
            return
        except Exception:  # noqa: BLE001 — fall through to the plain terminate
            pass
    if tree and group and sys.platform != "win32" and pid:
        try:
            os.killpg(os.getpgid(int(pid)), signal.SIGTERM)
            return
        except Exception:  # noqa: BLE001
            pass
    try:
        proc.terminate()
    except Exception:  # noqa: BLE001 — best-effort
        pass


def kill_tree(proc: Any, *, tree: bool = True, group: bool = False) -> None:
    """Force-stop a child and its owned descendants, best effort.

    This is the escalation companion to :func:`terminate_tree`.  Callers that
    promise a bounded cancellation first offer a short graceful window, then
    use this function so a process group cannot outlive the advertised bound.
    """
    pid = getattr(proc, "pid", None)
    if tree and sys.platform == "win32" and pid:
        try:
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(pid)],
                capture_output=True, text=True, timeout=15, **no_window_kwargs(),
            )
            return
        except Exception:  # noqa: BLE001 — fall through to the direct kill
            pass
    if tree and group and sys.platform != "win32" and pid:
        try:
            os.killpg(os.getpgid(int(pid)), signal.SIGKILL)
            return
        except Exception:  # noqa: BLE001 — fall through to the direct kill
            pass
    try:
        proc.kill()
    except Exception:  # noqa: BLE001 — best-effort
        pass


def pid_exists(pid: int) -> bool:
    """Is a process with this id still running? Used to PROVE a cancel
    (the acceptance is measured by the pid no longer existing)."""
    from agntspace.infra.pids import pid_alive

    return bool(pid_alive(int(pid)))
