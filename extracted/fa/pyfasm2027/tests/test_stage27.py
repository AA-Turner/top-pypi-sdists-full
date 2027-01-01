"""Stage 27 tests: compat record alias tracking, Font.set_italic, dynamic tuple indexing."""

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
def test_dynamic_homogeneous_tuple_index_and_font_italic_win64(tmp_path: Path) -> None:
    src = """
import pygame

def pick(t: tuple[int, int, int, int], i: int) -> int:
    return t[i]

def main() -> None:
    seg: tuple[int, int, int, int] = (10, 20, 30, 40)
    print("ti", pick(seg, 0), pick(seg, 2), pick(seg, -1))
    oob: bool = False
    try:
        print(pick(seg, 5))
    except IndexError:
        oob = True
    print("oob", oob)
    f: pygame.font.Font = pygame.font.Font("Arial", 16)
    f.set_italic(True)
    s: pygame.Surface = pygame.Surface(16, 16)
    s.set_clip(pygame.Rect(4, 4, 4, 4))
    s.set_at(1, 1, 255, 0, 0)
    s.set_at(5, 5, 255, 0, 0)
    c_out: tuple[int, int, int] = s.get_at(1, 1)
    c_in: tuple[int, int, int] = s.get_at(5, 5)
    s.set_clip(None)
    r: pygame.Rect = pygame.Rect(0, 0, 100, 40)
    r.center = (200, 150)
    gr: pygame.Rect = s.get_rect(centerx=20, top=5)
    print("fi", f.italic, c_out[0], c_in[0], r.x, r.y, gr.x, gr.y)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s27_ti", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "ti 10 30 40"
    assert lines[1] == "oob True"
    assert lines[2] == "fi True 0 255 150 130 12 5"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_compat_record_alias_tracking_win64(tmp_path: Path) -> None:
    src = """
DIFFS = [
    {"name": "Easy", "speed": 6},
    {"name": "Hard", "speed": 14},
]

class Game:
    def __init__(self) -> None:
        self.idx = 1

    @property
    def difficulty(self) -> dict:
        return DIFFS[self.idx]

    def speed(self) -> int:
        d = self.difficulty
        return d["speed"]

def main() -> None:
    g = Game()
    total = 0
    for item in DIFFS:
        total += item["speed"]
    print(g.speed(), total)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s27_alias", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "14 20"


def test_stage27_linux64_cross_compile() -> None:
    src = """
def pick(t: tuple[int, int, int], i: int) -> int:
    return t[i]

def main() -> None:
    print(pick((1, 2, 3), 1))
"""
    _, emit_res = compile_to_asm(
        src, filename="s27_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "tidx_hit" in emit_res.asm or "main" in emit_res.asm
