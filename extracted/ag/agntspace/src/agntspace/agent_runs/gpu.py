"""GPU readings for a machine heartbeat — standard library only.

What each platform reports, measured on the owner's laptop (RTX 5080,
Windows 11, 2026-12-21) unless said otherwise:

* **NVIDIA (Windows, Linux)** — the driver's own library, NVML
  (``nvml.dll`` / ``libnvidia-ml.so.1``), read through ctypes. Starting it
  costs ~2 s once; each reading after that ~8 ms. ``nvidia-smi`` pays the
  start on every call (3 s each), which is why it is not used. NVML gives
  use, memory, temperature and power per card, and the processes on it. On
  Linux each process comes with its GPU memory. On Windows (the WDDM
  driver) NVML lists every process that touches the card, desktop apps
  included (46 on that laptop), and no memory for any of them.
* **Windows per-process memory** — from Windows' own counters
  ``\\GPU Process Memory(*)\\Dedicated Usage`` and ``Total Committed``
  through ``pdh.dll``, the smaller of the two per process. Windows can leave
  ``Dedicated Usage`` far too high: on 2026-12-24 it gave Slack 63 GB on a
  16 GB card, and every process together 83.5 GB against 15.2 GB in use. A
  process cannot hold more than is committed to it (114 MB for Slack), and
  capped that way the processes came to 16.2 GB. ``Local Usage`` is not the
  answer: it falls to 0 for a loaded model that sits idle, 11 GB still on
  the card. The query is opened once (~0.7 s) and read each heartbeat. Windows names an adapter
  by LUID and NVML does not, so a card's adapter is the one whose processes
  overlap most with NVML's process list for that card.
* **Apple silicon (macOS)** — ``ioreg -c IOAccelerator`` carries the GPU's
  ``Device Utilization %`` and the memory it holds. Memory is shared with
  the CPU, so there is no separate total; per-process figures need
  administrator rights, so none are reported. Parsed from ioreg's
  documented output, not yet read on one of the owner's Macs.
* **Anything else** — an empty list: no card shows a made-up 0%.

A value a platform cannot measure is ``None``. :func:`clean_gpus` is the ONE
shape the server stores and every reader uses.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from typing import Any

log = logging.getLogger(__name__)

MAX_GPUS = 8  # arch:deterministic — storage bound per heartbeat
MAX_PROCESSES = 5  # arch:deterministic — processes kept per GPU, largest memory first
_NVML_RETRY_S = 600  # arch:deterministic — a failed driver start is retried this often, not every heartbeat
_PDH_REBUILD_S = 60  # arch:deterministic — the counter query is rebuilt at most this often
_IOREG_TIMEOUT_S = 5  # arch:deterministic — a hung ioreg must not hold the heartbeat
_NVML_NOT_AVAILABLE = 0xFFFFFFFFFFFFFFFF  # NVML's own "no value" for a process's memory
_MIB = 1024 * 1024


class GpuProbe:
    """Reads this machine's GPUs. Keep one for the life of the heartbeat
    loop: it holds the driver library and the counter query open."""

    def __init__(self) -> None:
        self._nvml: Any = None
        self._nvml_failed_at = 0.0
        self._pdh: _PdhQuery | None = None
        self._pdh_built_at = 0.0

    def sample(self) -> list[dict[str, Any]]:
        try:
            if sys.platform == "darwin":
                return clean_gpus(_apple_gpus())
            return clean_gpus(self._nvidia())
        except Exception:  # noqa: BLE001 — a GPU reading must never break the heartbeat
            log.debug("gpu probe failed", exc_info=True)
            return []

    # ── NVIDIA ──────────────────────────────────────────────────────
    def _nvidia(self) -> list[dict[str, Any]]:
        nvml = self._nvml_lib()
        if nvml is None:
            return []
        gpus, pids = _read_nvml(nvml)
        if not gpus:
            return []
        if sys.platform == "win32":
            memory = self._windows_memory(set().union(*pids.values()) if pids else set())
            names = windows_process_names() if memory else {}
            attach_windows_processes(gpus, pids, memory, name_of=names.get)
        return gpus

    def _nvml_lib(self) -> Any:
        if self._nvml is not None:
            return self._nvml
        if self._nvml_failed_at and time.monotonic() - self._nvml_failed_at < _NVML_RETRY_S:
            return None
        lib = _load_nvml()
        if lib is None or lib.nvmlInit_v2() != 0:
            self._nvml_failed_at = time.monotonic()
            return None
        self._nvml = lib
        return lib

    def _windows_memory(self, nvml_pids: set[int]) -> dict[str, dict[int, float]]:
        now = time.monotonic()
        if self._pdh is None:
            self._pdh, self._pdh_built_at = _PdhQuery.open(), now
        if self._pdh is None:
            return {}
        memory = self._pdh.read()
        seen = {pid for by_pid in memory.values() for pid in by_pid}
        # A process that started after the query opened may be missing from
        # it; NVML names every process on the card, so a gap means rebuild.
        if nvml_pids - seen and now - self._pdh_built_at >= _PDH_REBUILD_S:
            self._pdh.close()
            self._pdh, self._pdh_built_at = _PdhQuery.open(), now
            memory = self._pdh.read() if self._pdh else {}
        return memory


def _load_nvml() -> Any:
    import ctypes  # noqa: PLC0415

    names = ["nvml.dll", r"C:\Program Files\NVIDIA Corporation\NVSMI\nvml.dll"] if sys.platform == "win32" else ["libnvidia-ml.so.1", "libnvidia-ml.so"]
    for name in names:
        try:
            return ctypes.WinDLL(name) if sys.platform == "win32" else ctypes.CDLL(name)  # type: ignore[attr-defined]
        except OSError:
            continue
    return None


def _read_nvml(nvml: Any) -> tuple[list[dict[str, Any]], dict[int, set[int]]]:
    """Every card's readings, and the pids NVML lists on each card. On Linux
    the processes (with memory) are attached here; on Windows NVML has no
    memory for them, so :func:`attach_windows_processes` does it."""
    import ctypes  # noqa: PLC0415

    class _Util(ctypes.Structure):
        _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]  # noqa: RUF012 — ctypes layout

    class _Mem(ctypes.Structure):
        _fields_ = [("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong), ("used", ctypes.c_ulonglong)]  # noqa: RUF012 — ctypes layout

    class _Proc(ctypes.Structure):
        _fields_ = [  # noqa: RUF012 — ctypes layout (nvmlProcessInfo_v2/_v3)
            ("pid", ctypes.c_uint), ("usedGpuMemory", ctypes.c_ulonglong),
            ("gpuInstanceId", ctypes.c_uint), ("computeInstanceId", ctypes.c_uint),
        ]

    count = ctypes.c_uint(0)
    if nvml.nvmlDeviceGetCount_v2(ctypes.byref(count)) != 0:
        return [], {}
    gpus: list[dict[str, Any]] = []
    pids: dict[int, set[int]] = {}
    for index in range(min(count.value, MAX_GPUS)):
        handle = ctypes.c_void_p()
        if nvml.nvmlDeviceGetHandleByIndex_v2(index, ctypes.byref(handle)) != 0:
            continue
        name = ctypes.create_string_buffer(96)
        nvml.nvmlDeviceGetName(handle, name, 96)
        util, mem = _Util(), _Mem()
        temp, power = ctypes.c_uint(0), ctypes.c_uint(0)
        has_util = nvml.nvmlDeviceGetUtilizationRates(handle, ctypes.byref(util)) == 0
        has_mem = nvml.nvmlDeviceGetMemoryInfo(handle, ctypes.byref(mem)) == 0
        has_temp = nvml.nvmlDeviceGetTemperature(handle, 0, ctypes.byref(temp)) == 0
        has_power = nvml.nvmlDeviceGetPowerUsage(handle, ctypes.byref(power)) == 0
        procs: dict[int, float | None] = {}
        for getter in ("nvmlDeviceGetComputeRunningProcesses_v3", "nvmlDeviceGetGraphicsRunningProcesses_v3"):
            size = ctypes.c_uint(512)
            buf = (_Proc * 512)()
            try:
                if getattr(nvml, getter)(handle, ctypes.byref(size), buf) != 0:
                    continue
            except AttributeError:  # a driver older than the _v3 entry points
                continue
            for i in range(min(size.value, 512)):
                used = buf[i].usedGpuMemory
                mb = None if used == _NVML_NOT_AVAILABLE else used / _MIB
                procs[buf[i].pid] = mb if mb is not None else procs.get(buf[i].pid)
        pids[index] = set(procs)
        gpus.append({
            "index": index,
            "name": name.value.decode("utf-8", "replace"),
            "vendor": "nvidia",
            "utilization_percent": float(util.gpu) if has_util else None,
            "memory_used_mb": round(mem.used / _MIB, 1) if has_mem else None,
            "memory_total_mb": round(mem.total / _MIB, 1) if has_mem else None,
            "temperature_c": float(temp.value) if has_temp else None,
            "power_w": round(power.value / 1000, 1) if has_power else None,
            "processes": [] if sys.platform == "win32" else _linux_processes(procs),
        })
    return gpus, pids


def _linux_processes(procs: dict[int, float | None]) -> list[dict[str, Any]]:
    out = [{"pid": pid, "name": _linux_process_name(pid), "memory_mb": round(mb, 1)} for pid, mb in procs.items() if mb]
    out.sort(key=lambda p: p["memory_mb"], reverse=True)
    return out[:MAX_PROCESSES]


def _linux_process_name(pid: int) -> str:
    try:
        with open(f"/proc/{pid}/comm", encoding="utf-8", errors="replace") as fh:
            return fh.read().strip()
    except OSError:
        return ""  # a process in another container or already gone


def attach_windows_processes(
    gpus: list[dict[str, Any]],
    pids: dict[int, set[int]],
    memory: dict[str, dict[int, float]],
    *,
    name_of: Callable[[int], str | None] | None = None,
) -> None:
    """Give each card its processes from Windows' counters, largest first.

    ``memory`` is ``{adapter luid: {pid: MB}}``. The adapter that shares the
    most pids with NVML's list for a card is that card; a card with no
    overlap gets no process list rather than another adapter's (an
    integrated GPU's) processes.
    """
    for gpu in gpus:
        on_card = pids.get(gpu["index"], set())
        best, overlap = None, 0
        for luid, by_pid in memory.items():
            shared = len(on_card & set(by_pid))
            if shared > overlap:
                best, overlap = luid, shared
        procs = [
            {"pid": pid, "name": (name_of(pid) if name_of else "") or "", "memory_mb": round(mb, 1)}
            for pid, mb in (memory.get(best, {}) if best is not None else {}).items()
            if mb > 0
        ]
        procs.sort(key=lambda p: p["memory_mb"], reverse=True)
        gpu["processes"] = procs[:MAX_PROCESSES]


_PDH_INSTANCE = re.compile(r"^pid_(\d+)_luid_(0x[0-9a-f]+_0x[0-9a-f]+)_phys_\d+$", re.IGNORECASE)  # arch:deterministic — Windows' own instance-name syntax


def parse_pdh_instances(items: list[tuple[str, float]]) -> dict[str, dict[int, float]]:
    """``[(instance name, bytes)]`` → ``{luid: {pid: MB}}``. A process with
    several segments on one adapter is summed."""
    out: dict[str, dict[int, float]] = {}
    for name, value in items:
        m = _PDH_INSTANCE.match(name or "")
        if not m:
            continue
        by_pid = out.setdefault(m.group(2).lower(), {})
        pid = int(m.group(1))
        by_pid[pid] = by_pid.get(pid, 0.0) + max(0.0, value) / _MIB
    return out


def cap_by_committed(
    used: dict[str, dict[int, float]], committed: dict[str, dict[int, float]]
) -> dict[str, dict[int, float]]:
    """Each process's memory, never more than is committed to it. A process
    with no committed figure keeps its own."""
    return {
        luid: {pid: min(mb, committed.get(luid, {}).get(pid, mb)) for pid, mb in by_pid.items()}
        for luid, by_pid in used.items()
    }


class _PdhQuery:
    """An open query on each process's GPU memory (Windows)."""

    _FMT_LARGE = 0x00000400
    _USED = "\\GPU Process Memory(*)\\Dedicated Usage"  # arch:deterministic — Windows' own counter path
    _COMMITTED = "\\GPU Process Memory(*)\\Total Committed"  # arch:deterministic — Windows' own counter path

    def __init__(self, pdh: Any, query: Any, used: Any, committed: Any) -> None:
        self._pdh, self._query, self._used, self._committed = pdh, query, used, committed

    @classmethod
    def open(cls) -> _PdhQuery | None:
        try:
            import ctypes  # noqa: PLC0415
            from ctypes import wintypes  # noqa: PLC0415

            pdh = ctypes.windll.pdh  # type: ignore[attr-defined]
            query, used, committed = wintypes.HANDLE(), wintypes.HANDLE(), wintypes.HANDLE()
            if pdh.PdhOpenQueryW(None, None, ctypes.byref(query)) != 0:
                return None
            if (
                pdh.PdhAddEnglishCounterW(query, cls._USED, None, ctypes.byref(used)) != 0
                or pdh.PdhAddEnglishCounterW(query, cls._COMMITTED, None, ctypes.byref(committed)) != 0
            ):
                pdh.PdhCloseQuery(query)
                return None
            return cls(pdh, query, used, committed)
        except (OSError, AttributeError, ValueError):
            log.debug("gpu: Windows GPU memory counters unavailable", exc_info=True)
            return None

    def read(self) -> dict[str, dict[int, float]]:
        try:
            if self._pdh.PdhCollectQueryData(self._query) != 0:
                return {}
            return cap_by_committed(self._values(self._used), self._values(self._committed))
        except (OSError, ValueError):
            log.debug("gpu: reading Windows GPU memory counters failed", exc_info=True)
            return {}

    def _values(self, counter: Any) -> dict[str, dict[int, float]]:
        import ctypes  # noqa: PLC0415
        from ctypes import wintypes  # noqa: PLC0415

        class _Value(ctypes.Union):
            _fields_ = [  # noqa: RUF012 — ctypes layout
                ("longValue", ctypes.c_long), ("doubleValue", ctypes.c_double), ("largeValue", ctypes.c_longlong),
                ("AnsiStringValue", ctypes.c_char_p), ("WideStringValue", ctypes.c_wchar_p),
            ]

        class _CounterValue(ctypes.Structure):
            _fields_ = [("CStatus", wintypes.DWORD), ("value", _Value)]  # noqa: RUF012 — ctypes layout

        class _Item(ctypes.Structure):
            _fields_ = [("szName", ctypes.c_wchar_p), ("FmtValue", _CounterValue)]  # noqa: RUF012 — ctypes layout

        size, count = wintypes.DWORD(0), wintypes.DWORD(0)
        self._pdh.PdhGetFormattedCounterArrayW(counter, self._FMT_LARGE, ctypes.byref(size), ctypes.byref(count), None)
        if not size.value:
            return {}
        buf = (ctypes.c_byte * size.value)()
        if self._pdh.PdhGetFormattedCounterArrayW(counter, self._FMT_LARGE, ctypes.byref(size), ctypes.byref(count), buf) != 0:
            return {}
        items = ctypes.cast(buf, ctypes.POINTER(_Item))
        return parse_pdh_instances([(items[i].szName or "", float(items[i].FmtValue.value.largeValue)) for i in range(count.value)])

    def close(self) -> None:
        try:
            self._pdh.PdhCloseQuery(self._query)
        except (OSError, AttributeError):
            pass


def windows_process_names() -> dict[int, str]:
    """Every process's executable name, from one system snapshot. Opening a
    process to ask its name fails for protected ones, and the WSL virtual
    machine (``vmwp.exe``) is one: 12.9 GB of GPU memory on the owner's
    laptop with no name until it was read this way."""
    try:
        import ctypes  # noqa: PLC0415
        from ctypes import wintypes  # noqa: PLC0415

        class _Entry(ctypes.Structure):
            _fields_ = [  # noqa: RUF012 — ctypes layout (PROCESSENTRY32W)
                ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                ("szExeFile", ctypes.c_wchar * 260),
            ]

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        snap = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)  # TH32CS_SNAPPROCESS
        if not snap or snap == wintypes.HANDLE(-1).value:
            return {}
        names: dict[int, str] = {}
        try:
            entry = _Entry()
            entry.dwSize = ctypes.sizeof(_Entry)
            ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
            while ok:
                names[int(entry.th32ProcessID)] = entry.szExeFile
                ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
        finally:
            kernel32.CloseHandle(snap)
        return names
    except (OSError, AttributeError, ValueError):
        return {}


# ── Apple silicon ───────────────────────────────────────────────────────

_IOREG_UTIL = re.compile(r'"Device Utilization %"\s*=\s*(\d+)')  # arch:deterministic — ioreg's own key
_IOREG_MEM = re.compile(r'"In use system memory"\s*=\s*(\d+)')  # arch:deterministic — ioreg's own key
_IOREG_MODEL = re.compile(r'"model"\s*=\s*"([^"]+)"')  # arch:deterministic — ioreg's own key


def parse_ioreg(text: str) -> list[dict[str, Any]]:
    """One GPU per ``IOAccelerator`` entry that carries performance statistics."""
    gpus: list[dict[str, Any]] = []
    for block in re.split(r"\n(?=\+-o )", text):
        util = _IOREG_UTIL.search(block)
        if not util:
            continue
        mem = _IOREG_MEM.search(block)
        model = _IOREG_MODEL.search(block)
        gpus.append({
            "index": len(gpus),
            "name": model.group(1) if model else "Apple GPU",
            "vendor": "apple",
            "utilization_percent": float(util.group(1)),
            "memory_used_mb": round(int(mem.group(1)) / _MIB, 1) if mem else None,
            "memory_total_mb": None,
            "unified_memory": True,
            "temperature_c": None,
            "power_w": None,
            "processes": [],
        })
    return gpus


def _apple_gpus() -> list[dict[str, Any]]:
    from agntspace.infra.process_flags import no_window_kwargs  # noqa: PLC0415

    exe = shutil.which("ioreg") or ("/usr/sbin/ioreg" if os.path.exists("/usr/sbin/ioreg") else None)
    if not exe:
        return []
    try:
        done = subprocess.run(  # noqa: S603 — fixed argv, no shell
            [exe, "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"],
            capture_output=True, text=True, timeout=_IOREG_TIMEOUT_S, check=False, **no_window_kwargs(),
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return parse_ioreg(done.stdout) if done.returncode == 0 else []


# ── the one stored shape ────────────────────────────────────────────────


def _bounded(value: Any, *, lo: float, hi: float) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value != value:  # NaN
        return None
    return round(max(lo, min(hi, float(value))), 1)


def clean_gpus(raw: Any) -> list[dict[str, Any]]:
    """A heartbeat's GPU list in the ONE shape the server stores. Anything
    that is not a GPU record is dropped, so a malformed or hostile heartbeat
    cannot break the cards. A process said to hold more memory than its card
    has was not measured: its memory becomes ``None`` and it sorts last. An
    older version on another machine can still send such a figure."""
    if not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw[:MAX_GPUS]:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            continue
        total = _bounded(item.get("memory_total_mb"), lo=0, hi=1e7)
        procs: list[dict[str, Any]] = []
        for p in item.get("processes") or []:
            if not isinstance(p, dict):
                continue
            pid = p.get("pid")
            if isinstance(pid, bool) or not isinstance(pid, int) or pid < 0:
                continue
            pname = p.get("name")
            held = _bounded(p.get("memory_mb"), lo=0, hi=1e7)
            procs.append({
                "pid": pid,
                "name": pname.strip()[:80] if isinstance(pname, str) else "",
                "memory_mb": None if held is not None and total and held > total else held,
            })
            if len(procs) >= MAX_PROCESSES:
                break
        procs.sort(key=lambda p: p["memory_mb"] is None)
        index = item.get("index")
        vendor = item.get("vendor")
        out.append({
            "index": index if isinstance(index, int) and not isinstance(index, bool) else len(out),
            "name": name.strip()[:80],
            "vendor": vendor if vendor in ("nvidia", "apple") else "",
            "utilization_percent": _bounded(item.get("utilization_percent"), lo=0, hi=100),
            "memory_used_mb": _bounded(item.get("memory_used_mb"), lo=0, hi=1e7),
            "memory_total_mb": total,
            "unified_memory": item.get("unified_memory") is True,
            "temperature_c": _bounded(item.get("temperature_c"), lo=-50, hi=200),
            "power_w": _bounded(item.get("power_w"), lo=0, hi=5000),
            "processes": procs,
        })
    return out


def gpu_brief(gpus: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The compact form the agent's summary tools carry (Rule 25)."""
    return [
        {
            "name": g["name"],
            "utilization_percent": g["utilization_percent"],
            "memory_used_mb": g["memory_used_mb"],
            "memory_total_mb": g["memory_total_mb"],
            "processes": [{"name": p["name"] or f"pid {p['pid']}", "memory_mb": p["memory_mb"]} for p in g["processes"]],
        }
        for g in gpus
    ]
