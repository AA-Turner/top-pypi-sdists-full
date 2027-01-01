"""Stage 54 tests: tuple setcomp, gfxdraw RGBA circles, nonlocal cell None-guard unboxing."""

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
def test_stage54_strict_win64(tmp_path: Path) -> None:
    src = """
import pygame
from pygame import gfxdraw

def main() -> None:
    anims: list[tuple[int, int, float]] = [(1, 2, 0.5), (1, 2, 0.9), (3, 4, 0.2)]
    coords = {(r, c) for r, c, _ in anims}
    print(len(coords), (1, 2) in coords, (3, 4) in coords)

    surf = pygame.Surface((24, 24), pygame.SRCALPHA)
    gfxdraw.aacircle(surf, 12, 12, 6, (255, 100, 50, 200))
    gfxdraw.filled_circle(surf, 12, 12, 4, (50, 200, 100, 180))
    gfxdraw.aacircle(surf, 12, 12, 8, (255, 255, 255))
    print(surf.get_width())

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s54_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "2 True True",
        "24",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage54_nonlocal_opt_guard_compat_win64(tmp_path: Path) -> None:
    src = """
from typing import List, Optional

def pick_best(nums: List[int]) -> Optional[int]:
    best: Optional[List[int]] = None

    def visit(i: int) -> None:
        nonlocal best
        if i >= len(nums):
            return
        cur = best
        if cur is None or nums[i] > cur[0]:
            best = [nums[i], i]
        visit(i + 1)

    visit(0)
    if best is None:
        return None
    return best[0] * 10 + len(best)

def main() -> None:
    print(pick_best([2, 9, 4]))
    print(pick_best([]) is None)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s54_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "92",
        "True",
    ]


def test_stage54_linux64_asm() -> None:
    src = """
def main() -> None:
    rows: list[tuple[int, int, int]] = [(0, 1, 5), (2, 3, 6)]
    s = {(a, b) for a, b, _ in rows}
    print(len(s), (0, 1) in s)
"""
    _, emit_res = compile_to_asm(
        src, filename="s54_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "tuple_hash" in emit_res.asm or "Dict" in emit_res.asm or "main_lci_body" in emit_res.asm
