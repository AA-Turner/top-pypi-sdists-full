"""Stage 56 tests: builtin id(obj), Optional[T] covariant coercion (incl. RGB->RGBA)."""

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
def test_stage56_strict_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional

class Card:
    def __init__(self, rank: int) -> None:
        self.rank = rank

def take_opt_float(x: Optional[float]) -> float:
    return -1.0 if x is None else x

def main() -> None:
    c1 = Card(6)
    c2 = Card(6)
    c3 = c1
    print(id(c1) == id(c3), id(c1) != id(c2))
    flag = True
    chosen = set(id(c) for c in [c1]) if flag else set()
    print(id(c1) in chosen, id(c2) in chosen)
    empty = set(id(c) for c in [c1]) if not flag else set()
    print(len(empty))

    oi: Optional[int] = 7
    on: Optional[int] = None
    print(f"{take_opt_float(oi):.1f}", f"{take_opt_float(on):.1f}")

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s56_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "True True",
        "True False",
        "0",
        "7.0 -1.0",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage56_opt_rgb_to_rgba_compat_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional, Tuple
import pygame

def draw_dot(surf: pygame.Surface, core: Optional[Tuple[int, ...]] = None) -> int:
    if core is not None:
        pygame.draw.circle(surf, core, (8, 8), 4)
        return 1
    return 0

def main() -> None:
    surf = pygame.Surface((16, 16), pygame.SRCALPHA)
    flag = True
    c1: Optional[Tuple[int, int, int]] = (255, 0, 0) if flag else None
    c2: Optional[Tuple[int, int, int]] = (255, 0, 0) if not flag else None
    print(draw_dot(surf, c1), draw_dot(surf, c2))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s56_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 0"


def test_stage56_linux64_asm() -> None:
    src = """
from typing import Optional

class Item:
    def __init__(self, v: int) -> None:
        self.v = v

def f(x: Optional[float]) -> float:
    return 0.0 if x is None else x

def main() -> None:
    a = Item(1)
    oi: Optional[int] = 5
    print(id(a) != 0, f(oi))
"""
    _, emit_res = compile_to_asm(
        src, filename="s56_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "opt_c_some" in emit_res.asm
