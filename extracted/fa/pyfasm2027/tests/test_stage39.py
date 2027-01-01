"""Stage 39 tests: Enum iteration in --compat, SysFont(None), non-None attr narrowing."""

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
def test_stage39_features_win64(tmp_path: Path) -> None:
    src = """
from enum import Enum
from typing import Optional
import pygame

class Suit(Enum):
    SPADES = "S"
    HEARTS = "H"
    CLUBS = "C"
    DIAMONDS = "D"

class LevelData:
    spawn_x: int

    def __init__(self, spawn_x: int) -> None:
        self.spawn_x = spawn_x

class Game:
    level: Optional[LevelData]

    def __init__(self) -> None:
        self.level = None

    def load(self, x: int) -> int:
        self.level = LevelData(x)
        return self.level.spawn_x

def main() -> None:
    deck = [s + str(r) for s in Suit for r in range(6, 8)]
    counts: dict[Suit, int] = {s: 0 for s in Suit}
    for s in Suit:
        counts[s] += 1
    print("deck", len(deck), deck[0], deck[3])
    print("cnt", len(Suit), counts[Suit.HEARTS], len(list(Suit)))

    g = Game()
    print("lvl", g.load(42))

    f = pygame.font.SysFont(None, 16, bold=True)
    print("font", f.get_height() > 0)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s39_win64", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "deck 8 S6 H7",
        "cnt 4 1 4",
        "lvl 42",
        "font True",
    ]


def test_stage39_attr_narrow_linux64() -> None:
    src = """
from typing import Optional

class Box:
    val: int

    def __init__(self, val: int) -> None:
        self.val = val

class Holder:
    box: Optional[Box]

    def __init__(self) -> None:
        self.box = None

    def set_and_get(self, x: int) -> int:
        self.box = Box(x)
        return self.box.val

def main() -> None:
    print(Holder().set_and_get(9))
"""
    _, emit_res = compile_to_asm(
        src, filename="s39_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "Holder__set_and_get" in emit_res.asm
