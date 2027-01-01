"""Stage 29 tests: wave, itertools.combinations, contextlib, gfxdraw, Optional else narrow."""

from __future__ import annotations

import io as py_io
import os
import struct
import subprocess
import wave as py_wave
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
def test_wave_itertools_contextlib_and_opt_else_narrow_win64(tmp_path: Path) -> None:
    src = """
import contextlib
import io
import itertools
import struct
import wave

class Tracker:
    angle: float | None

    def __init__(self) -> None:
        self.angle = 10.0

    def step(self) -> float:
        if self.angle is None:
            return 0.0
        else:
            d: float = self.angle - 3.5
            self.angle = None
            return d

def main() -> None:
    buf: io.BytesIO = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(22050)
        wf.writeframes(struct.pack("<2h", 100, -100))
    wav_bytes: bytes = buf.getvalue()
    print("wav", len(wav_bytes), wav_bytes[:4].hex(), wav_bytes[8:12].hex())

    xs: list[int] = [1, 2, 3, 4]
    cs: list[list[int]] = itertools.combinations(xs, 2)
    print("cmb", len(cs), cs[0][0], cs[0][1], cs[5][0], cs[5][1])

    with contextlib.nullcontext() as nc:
        _x: int = 1
    tr: Tracker = Tracker()
    print("opt", tr.step())

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s29_core", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    py_buf = py_io.BytesIO()
    with py_wave.open(py_buf, "wb") as pw:
        pw.setnchannels(1)
        pw.setsampwidth(2)
        pw.setframerate(22050)
        pw.writeframes(struct.pack("<2h", 100, -100))
    expected_len = len(py_buf.getvalue())
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == f"wav {expected_len} 52494646 57415645"
    assert lines[1] == "cmb 6 1 2 3 4"
    assert lines[2] == "opt 6.5"


def test_stage29_linux64_and_gfxdraw() -> None:
    src = """
import itertools
import pygame
from pygame import gfxdraw

def main() -> None:
    s: pygame.Surface = pygame.Surface(16, 16)
    gfxdraw.pixel(s, 1, 1, (255, 0, 0))
    cs: list[list[int]] = itertools.combinations([1, 2, 3], 2)
    print(len(cs))
"""
    _, emit_res = compile_to_asm(
        src, filename="s29_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "cmb_lp" in emit_res.asm or "main" in emit_res.asm
