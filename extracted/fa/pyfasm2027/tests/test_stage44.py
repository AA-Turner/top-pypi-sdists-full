"""Stage 44 tests: Font.get_linesize(), Enum __init__ fields .value/.name, RGBA color params."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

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


def test_rgb_to_rgba_rejected_in_strict_mode() -> None:
    src = """
def take(c: tuple[int, int, int, int]) -> int:
    return c[3]

def main() -> None:
    print(take((1, 2, 3)))
"""
    with pytest.raises(CompileTypeError, match="Expected 'tuple\\[int, int, int, int\\]'"):
        compile_to_asm(src, filename="strict_rgba.py", compat=False)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage44_features_win64(tmp_path: Path) -> None:
    src = """
from enum import Enum
from typing import Optional, Tuple
import pygame

class Difficulty(Enum):
    EASY = "Novice"
    MASTER = "Master"

class App:
    def __init__(self) -> None:
        self.difficulty: Difficulty = Difficulty.MASTER

    def title(self) -> str:
        return f"AI ({self.difficulty.value}) [{self.difficulty.name}]"

def draw_badge(surf: pygame.Surface, color: Optional[Tuple[int, ...]] = None) -> int:
    if color is None:
        color = (200, 100, 50)
    pygame.draw.circle(surf, color, (10, 10), 6)
    return surf.get_width()

def main() -> None:
    f = pygame.font.Font("Arial", 16)
    print("ls", f.get_linesize() >= f.get_height())
    print("app", App().title())
    surf = pygame.Surface((24, 24), pygame.SRCALPHA)
    print("d1", draw_badge(surf, None))
    print("d2", draw_badge(surf, (10, 20, 30)))
    print("d3", draw_badge(surf, (10, 20, 30, 120)))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s44_win64", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "ls True",
        "app AI (Master) [MASTER]",
        "d1 24",
        "d2 24",
        "d3 24",
    ]


def test_stage44_linesize_strict_win64_asm() -> None:
    src = """
import pygame

def main() -> None:
    f = pygame.font.Font("Arial", 14)
    print(f.get_linesize())
"""
    _, emit_res = compile_to_asm(
        src, filename="s44_w64.py", target="win64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "get_linesize" in emit_res.asm
