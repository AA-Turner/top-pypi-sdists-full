"""Stage 55 tests: Random.randrange, gfxdraw RGBA polygons, disjoint for-loop locals."""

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
def test_stage55_strict_win64(tmp_path: Path) -> None:
    src = """
import random
import pygame
from pygame import gfxdraw

def main() -> None:
    rng = random.Random(123)
    a = rng.randrange(10)
    b = rng.randrange(10, 20, 2)
    c = rng.randrange(20, 10, -3)
    print(0 <= a < 10, 10 <= b < 20 and b % 2 == 0, 10 < c <= 20)

    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    pts = [(4, 4), (24, 12), (8, 28)]
    gfxdraw.aapolygon(surf, pts, (255, 80, 60, 220))
    gfxdraw.filled_polygon(surf, pts, (255, 80, 60, 150))
    gfxdraw.filled_polygon(surf, pts, (255, 255, 255))
    print(surf.get_width())

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s55_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "True True True",
        "32",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage55_disjoint_for_locals_compat_win64(tmp_path: Path) -> None:
    src = """
def main() -> None:
    s_i = 0
    for r in range(2):
        for c in range(2):
            if (r + c) % 2 == 0:
                cx, cy = r, c
                s_i += cx + cy
    s_f = 0.0
    for r in range(2):
        for c in range(2):
            cx, cy = r + 0.5, c + 0.5
            s_f += cx + cy
    print(s_i, f"{s_f:.1f}")

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s55_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2 8.0"


def test_stage55_linux64_asm() -> None:
    src = """
import random

def main() -> None:
    r = random.Random(7)
    print(r.randrange(5, 25, 5))
"""
    _, emit_res = compile_to_asm(
        src, filename="s55_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "randrange" in emit_res.asm
