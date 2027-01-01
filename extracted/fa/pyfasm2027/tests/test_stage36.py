"""Stage 36 tests: Array.__setitem__, Optional numeric truthiness, list widening, int() float."""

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
def test_stage36_features_win64(tmp_path: Path) -> None:
    src = """
import array
from typing import Optional

class Selector:
    selected: Optional[int]

    def __init__(self, v: Optional[int]) -> None:
        self.selected = v

    def check(self, counts: dict[int, int]) -> bool:
        return bool(self.selected and counts.get(self.selected, 0) > 0)

def add_score(points: int) -> int:
    return points

def score_calc(base: int, b2b: bool) -> int:
    points = base * 2
    if b2b:
        points = int(points * 1.5)
    return add_score(points)

def main() -> None:
    buf = array.array("h", [0] * 3)
    buf[0] = 11
    buf[1] = 22
    buf[2] = -7
    print("arr", buf[0], buf[1], buf[2])

    counts: dict[int, int] = {2: 3, 4: 0}
    print("opt", Selector(None).check(counts), Selector(0).check(counts), Selector(2).check(counts))

    flicker: float = 2.5
    pts = [(10, 20), (15, 20 - flicker), (20, 20)]
    print("pts", pts[0][1], pts[1][1])

    nums = [1, 2.5, 3]
    print("nums", nums[0], nums[1], nums[2])

    print("score", score_calc(100, False), score_calc(100, True))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s36_win64", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "arr 11 22 -7",
        "opt False False True",
        "pts 20.0 17.5",
        "nums 1.0 2.5 3.0",
        "score 200 300",
    ]


def test_stage36_array_setitem_and_list_widen_strict_linux64() -> None:
    src = """
import array

def main() -> None:
    buf: array.array = array.array("h", [0, 0])
    buf[1] = 42
    pts = [(1, 2), (1, 2.5)]
    print(buf[1], pts[0][1], pts[1][1])
"""
    _, emit_res = compile_to_asm(
        src, filename="s36_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "mod_array__Array____setitem__" in emit_res.asm
