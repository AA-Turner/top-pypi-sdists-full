"""Run at normal priority when Task Scheduler started us in the background class.

Measured on the owner's machine, 2026-11-13. From 2026-04-30 the Windows
autostart task was registered with ``<Priority>7</Priority>``. Task
Scheduler turns 7 into three things for the process and every child it
starts: BelowNormal CPU class, Low I/O priority and Low memory priority.
Windows then treats the whole platform as background work. With a 29 GB
WSL virtual machine on the same PC, the page process held 4,131 MB of
private memory with 143 MB of it in RAM. A call as small as
``Path.exists()`` waited seconds for its pages to come back from the page
file at low disk priority, the event loop stalled for up to six minutes,
and a start took two minutes.

Two fixes, because one does not reach installed machines:

* ``automation/daemon.py`` now registers the task with priority 4 (normal).
* This module restores normal priority on the running process. A task
  registered by an older version still says 7, and it is only re-written
  when the user installs autostart again.

Only the BelowNormal class is treated as "Task Scheduler's default". A
process someone started at Idle (``start /low``) keeps what it was given,
and ``AGNTSPACE_KEEP_PRIORITY=1`` turns this off entirely.
"""

from __future__ import annotations

import logging
import os
import sys
from dataclasses import dataclass

log = logging.getLogger(__name__)

_BELOW_NORMAL_PRIORITY_CLASS = 0x4000
_NORMAL_PRIORITY_CLASS = 0x20
_PROCESS_MEMORY_PRIORITY = 0  # PROCESS_INFORMATION_CLASS.ProcessMemoryPriority
_MEMORY_PRIORITY_NORMAL = 5
_PROCESS_IO_PRIORITY = 33  # PROCESSINFOCLASS.ProcessIoPriority
_IO_PRIORITY_NORMAL = 2

_CLASS_NAMES = {0x40: "idle", 0x4000: "below_normal", 0x20: "normal", 0x8000: "above_normal", 0x80: "high", 0x100: "realtime"}


@dataclass(frozen=True)
class PriorityResult:
    """What ``restore_normal_priority`` found and did."""

    found: str  # the CPU class at start: "below_normal", "normal", ... or "" off Windows
    restored: bool
    detail: str = ""


def keep_priority_requested(value: str | None = None) -> bool:
    raw = os.environ.get("AGNTSPACE_KEEP_PRIORITY", "") if value is None else value
    return raw.strip().lower() in {"1", "true", "on", "yes"}


def restore_normal_priority() -> PriorityResult:
    """Lift this process out of the background class. Never raises.

    Children started afterwards inherit the restored values, so the
    supervisor calls this before it spawns anything.
    """
    if sys.platform != "win32":
        return PriorityResult("", False, "not Windows")
    if keep_priority_requested():
        return PriorityResult("", False, "AGNTSPACE_KEEP_PRIORITY is set")
    try:
        return _restore_windows()
    except Exception as exc:  # noqa: BLE001 — priority is never worth a failed start
        return PriorityResult("", False, f"could not read or set priority: {exc}")


def _restore_windows() -> PriorityResult:
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.GetPriorityClass.argtypes = [wintypes.HANDLE]
    kernel32.GetPriorityClass.restype = wintypes.DWORD
    kernel32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.SetPriorityClass.restype = wintypes.BOOL
    kernel32.SetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel32.SetProcessInformation.restype = wintypes.BOOL

    me = kernel32.GetCurrentProcess()
    found = int(kernel32.GetPriorityClass(me))
    name = _CLASS_NAMES.get(found, hex(found))
    if found != _BELOW_NORMAL_PRIORITY_CLASS:
        return PriorityResult(name, False, "not the background class")

    done: list[str] = []
    if kernel32.SetPriorityClass(me, _NORMAL_PRIORITY_CLASS):
        done.append("cpu")
    memory = wintypes.ULONG(_MEMORY_PRIORITY_NORMAL)
    if kernel32.SetProcessInformation(me, _PROCESS_MEMORY_PRIORITY, ctypes.byref(memory), ctypes.sizeof(memory)):
        done.append("memory")
    ntdll = ctypes.WinDLL("ntdll")
    ntdll.NtSetInformationProcess.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.ULONG]
    ntdll.NtSetInformationProcess.restype = ctypes.c_long
    io = wintypes.ULONG(_IO_PRIORITY_NORMAL)
    if ntdll.NtSetInformationProcess(me, _PROCESS_IO_PRIORITY, ctypes.byref(io), ctypes.sizeof(io)) == 0:
        done.append("io")
    return PriorityResult(name, bool(done), "restored " + ", ".join(done) if done else "nothing could be set")


def current_priority() -> dict[str, str]:
    """CPU class, I/O priority and memory priority of this process, by name.

    Empty off Windows. For status surfaces and tests; never raises.
    """
    if sys.platform != "win32":
        return {}
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        kernel32.GetPriorityClass.argtypes = [wintypes.HANDLE]
        kernel32.GetPriorityClass.restype = wintypes.DWORD
        kernel32.GetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        kernel32.GetProcessInformation.restype = wintypes.BOOL
        ntdll = ctypes.WinDLL("ntdll")
        ntdll.NtQueryInformationProcess.argtypes = [
            wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.ULONG, ctypes.POINTER(wintypes.ULONG),
        ]
        ntdll.NtQueryInformationProcess.restype = ctypes.c_long
        me = kernel32.GetCurrentProcess()
        cpu = int(kernel32.GetPriorityClass(me))
        io = wintypes.ULONG(0)
        returned = wintypes.ULONG(0)
        io_ok = ntdll.NtQueryInformationProcess(me, _PROCESS_IO_PRIORITY, ctypes.byref(io), ctypes.sizeof(io), ctypes.byref(returned)) == 0
        memory = wintypes.ULONG(0)
        memory_ok = bool(kernel32.GetProcessInformation(me, _PROCESS_MEMORY_PRIORITY, ctypes.byref(memory), ctypes.sizeof(memory)))
        io_names = {0: "very_low", 1: "low", 2: "normal", 3: "high"}
        memory_names = {1: "very_low", 2: "low", 3: "medium", 4: "below_normal", 5: "normal"}
        return {
            "cpu": _CLASS_NAMES.get(cpu, hex(cpu)),
            "io": io_names.get(int(io.value), str(io.value)) if io_ok else "unknown",
            "memory": memory_names.get(int(memory.value), str(memory.value)) if memory_ok else "unknown",
        }
    except Exception:  # noqa: BLE001 — a status read must not fail its caller
        return {}
