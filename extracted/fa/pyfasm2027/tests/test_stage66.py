"""Stage 66 tests: `pygame.event.Event.rel` delta tuple support."""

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
def test_stage66_event_rel_win64(tmp_path: Path) -> None:
    src = """
import pygame
import pygame.event

def main() -> None:
    e0 = pygame.event.Event(pygame.MOUSEMOTION, 0, 10, 20, 0)
    e1 = pygame.event.Event(pygame.MOUSEMOTION, 0, 25, 15, 0, 0, 0, 0, "", (15, -5))
    pygame.event.post(e0)
    pygame.event.post(e1)
    evs = pygame.event.get()
    print(len(evs))
    print(evs[0].rel[0], evs[0].rel[1])
    print(evs[1].rel[0], evs[1].rel[1])

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s66_rel.py"
    exe_path = tmp_path / "s66_rel.exe"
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
        "2",
        "0 0",
        "15 -5",
    ]


def test_stage66_event_rel_linux64_asm() -> None:
    src = """
import pygame._core

def main() -> None:
    e = pygame._core.Event(pygame._core.MOUSEMOTION, 0, 4, 5, 0, 0, 0, 0, "", (2, -3))
    print(e.rel[0], e.rel[1])
"""
    _, emit_res = compile_to_asm(
        src, filename="s66_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm
