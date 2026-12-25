"""Machine load probe for a reporting worker — stdlib only.

A worker heartbeat carries CPU, memory and the GPUs (``gpu.py``) so the
dashboard can show which machines are loaded. No psutil dependency: Linux reads ``/proc``, Windows
calls ``GetSystemTimes`` / ``GlobalMemoryStatusEx`` through ctypes, macOS
calls ``host_statistics`` / ``sysctlbyname`` through ctypes and reads
``vm_stat`` (2026-11-13: Machines shows Macs; before that a Mac reported
nothing), and any other platform reports the load average only. A value the platform cannot
measure is ``None`` (shown as "—"), never a guessed zero.

CPU percent is a delta between two samples, so the first call after
construction returns ``None``; the worker loop calls :meth:`sample` once per
heartbeat and the second heartbeat onwards carries a real figure.
"""

from __future__ import annotations

import os
import platform
import socket
import sys
from typing import Any


class MachineProbe:
    """Samples CPU and memory for the local machine."""

    def __init__(self) -> None:
        from agntspace.agent_runs.form import machine_form  # noqa: PLC0415
        from agntspace.agent_runs.gpu import GpuProbe  # noqa: PLC0415

        self._last_cpu: tuple[float, float] | None = None  # (idle, total)
        self._gpu = GpuProbe()
        self._form = machine_form()

    def _cpu_times(self) -> tuple[float, float] | None:
        if sys.platform.startswith("linux"):
            try:
                with open("/proc/stat", encoding="ascii") as fh:
                    parts = fh.readline().split()[1:]
                values = [float(v) for v in parts]
                idle = values[3] + (values[4] if len(values) > 4 else 0.0)
                return idle, sum(values)
            except (OSError, ValueError, IndexError):
                return None
        if sys.platform == "win32":
            try:
                import ctypes
                from ctypes import wintypes

                idle, kernel, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
                if not ctypes.windll.kernel32.GetSystemTimes(  # type: ignore[attr-defined]
                    ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)
                ):
                    return None

                def as_int(ft: Any) -> int:
                    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime

                # Kernel time already includes idle time on Windows.
                return float(as_int(idle)), float(as_int(kernel) + as_int(user))
            except (OSError, AttributeError, ValueError):
                return None
        if sys.platform == "darwin":
            return _darwin_cpu_ticks()
        return None

    def cpu_percent(self) -> float | None:
        now = self._cpu_times()
        last, self._last_cpu = self._last_cpu, now
        if now is None or last is None:
            return None
        idle_delta = now[0] - last[0]
        total_delta = now[1] - last[1]
        if total_delta <= 0:
            return None
        return round(max(0.0, min(100.0, 100.0 * (1.0 - idle_delta / total_delta))), 1)

    @staticmethod
    def memory_mb() -> tuple[float | None, float | None]:
        """(used, total) in MiB, or (None, None) when unmeasurable."""
        if sys.platform.startswith("linux"):
            try:
                info: dict[str, float] = {}
                with open("/proc/meminfo", encoding="ascii") as fh:
                    for line in fh:
                        key, _, rest = line.partition(":")
                        info[key] = float(rest.split()[0])  # kB
                total = info["MemTotal"]
                available = info.get("MemAvailable", info.get("MemFree", 0.0))
                return round((total - available) / 1024, 1), round(total / 1024, 1)
            except (OSError, ValueError, KeyError, IndexError):
                return None, None
        if sys.platform == "win32":
            try:
                import ctypes

                class _MemStatus(ctypes.Structure):
                    _fields_ = [  # noqa: RUF012 — ctypes layout
                        ("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                    ]

                stat = _MemStatus()
                stat.dwLength = ctypes.sizeof(_MemStatus)
                if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):  # type: ignore[attr-defined]
                    return None, None
                mib = 1024 * 1024
                return (
                    round((stat.ullTotalPhys - stat.ullAvailPhys) / mib, 1),
                    round(stat.ullTotalPhys / mib, 1),
                )
            except (OSError, AttributeError, ValueError):
                return None, None
        if sys.platform == "darwin":
            return _darwin_memory_mb()
        return None, None

    @staticmethod
    def load_avg() -> float | None:
        try:
            return round(os.getloadavg()[0], 2)
        except (OSError, AttributeError):
            return None

    def sample(self) -> dict[str, Any]:
        """One heartbeat's worth of machine facts."""
        used, total = self.memory_mb()
        return {
            "host": socket.gethostname(),
            "platform": f"{platform.system()} {platform.release()}".strip(),
            "form": self._form,
            "cpu_percent": self.cpu_percent(),
            "memory_used_mb": used,
            "memory_total_mb": total,
            "load_avg": self.load_avg(),
            "gpus": self._gpu.sample(),
        }


def _darwin_cpu_ticks() -> tuple[float, float] | None:
    """(idle, total) CPU ticks across all cores: ``host_statistics`` with
    ``HOST_CPU_LOAD_INFO`` (user, system, idle, nice)."""
    try:
        import ctypes

        libc = ctypes.CDLL("/usr/lib/libSystem.dylib")
        ticks = (ctypes.c_uint * 4)()
        count = ctypes.c_uint(4)
        host_cpu_load_info = 3
        if libc.host_statistics(libc.mach_host_self(), host_cpu_load_info, ctypes.byref(ticks), ctypes.byref(count)) != 0:
            return None
        return float(ticks[2]), float(sum(ticks))
    except (OSError, AttributeError, ValueError):
        return None


def _darwin_memory_mb() -> tuple[float | None, float | None]:
    """(used, total) MiB, used = total - available. The ONE macOS memory
    measurement is the node preflight's (``sysctl hw.memsize`` + ``vm_stat``
    free + inactive pages); reading it here keeps the two from disagreeing,
    and "used = total - available" is what the Linux branch reports too."""
    from agntspace.infra.node_preflight import _ram_gb  # noqa: PLC0415

    total_gb, available_gb = _ram_gb()
    if total_gb is None:
        return None, None
    total = total_gb * 1024
    if available_gb is None:
        return None, round(total, 1)
    return round(max(0.0, total - available_gb * 1024), 1), round(total, 1)
