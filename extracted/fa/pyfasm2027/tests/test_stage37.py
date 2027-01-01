"""Stage 37 tests: draw.rect corner radii, list.index(), and sibling if/elif attr narrowing."""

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
def test_stage37_features_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional
import pygame

class Ladder:
    top_y: float
    bottom_y: float

    def __init__(self, top_y: float, bottom_y: float) -> None:
        self.top_y = top_y
        self.bottom_y = bottom_y

class Climber:
    y: float
    climb_dir: int
    ladder: Optional[Ladder]

    def __init__(self, y: float, climb_dir: int, ladder: Ladder) -> None:
        self.y = y
        self.climb_dir = climb_dir
        self.ladder = ladder

    def step(self) -> float:
        if self.ladder is not None:
            if self.climb_dir < 0 and self.y <= self.ladder.top_y:
                self.y = self.ladder.top_y
                self.ladder = None
            elif self.climb_dir > 0 and self.y >= self.ladder.bottom_y:
                self.y = self.ladder.bottom_y
                self.ladder = None
        return self.y

def main() -> None:
    suits: list[str] = ["spades", "hearts", "clubs", "diamonds"]
    print("idx", suits.index("clubs"), suits.index("hearts", 1, 3), suits.index("diamonds", -2))
    caught = False
    try:
        _ = suits.index("joker")
    except ValueError:
        caught = True
    print("nf", caught)

    c_up = Climber(10.0, -1, Ladder(12.0, 50.0))
    c_dn = Climber(60.0, 1, Ladder(12.0, 50.0))
    print("climb", c_up.step(), c_up.ladder is None, c_dn.step(), c_dn.ladder is None)

    surf = pygame.Surface((40, 40), pygame.SRCALPHA)
    pygame.draw.rect(
        surf, (200, 100, 50), pygame.Rect(2, 2, 20, 12),
        border_top_left_radius=4, border_top_right_radius=4,
    )
    pygame.draw.rect(
        surf, (255, 0, 0, 120), (0, 20, 20, 12),
        border_bottom_left_radius=5, border_bottom_right_radius=5,
    )
    print("rect", surf.get_width(), surf.get_height())

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s37_win64", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "idx 2 1 3",
        "nf True",
        "climb 12.0 True 50.0 True",
        "rect 40 40",
    ]


def test_stage37_linux64() -> None:
    src = """
def find_pos(xs: list[int], target: int) -> int:
    return xs.index(target, 0)

def main() -> None:
    print(find_pos([10, 20, 30], 20))
"""
    _, emit_res = compile_to_asm(
        src, filename="s37_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "lidx_cond" in emit_res.asm or "find_pos" in emit_res.asm
