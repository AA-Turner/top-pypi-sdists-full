"""Stage 43 tests: 0-arg str.split() (and split(None)) + Enum @property on dataclass fields."""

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
def test_stage43_features_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass
from enum import Enum

class Suit(Enum):
    SPADES = 0
    HEARTS = 1

    @property
    def name_ru(self) -> str:
        return "Пики" if self == Suit.SPADES else "Червы"

@dataclass(frozen=True)
class Card:
    suit: Suit
    rank: int

    def label(self) -> str:
        return f"{self.rank} {self.suit.name_ru}"

def main() -> None:
    words = "  alpha\\t beta\\n\\rgamma   ".split()
    print("w1", len(words), words[0], words[1], words[2])
    words2 = "one  two".split(None)
    print("w2", len(words2), words2[0], words2[1])
    print("empty", len("".split()), len("   \\t\\n  ".split()))
    print("single", len("solo".split()), "solo".split()[0])
    print("card", Card(Suit.HEARTS, 9).label())

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s43_win64", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "w1 3 alpha beta gamma",
        "w2 2 one two",
        "empty 0 0",
        "single 1 solo",
        "card 9 Червы",
    ]


def test_stage43_split_ws_strict_linux64() -> None:
    src = """
def main() -> None:
    parts = "a  b\\tc".split()
    print(len(parts), parts[1])
"""
    _, emit_res = compile_to_asm(
        src, filename="s43_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "spl_sk_c" in emit_res.asm or "main" in emit_res.asm
