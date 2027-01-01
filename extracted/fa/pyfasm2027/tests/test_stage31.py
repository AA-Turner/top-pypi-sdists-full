"""Stage 31 tests: FrozenSet/frozenset and Enum/IntEnum @property lowering."""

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
def test_frozenset_and_enum_properties_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass
from enum import Enum
from typing import FrozenSet

class Suit(Enum):
    DIAMONDS = 0
    CLUBS = 1
    HEARTS = 2
    SPADES = 3

    @property
    def is_red(self) -> bool:
        return self in (Suit.DIAMONDS, Suit.HEARTS)

    @property
    def label(self) -> str:
        return {
            Suit.DIAMONDS: "D",
            Suit.CLUBS: "C",
            Suit.HEARTS: "H",
            Suit.SPADES: "S",
        }[self]

@dataclass
class Card:
    suit: Suit
    rank: int

def is_member(fs: FrozenSet[int], v: int) -> bool:
    return v in fs

def main() -> None:
    fs: FrozenSet[int] = frozenset(x * 2 for x in [1, 2, 3])
    print("fs", len(fs), is_member(fs, 4), is_member(fs, 3))
    c: Card = Card(Suit.HEARTS, 10)
    s: Suit = Suit.SPADES
    print("en", c.suit.is_red, c.suit.label, s.is_red, Suit.DIAMONDS.label)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s31_core", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "fs 3 True False"
    assert lines[1] == "en True H False D"


def test_stage31_frozenset_strict_and_linux64() -> None:
    src = """
from typing import FrozenSet

def main() -> None:
    fs: FrozenSet[str] = frozenset(["a", "b"])
    print(len(fs), "a" in fs)
"""
    _, emit_res = compile_to_asm(
        src, filename="s31_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "_rt_dict" in emit_res.asm
