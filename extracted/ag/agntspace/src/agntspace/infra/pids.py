"""Is a process id alive? — dependency-free, three platforms, never raises.

The process lock needs it (2026-09-08): a lock file whose owner was
hard-killed carries a heartbeat up to ``STALE_THRESHOLD`` young, and every
replacement that arrived inside that window refused the lock, exited 3 and
burned a crash-budget slot — measured on the multiplexer's group restart,
where the scheduler's replacement died once before the window expired.
A dead owner is not an owner. PID reuse can only make a dead process look
ALIVE (the heartbeat window still decides that case), never a live one look
dead, so this is a safe EARLY answer, not a replacement for the heartbeat.

Windows: never ``os.kill(pid, 0)`` — on Windows any signal number maps to
TerminateProcess. ``OpenProcess`` with the query-limited right + the exit
code instead. ``None`` means unknowable (the caller falls back to the
heartbeat window).
"""

from __future__ import annotations

import os
import sys


def pid_alive(pid: int) -> bool | None:
    """True when *pid* is a running process, False when it is not, None when
    the answer cannot be had on this platform / for this pid."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return None
    if pid <= 0:
        return False
    if sys.platform == "win32":
        return _win_pid_alive(pid)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # exists, owned by someone else
    except (OverflowError, ValueError):
        return False  # beyond the OS's pid range — no such process can exist (CI, Linux: forged pids)
    except OSError:
        return None
    return True


def _win_pid_alive(pid: int) -> bool | None:
    import ctypes
    from ctypes import wintypes

    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259
    ERROR_INVALID_PARAMETER = 87
    ERROR_ACCESS_DENIED = 5
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            err = ctypes.get_last_error()
            if err == ERROR_INVALID_PARAMETER:
                return False  # no such process
            if err == ERROR_ACCESS_DENIED:
                return True  # exists, protected
            return None
        try:
            code = wintypes.DWORD()
            kernel32.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return None
            return code.value == STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    except Exception:  # noqa: BLE001 — a liveness probe never raises
        return None
