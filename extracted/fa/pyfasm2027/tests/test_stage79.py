"""Stage 79 tests: `--compat` truthiness narrowing for `Optional[T]` attributes."""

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
def test_stage79_opt_attr_truthiness_compat_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass
from typing import Optional

@dataclass
class Move:
    label: str
    captured: Optional[str] = None

class Board:
    def __init__(self):
        self.reset()

    def reset(self):
        self.captured: list[str] = []

    def apply(self, mv: Move):
        if mv.captured:
            self.captured.append(mv.captured)

def main():
    b = Board()
    b.apply(Move("e4", None))
    b.apply(Move("exd5", "bP"))
    b.apply(Move("Nf3", ""))
    b.apply(Move("Nxd5", "bN"))
    print(len(b.captured))
    for item in b.captured:
        print(item)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s79_attr.py"
    exe_path = tmp_path / "s79_attr.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == ["2", "bP", "bN"]


def test_stage79_opt_attr_truthiness_linux64_asm() -> None:
    src = """
from dataclasses import dataclass
from typing import Optional

@dataclass
class Item:
    val: Optional[str] = None

def main():
    xs: list[str] = []
    it = Item("ok")
    if it.val:
        xs.append(it.val)
    print(len(xs))
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s79_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm
