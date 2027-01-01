"""Stage 32 tests: array.array annotation, --compat nonlocal cells, and `a, *_ = expr` unpack."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError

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
def test_array_ann_nonlocal_cells_and_starred_discard_win64(tmp_path: Path) -> None:
    src = """
import array

def arr_len(buf: array.array) -> int:
    return len(buf)

def metrics() -> tuple[int, int, str]:
    return (10, 20, "ok")

def count_steps(n: int) -> tuple[int, float]:
    calls: int = 0
    best: float = 999.0

    def rec(i: int) -> None:
        nonlocal calls, best
        if i >= n:
            return
        calls += 1
        cur: float = float(n - i) * 1.5
        if cur < best:
            best = cur
        rec(i + 1)

    rec(0)
    return (calls, best)

def main() -> None:
    buf: array.array = array.array("h", [1, 2, 3])
    first, *_ = metrics()
    calls, best = count_steps(4)
    print("arr", arr_len(buf))
    print("su", first)
    print("nl", calls, best)

if __name__ == "__main__":
    main()
"""
    with pytest.raises(UnsupportedFeatureError, match="Nonlocal"):
        compile_to_asm(src, filename="nl_strict.py", compat=False)
    exe = _build_win64(tmp_path, "s32_core", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "arr 3"
    assert lines[1] == "su 10"
    assert lines[2] == "nl 4 1.5"


def test_stage32_array_ann_strict_and_linux64() -> None:
    src = """
import array

def arr_len(buf: array.array) -> int:
    return len(buf)

def main() -> None:
    b: array.array = array.array("h", [7, 8])
    print(arr_len(b))
"""
    _, emit_res = compile_to_asm(
        src, filename="s32_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "mod_array__Array" in emit_res.asm
