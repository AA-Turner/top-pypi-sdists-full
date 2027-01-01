"""Stage 75 tests: `pygame.draw.lines` accepts float `(x, y)` points via coercion."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage75_draw_lines_float_points_win64(tmp_path: Path) -> None:
    src = """
import pygame
import pygame.draw

def main() -> None:
    surf = pygame.Surface((32, 32))
    surf.fill((0, 0, 0))
    pts: list[tuple[float, float]] = [(2.9, 2.2), (10.7, 2.8), (10.4, 10.9)]
    pygame.draw.lines(surf, (200, 100, 50), False, pts, 1)
    pygame.draw.lines(surf, (20, 220, 40), True, [(20.2, 20.1), (26.8, 20.4), (26.2, 26.7)], 2)
    c1 = surf.get_at(5, 2)
    c2 = surf.get_at(23, 23)
    print(c1[0], c1[1], c1[2])
    print(c2[0], c2[1], c2[2])

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s75_lines.py"
    exe_path = tmp_path / "s75_lines.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "200 100 50",
        "20 220 40",
    ]


def test_stage75_draw_lines_float_points_linux64_asm() -> None:
    src = """
import pygame
import pygame.draw

def main() -> None:
    surf = pygame.Surface((16, 16))
    pts: list[tuple[float, float]] = [(1.5, 2.5), (8.2, 9.8)]
    pygame.draw.lines(surf, (10, 20, 30), False, pts, 1)
    print(surf.get_width())
"""
    _, emit_res = compile_to_asm(
        src, filename="s75_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm
