"""Stage 42 tests: Event(type) defaults, Enum .value/.name, and loop-bound Enum @property."""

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
def test_stage42_features_win64(tmp_path: Path) -> None:
    src = """
from enum import Enum
import pygame

class Suit(Enum):
    SPADES = 0
    HEARTS = 1

    @property
    def is_red(self) -> bool:
        return self == Suit.HEARTS

class Difficulty(Enum):
    EASY = "Novice"
    HARD = "Master"

SUIT_ORDER = [Suit.SPADES, Suit.HEARTS]

def main() -> None:
    ev = pygame.event.Event(pygame.QUIT)
    print("ev", ev.type == pygame.QUIT, ev.key, ev.x, ev.y, ev.button)

    reds = 0
    for suit in SUIT_ORDER:
        if suit.is_red:
            reds += 1
    print("reds", reds)

    labels = ""
    for i, d in enumerate((Difficulty.EASY, Difficulty.HARD)):
        labels += f"{i}:{d.name}={d.value}|"
    print("diff", labels)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s42_win64", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "ev True 0 0 0 0",
        "reds 1",
        "diff 0:EASY=Novice|1:HARD=Master|",
    ]


def test_stage42_event_default_strict_linux64() -> None:
    src = """
import pygame

def main() -> None:
    ev = pygame.event.Event(pygame.QUIT)
    print(ev.type)
"""
    _, emit_res = compile_to_asm(
        src, filename="s42_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "mod_pygame___core__Event" in emit_res.asm
