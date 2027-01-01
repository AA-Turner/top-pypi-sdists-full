"""Stage 53 tests: round(x, ndigits), Optional tuple covariance, comp if-narrowing."""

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
def test_stage53_strict_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional

class Card:
    def __init__(self, rank: int) -> None:
        self.rank = rank

def main() -> None:
    print(f"{round(12.34, 1):.1f}")
    print(f"{round(12.36, 1):.1f}")
    print(f"{round(-12.36, 1):.1f}")
    print(f"{round(12.6, 0):.1f}")
    print(round(7, 2))

    last_key: tuple[tuple[int, int] | None, tuple[int, int] | None] = (None, None)
    cur_key: tuple[tuple[int, int], tuple[int, int]] = ((1, 2), (3, 4))
    changed = cur_key != last_key
    last_key = cur_key
    same = cur_key == last_key
    print(changed, same)

    table: list[tuple[Card, Optional[Card]]] = [(Card(6), None), (Card(9), Card(12))]
    ranks = {a.rank for a, _ in table} | {d.rank for _, d in table if d}
    print(len(ranks), 12 in ranks, 9 in ranks)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s53_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "12.3",
        "12.4",
        "-12.4",
        "13.0",
        "7",
        "True True",
        "3 True True",
    ]


def test_stage53_linux64_asm() -> None:
    src = """
from typing import Optional

class C:
    def __init__(self, r: int) -> None:
        self.r = r

def main() -> None:
    x = round(3.1415, 2)
    k: tuple[Optional[tuple[int, int]], Optional[tuple[int, int]]] = (None, None)
    k = ((0, 0), (1, 1))
    rows: list[tuple[C, Optional[C]]] = [(C(1), None), (C(2), C(3))]
    rs = {d.r for _, d in rows if d}
    print(x, len(rs), k == ((0, 0), (1, 1)))
"""
    _, emit_res = compile_to_asm(
        src, filename="s53_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "rnd_neg" in emit_res.asm
