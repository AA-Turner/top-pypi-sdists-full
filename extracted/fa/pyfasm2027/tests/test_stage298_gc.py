"""Stage 298 tests verifying Bug #2 fixes:
- Pure-FASM conservative mark-and-sweep GC (Win64 & Linux64 parity).
- Automatic collection under allocation storm (strings, lists, dicts, tuples,
  objects, cycles, bytes) with bounded memory.
- Global roots, dict-only-referenced live objects, and DictBox pTable freeing.
- `gc.collect()`, `gc.enable()`, `gc.disable()`, `gc.isenabled()`.
"""

from __future__ import annotations

import ctypes
import os
import subprocess
from pathlib import Path
from typing import Any, cast

import pytest

from pyfasmc.compiler import build_file

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()
HAS_LINUX64_FASM = HAS_WIN64_FASM or (SDK_DIR / "bin" / "fasm").is_file()


def _build_win64(tmp_path: Path, name: str, src: str) -> Path:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    return res.assemble_result.output_path


def _run_with_peak_pf_mb(exe: Path) -> tuple[int, str, str, float]:
    class _PMC(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong),
            ("PageFaultCount", ctypes.c_ulong),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    proc = subprocess.Popen(
        [str(exe)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    pmc = _PMC()
    pmc.cb = ctypes.sizeof(pmc)
    peak_pf = 0
    psapi = ctypes.windll.psapi
    handle = int(cast(Any, proc)._handle)
    while proc.poll() is None:
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
            peak_pf = max(peak_pf, pmc.PeakPagefileUsage)
    if psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
        peak_pf = max(peak_pf, pmc.PeakPagefileUsage)
    out, err = proc.communicate(timeout=60)
    return proc.returncode, out, err, peak_pf / (1024 * 1024)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage298_gc_storm_cycles_and_live_roots_win64(tmp_path: Path) -> None:
    src = """
import gc


class Node:
    val: int
    label: str
    nxt: Node | None

    def __init__(self, val: int, label: str) -> None:
        self.val = val
        self.label = label
        self.nxt = None


G_MAP: dict[str, Node] = {}


def make_garbage(i: int) -> None:
    s: str = "payload_" + str(i) + "_" + ("x" * 256)
    xs: list[int] = [i, i + 1, i + 2, i + 3, i + 4, i + 5, i + 6, i + 7]
    for j in range(20):
        xs.append(i + j)
    d: dict[str, int] = {"a": i, "b": len(s), "c": xs[0]}
    _t: tuple[int, str, int] = (i, s, d["a"])
    _b: bytes = s.encode("utf-8")
    n1: Node = Node(i, s)
    n2: Node = Node(i + 1, "cycle")
    n1.nxt = n2
    n2.nxt = n1


def main() -> int:
    # Keep live objects reachable only via global dict
    for k in range(20):
        nd: Node = Node(1000 + k, "keep_" + str(k))
        G_MAP["k" + str(k)] = nd
    keep_list: list[str] = ["anchor_" + str(i) for i in range(50)]

    # 50,000-iteration allocation storm (~30+ MB garbage if leaked)
    for i in range(50000):
        make_garbage(i)

    freed: int = gc.collect()
    assert freed >= 0
    assert gc.isenabled()

    # Verify live structures survived uncorrupted
    assert len(keep_list) == 50 and keep_list[0] == "anchor_0" and keep_list[49] == "anchor_49"
    assert len(G_MAP) == 20
    n0: Node = G_MAP["k0"]
    n19: Node = G_MAP["k19"]
    assert n0.val == 1000 and n0.label == "keep_0"
    assert n19.val == 1019 and n19.label == "keep_19"
    print("STORM_OK", freed, n0.val, n19.val)
    return 0


main()
"""
    exe = _build_win64(tmp_path, "s298_storm", src)
    rc, out, err, peak_pf = _run_with_peak_pf_mb(exe)
    assert rc == 0, f"rc={rc} out={out} err={err}"
    assert out.strip().startswith("STORM_OK "), out
    assert peak_pf < 45.0, f"Expected bounded GC peak PF < 45 MB, got {peak_pf:.2f} MB"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage298_gc_api_and_dict_table_reclamation_win64(tmp_path: Path) -> None:
    src = """
import gc


def alloc_big_dict(seed: int) -> int:
    d: dict[int, int] = {}
    for k in range(500):
        d[k + seed] = k * 3
    return len(d)


def main() -> int:
    assert gc.isenabled()
    gc.disable()
    assert not gc.isenabled()
    total: int = 0
    for i in range(200):
        total += alloc_big_dict(i * 1000)
    freed_manual: int = gc.collect()
    assert freed_manual > 0
    gc.enable()
    assert gc.isenabled()
    # Continue creating & discarding 1,800 more 500-entry dicts (~50+ MB of VirtualAlloc tables)
    for i in range(200, 2000):
        total += alloc_big_dict(i * 1000)
    freed_final: int = gc.collect()
    print("DICT_GC_OK", total, freed_manual > 0, freed_final >= 0)
    return 0


main()
"""
    exe = _build_win64(tmp_path, "s298_dict_gc", src)
    rc, out, err, peak_pf = _run_with_peak_pf_mb(exe)
    assert rc == 0, f"rc={rc} out={out} err={err}"
    assert out.strip() == f"DICT_GC_OK {2000 * 500} True True", out
    assert peak_pf < 35.0, f"Expected dict table reclamation peak PF < 35 MB, got {peak_pf:.2f} MB"


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="FASM not available")
def test_stage298_linux64_gc_cross_asm(tmp_path: Path) -> None:
    src = """
import gc


def main() -> int:
    s: str = "hello" * 10
    xs: list[int] = [1, 2, 3]
    xs.append(4)
    d: dict[str, int] = {"a": len(s) + xs[3]}
    freed: int = gc.collect()
    return d["a"] + (0 if freed >= 0 else 1)


main()
"""
    py_path = tmp_path / "s298_l64.py"
    elf_path = tmp_path / "s298_l64"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        elf_path,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    asm = res.emit_result.asm
    for sym in (
        "_rt_gc_collect",
        "_rt_alloc_atomic",
        "_rt_alloc_dict",
        "_rt_str_alloc",
        "_rt_realloc",
        "_rt_free",
        "_rt_l64_freelist",
    ):
        assert sym in asm, f"Missing {sym} in linux64 GC asm"
    assert res.assemble_result.output_path.read_bytes()[:4] == b"\x7fELF"
