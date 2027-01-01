"""Stage 34 tests: mixer init/Sound(file=...), list+list, Optional[Optional] collapse, Opt or."""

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
def test_stage34_features_win64(tmp_path: Path) -> None:
    src = """
import io
import struct
import wave
from typing import Optional

import pygame

def pick_path(a: Optional[str], b: Optional[str]) -> Optional[str]:
    return a or b

def main() -> None:
    pygame.mixer.pre_init(frequency=22050, size=-16, channels=1, buffer=512, allowedchanges=0)
    pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512, allowedchanges=0)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(22050)
        wf.writeframes(struct.pack("<hhhh", 100, -100, 200, -200))
    buf.seek(0)
    snd = pygame.mixer.Sound(file=buf)
    print("wav", snd.sample_rate, snd.channels, len(snd.pcm_data))

    r1: list[tuple[int, str]] = [(6, "6"), (7, "7")]
    r2: list[tuple[int, str]] = [(2, "2")] + r1
    print("lcat", len(r2), r2[0][1], r2[2][1], len(r1))

    smap: dict[str, Optional[pygame.mixer.Sound]] = {}
    smap["ok"] = snd
    smap["none"] = None
    got_ok = smap.get("ok")
    got_miss = smap.get("missing")
    print("opt", got_ok is not None, got_miss is None)
    if got_ok is not None:
        print("vol", got_ok.get_volume())

    p1 = pick_path(None, "fallback.ttf")
    p2 = pick_path("", "nonempty.ttf")
    p3 = pick_path(None, None)
    p4: str = pick_path("", None) or "def.ttf"
    print("or", p1, p2, p3 is None, p4)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s34_win64", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "wav 22050 2 8",
        "lcat 3 2 7 2",
        "opt True True",
        "vol 1.0",
        "or fallback.ttf nonempty.ttf True def.ttf",
    ]


def test_stage34_features_linux64() -> None:
    src = """
from typing import Optional

def join_lists(a: list[int], b: list[int]) -> list[int]:
    return a + b

def main() -> None:
    xs = join_lists([1, 2], [3, 4])
    d: dict[str, Optional[int]] = {"x": 5}
    v = d.get("x")
    p: Optional[str] = ""
    q: Optional[str] = "ok"
    print(len(xs), v is not None, p or q)
"""
    _, emit_res = compile_to_asm(
        src, filename="s34_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "join_lists" in emit_res.asm
