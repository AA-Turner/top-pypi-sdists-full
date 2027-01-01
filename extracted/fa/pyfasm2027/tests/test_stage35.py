"""Stage 35 tests: for-loop over array.array, fresh `_` discards, disjoint block locals."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_win64(tmp_path: Path, name: str, src: str, *, compat: bool = False) -> Path:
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
        compat=compat,
    )
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage35_array_for_discards_and_disjoint_locals_win64(tmp_path: Path) -> None:
    src = """
import array

def pack_stereo(mono: array.array) -> int:
    out = array.array("h")
    for sample in mono:
        out.append(sample)
        out.append(sample)
    return len(out)

def count_specs() -> int:
    specs: list[tuple[int, str, float]] = [(4, "a", 1.5), (3, "b", 2.0)]
    total = 0
    for idx, (sz, _, _) in enumerate(specs):
        total += sz + idx
    return total

def disjoint_demo(flag: bool) -> float:
    if flag:
        pts = [(1, 2), (3, 4)]
        return float(pts[0][0] + pts[1][1])
    else:
        pts = [(1.5, 2.5)]
        return pts[0][0] + pts[0][1]

def disjoint_if_then_for(flag: bool) -> float:
    acc = 0.0
    if flag:
        for i in range(2):
            px = i * 3
            acc += float(px)
    for j in range(2):
        px = j + 0.5
        acc += px
    return acc

def main() -> None:
    buf = array.array("h", [10, 20, 30])
    print("arr", pack_stereo(buf))
    print("disc", count_specs())
    print("br", disjoint_demo(True), disjoint_demo(False))
    print("sq", disjoint_if_then_for(True))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s35_win64", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "arr 6",
        "disc 8",
        "br 5.0 4.0",
        "sq 5.0",
    ]


def test_stage35_array_for_strict_linux64() -> None:
    src = """
import array

def sum_arr(a: array.array) -> int:
    s: int = 0
    for x in a:
        s += x
    return s

def main() -> None:
    buf: array.array = array.array("h", [1, 2, 3])
    print(sum_arr(buf))
"""
    _, emit_res = compile_to_asm(
        src, filename="s35_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "sum_arr" in emit_res.asm
