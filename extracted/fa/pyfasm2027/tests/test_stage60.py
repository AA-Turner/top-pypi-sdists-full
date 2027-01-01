"""Stage 60 tests: De Morgan `or` Optional narrowing and `display.get_surface()` dimensions."""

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
def test_stage60_or_narrowing_strict_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional

def pick_else(x: Optional[int], limit: int) -> int:
    if x is None or x < limit:
        return -1
    else:
        return x + 10

def pick_fallthrough(x: Optional[int], limit: int) -> int:
    if x is None or x == limit:
        return -2
    return x * 2

def pick_nested_or(a: Optional[int], b: Optional[int]) -> bool:
    return (a is None or b is None) or a < b

def main() -> None:
    print(pick_else(None, 5))
    print(pick_else(3, 5))
    print(pick_else(7, 5))
    print(pick_fallthrough(None, 4))
    print(pick_fallthrough(4, 4))
    print(pick_fallthrough(6, 4))
    print(pick_nested_or(None, 2))
    print(pick_nested_or(2, None))
    print(pick_nested_or(2, 5))
    print(pick_nested_or(8, 5))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s60_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "-1",
        "-1",
        "17",
        "-2",
        "-2",
        "12",
        "True",
        "True",
        "True",
        "False",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage60_or_narrowing_compat_field_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional

class SurfaceStub:
    def __init__(self, w: int, h: int) -> None:
        self.w = w
        self.h = h

    def get_size(self) -> tuple[int, int]:
        return (self.w, self.h)

def get_cur(flag: bool) -> Optional[SurfaceStub]:
    if flag:
        return SurfaceStub(800, 600)
    return None

def render(s: SurfaceStub) -> int:
    return s.w + s.h

class App:
    def __init__(self) -> None:
        self.screen = SurfaceStub(640, 480)

    def resize(self, flag: bool, w: int, h: int) -> int:
        cur = get_cur(flag)
        if cur is None or cur.get_size() != (w, h):
            self.screen = SurfaceStub(w, h)
        else:
            self.screen = cur
        return render(self.screen)

def main() -> None:
    app = App()
    print(app.resize(False, 1024, 768))
    print(app.resize(True, 800, 600))
    print(app.resize(True, 1280, 720))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s60_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == ["1792", "1400", "2000"]


def test_stage60_or_narrowing_and_display_get_surface_linux64_asm() -> None:
    src = """
from typing import Optional

def f(x: Optional[int]) -> int:
    if x is None or x < 0:
        return 0
    else:
        return x + 1

def main() -> None:
    print(f(None), f(-3), f(9))
"""
    _, emit_res = compile_to_asm(
        src, filename="s60_linux64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm
    disp_src = """
import pygame.display

def check_size() -> int:
    s = pygame.display.get_surface()
    if s is None:
        return 0
    w, h = s.get_size()
    return w + h

def main() -> None:
    print(check_size())
"""
    _, emit_disp = compile_to_asm(
        disp_src, filename="s60_disp.py", target="win64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format PE64" in emit_disp.asm
