"""Stage 57 tests: Optional[T] in list[T] narrowing & dynamic homogeneous TypedDict keys."""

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
def test_stage57_strict_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional

class Card:
    def __init__(self, rank: int) -> None:
        self.rank = rank

class Table:
    def __init__(self, c1: Card, c2: Card) -> None:
        self.hand: list[Card] = [c1, c2]
        self.hovered: Optional[Card] = c2

    def hovered_rank(self) -> int:
        if self.hovered in self.hand:
            return self.hovered.rank
        return -1

def main() -> None:
    c1 = Card(7)
    c2 = Card(11)
    c3 = Card(99)
    t = Table(c1, c2)
    print(t.hovered_rank())
    t.hovered = c3
    print(t.hovered_rank())
    t.hovered = None
    print(t.hovered_rank())

    themes = {
        "dark": {
            "overlay": (0, 0, 0, 128),
            "num_1": (10, 20, 30),
            "num_2": (40, 50, 60),
        },
        "light": {
            "overlay": (255, 255, 255, 128),
            "num_1": (1, 2, 3),
            "num_2": (4, 5, 6),
        },
    }
    theme = themes["dark"]
    n = 2
    print(theme[f"num_{n}"])
    try:
        print(theme[f"num_{9}"])
    except KeyError:
        print("missing_td")

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s57_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "11",
        "-1",
        "-1",
        "(40, 50, 60)",
        "missing_td",
    ]


def test_stage57_linux64_asm() -> None:
    src = """
def main() -> None:
    ts = {
        "d": {"overlay": (0, 0, 0, 200), "c_1": (1, 2, 3), "c_2": (4, 5, 6)},
        "l": {"overlay": (255, 255, 255, 200), "c_1": (7, 8, 9), "c_2": (10, 11, 12)},
    }
    t = ts["d"]
    i = 1
    print(t[f"c_{i}"])
"""
    _, emit_res = compile_to_asm(
        src, filename="s57_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "tdk_hit" in emit_res.asm
