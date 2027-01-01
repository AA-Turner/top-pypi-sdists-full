"""Stage 40 tests: chained Optional attr narrowing, next(iter(...)), RGB/RGBA color widen."""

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
def test_stage40_features_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional
import pygame

COL_GOLD = (228, 189, 76)

class Boss:
    state: str

    def __init__(self, state: str) -> None:
        self.state = state

class Level:
    boss: Optional[Boss]

    def __init__(self, boss: Optional[Boss]) -> None:
        self.boss = boss

class Game:
    level: Optional[Level]

    def __init__(self, level: Optional[Level]) -> None:
        self.level = level

    def boss_falling(self) -> bool:
        if self.level is not None:
            if self.level.boss and self.level.boss.state == "falling":
                return True
        return False

def draw_btn(surf: pygame.Surface, style: str, hovered: bool) -> int:
    if style == "primary":
        bg = COL_GOLD
    else:
        bg = (42, 108, 84, 210) if hovered else (22, 68, 52, 185)
    pygame.draw.rect(surf, bg, pygame.Rect(0, 0, 10, 10))
    return surf.get_width()

def main() -> None:
    g1 = Game(Level(Boss("falling")))
    g2 = Game(Level(None))
    print("boss", g1.boss_falling(), g2.boss_falling())

    s: set[str] = {"hearts"}
    print("nxti", next(iter(s)))
    empty: list[int] = []
    print("nxtdef", next(iter(empty), 99))
    caught = False
    try:
        _ = next(iter(empty))
    except Exception:
        caught = True
    print("nxtstop", caught)

    surf = pygame.Surface((20, 20), pygame.SRCALPHA)
    print("btn", draw_btn(surf, "primary", False), draw_btn(surf, "glass", True))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s40_win64", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "boss True False",
        "nxti hearts",
        "nxtdef 99",
        "nxtstop True",
        "btn 20 20",
    ]


def test_stage40_next_iter_strict_linux64() -> None:
    src = """
def first_key(s: set[str]) -> str:
    return next(iter(s))

def main() -> None:
    xs: set[str] = {"ok"}
    print(first_key(xs))
"""
    _, emit_res = compile_to_asm(
        src, filename="s40_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "first_key" in emit_res.asm
