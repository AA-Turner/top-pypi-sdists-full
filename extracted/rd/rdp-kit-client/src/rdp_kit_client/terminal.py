"""The terminal a command was typed in, on Windows. rdp-kit-client is a window program there (no terminal
opens beside its window), so a command starts without one: this finds it again and speaks and listens there.
What was sent to a file or a pipe stays as it is. Elsewhere there is nothing to do."""

import signal
import sys

PARENTS = 8  # uvx, uv, the launcher, Python: the terminal belongs to one of them


def attach() -> bool:
    """True when the command has a terminal, or needs none."""
    if sys.platform != "win32" or None not in (sys.stdin, sys.stdout, sys.stderr):
        return True
    import ctypes
    import msvcrt
    import os

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.SetStdHandle.argtypes = (ctypes.c_uint32, ctypes.c_void_p)
    if not any(kernel.AttachConsole(pid) for pid in _parents(kernel, os.getpid())):
        return False
    for number, name, file, mode in ((-10, "stdin", "CONIN$", "r"), (-11, "stdout", "CONOUT$", "w"),
                                     (-12, "stderr", "CONOUT$", "w")):
        if getattr(sys, name) is None:
            stream = open(file, mode, encoding="utf-8", errors="replace", buffering=1)
            setattr(sys, name, stream)
            # for the programs started from here too
            kernel.SetStdHandle(ctypes.c_uint32(number).value, msvcrt.get_osfhandle(stream.fileno()))
    signal.signal(signal.SIGINT, signal.default_int_handler)
    return True


def _parents(kernel, pid: int):
    """The programs above this one, the nearest first."""
    import ctypes

    class Entry(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint32), ("usage", ctypes.c_uint32), ("pid", ctypes.c_uint32),
                    ("heap", ctypes.c_size_t), ("module", ctypes.c_uint32), ("threads", ctypes.c_uint32),
                    ("parent", ctypes.c_uint32), ("priority", ctypes.c_long), ("flags", ctypes.c_uint32),
                    ("name", ctypes.c_wchar * 260)]

    kernel.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    kernel.Process32FirstW.argtypes = kernel.Process32NextW.argtypes = (ctypes.c_void_p, ctypes.POINTER(Entry))
    kernel.CloseHandle.argtypes = (ctypes.c_void_p,)
    all_now = kernel.CreateToolhelp32Snapshot(2, 0)  # TH32CS_SNAPPROCESS
    above = {}
    entry = Entry(size=ctypes.sizeof(Entry))
    more = kernel.Process32FirstW(all_now, ctypes.byref(entry))
    while more:
        above[entry.pid] = entry.parent
        more = kernel.Process32NextW(all_now, ctypes.byref(entry))
    kernel.CloseHandle(all_now)
    for _ in range(PARENTS):
        pid = above.get(pid, 0)
        if not pid:
            return
        yield pid
