"""Stage 22 tests: best_pygame & StackOverflowAPI stdlib/pygame exports."""

from __future__ import annotations

import math
import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_win64(tmp_path: Path, name: str, src: str) -> Path:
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
    )
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage22_math_path_random_win64(tmp_path: Path) -> None:
    src = """
import math
import os
import random

def main() -> None:
    print("hyp", math.sinh(0.0), math.cosh(0.0), math.tanh(0.0), math.tanh(25.0), math.tanh(-25.0))
    print("t1", math.tanh(1.0))
    home: str = os.path.expanduser("~")
    sub: str = os.path.expanduser("~/docs")
    same: str = os.path.expanduser("relative/path")
    print("home", len(home) > 0, sub.endswith("/docs"), same)
    random.seed(123)
    rr: int = random.randrange(10, 20, 2)
    g: float = random.gauss(10.0, 2.0)
    print("rnd", 10 <= rr < 20, rr % 2 == 0, math.isfinite(g))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s22_std", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "hyp 0.0 1.0 0.0 1.0 -1.0"
    assert float(lines[1].split()[1]) == pytest.approx(math.tanh(1.0), rel=1e-9)
    assert lines[2] == "home True True relative/path"
    assert lines[3] == "rnd True True True"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage22_pygame_exports_win64(tmp_path: Path) -> None:
    src = """
import pygame

def main() -> None:
    s = pygame.Surface(2, 2)
    s.set_at(0, 0, 10, 20, 30)
    raw_rgba: bytes = pygame.image.tostring(s, "RGBA")
    raw_rgb: bytes = pygame.image.tobytes(s, "RGB")
    info = pygame.display.Info()
    ev = pygame.event.Event(pygame.KEYDOWN, pygame.K_EQUALS, 0, 0, 0)
    pygame.event.post(ev)
    evs = pygame.event.get()
    ch = pygame.mixer.Channel(0)
    ch.set_volume(0.4)
    pygame.mixer.set_num_channels(8)
    pygame.key.set_repeat(200, 50)
    fonts = pygame.font.get_fonts()
    print(
        "img",
        len(raw_rgba),
        raw_rgba[0],
        raw_rgba[1],
        raw_rgba[2],
        raw_rgba[3],
        len(raw_rgb),
    )
    print(
        "flags",
        pygame.BLEND_ADD,
        pygame.BLEND_RGBA_MIN,
        pygame.BLEND_RGBA_MULT,
        pygame.KMOD_CTRL,
        pygame.SCALED,
        pygame.DOUBLEBUF,
        pygame.K_KP0,
    )
    print(
        "sub",
        info.current_w,
        info.current_h,
        len(evs),
        evs[0].key,
        pygame.key.name(pygame.K_SPACE),
        pygame.mouse.get_focused(),
        ch.get_volume(),
        len(fonts) >= 4,
    )

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s22_pg", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "img 16 10 20 30 255 12"
    assert lines[1] == "flags 1 4 3 192 512 1073741824 96"
    assert lines[2] == "sub 1280 720 1 187 space False 0.4 True"


def test_stage22_linux64_cross_compile() -> None:
    src = """
import math
import os
import pygame
import random

def main() -> None:
    print(math.tanh(0.5), os.path.expanduser("~"), random.randrange(5))
    s = pygame.Surface(2, 2)
    print(len(pygame.image.tostring(s, "RGB")))
"""
    _, emit_res = compile_to_asm(
        src, filename="s22_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
