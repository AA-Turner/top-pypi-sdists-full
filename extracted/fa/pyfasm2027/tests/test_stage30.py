"""Stage 30 tests: platform, gfxdraw polygons/ellipses, and if/else loop target alpha-renaming."""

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
def test_platform_gfxdraw_and_branch_for_shadow_win64(tmp_path: Path) -> None:
    src = """
import platform
import pygame
from pygame import gfxdraw

def branch_demo(flag: bool) -> float:
    if flag:
        acc: int = 0
        for step in range(1, 4):
            acc += step
        return float(acc)
    else:
        step = 2.5
        return step * 2.0

def main() -> None:
    print("plat", platform.system(), platform.machine())
    s: pygame.Surface = pygame.Surface(32, 32)
    pts: list[tuple[int, int]] = [(4, 4), (24, 4), (14, 24)]
    gfxdraw.aapolygon(s, pts, (255, 0, 0))
    gfxdraw.filled_polygon(s, pts, (0, 255, 0))
    gfxdraw.filled_ellipse(s, 16, 16, 4, 3, (0, 0, 255))
    gfxdraw.aaellipse(s, 16, 16, 8, 6, (255, 255, 0))
    gfxdraw.aaline(s, 0, 0, 10, 10, (255, 255, 255))
    print("pix", s.get_at(14, 10)[1], s.get_at(16, 16)[2])
    print("br", branch_demo(True), branch_demo(False))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s30_core", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "plat Windows AMD64"
    assert lines[1] == "pix 255 255"
    assert lines[2] == "br 6.0 5.0" or lines[2] == "br 6 5"


def test_stage30_linux64_cross_compile() -> None:
    src = """
import platform
import pygame
from pygame import gfxdraw

def main() -> None:
    s: pygame.Surface = pygame.Surface(16, 16)
    gfxdraw.filled_polygon(s, [(0, 0), (10, 0), (5, 10)], (0, 255, 0))
    print(platform.system(), platform.machine())
"""
    _, emit_res = compile_to_asm(
        src, filename="s30_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "x86_64" in emit_res.asm or "Linux" in emit_res.asm
