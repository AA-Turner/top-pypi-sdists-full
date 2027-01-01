"""Stage 68 tests: `compat_infer` preserves argument type through `copy.deepcopy`."""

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
def test_stage68_compat_deepcopy_history_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional
import copy

class Card:
    def __init__(self, rank: int) -> None:
        self.rank = rank

class Game:
    def __init__(self) -> None:
        self.freecells: list[Optional[Card]] = [None] * 2
        self.tableau = [[] for _ in range(2)]
        self.history = []
        self.moves = 0
        self.tableau[0].append(Card(5))

    def save_state(self):
        state = (
            copy.deepcopy(self.freecells),
            copy.deepcopy(self.tableau),
            self.moves,
        )
        self.history.append(state)

    def step(self):
        self.save_state()
        c = self.tableau[0].pop()
        self.freecells[0] = c
        self.moves += 1

    def undo(self):
        self.freecells, self.tableau, self.moves = self.history.pop()

def main() -> None:
    g = Game()
    g.step()
    print(len(g.tableau[0]), g.freecells[0] is not None, g.moves)
    g.undo()
    print(len(g.tableau[0]), g.freecells[0] is None, g.moves)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s68_deepcopy", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "0 True 1",
        "1 True 0",
    ]


def test_stage68_compat_deepcopy_linux64_asm() -> None:
    src = """
from typing import Optional
import copy

def main() -> None:
    xs = [1, 2, 3]
    hist = []
    hist.append(copy.deepcopy(xs))
    xs.append(4)
    print(len(hist[0]), len(xs))
"""
    _, emit_res = compile_to_asm(
        src, filename="s68_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "format ELF64" in emit_res.asm
