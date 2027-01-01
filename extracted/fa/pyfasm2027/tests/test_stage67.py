"""Stage 67 tests: `--compat` comparison dunder `other` inference and `isinstance(obj, Cls)`."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError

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


def test_stage67_strict_still_rejects_user_isinstance() -> None:
    src = """
class Card:
    def __init__(self, r: int) -> None:
        self.r = r

    def __eq__(self, other: Card) -> bool:
        return isinstance(other, Card) and self.r == other.r

def main() -> None:
    print(Card(1) == Card(1))
"""
    with pytest.raises(UnsupportedFeatureError, match="isinstance\\(\\) is only supported"):
        compile_to_asm(src, filename="s67_strict.py", sdk_path=SDK_DIR, compat=False)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage67_compat_eq_other_and_isinstance_win64(tmp_path: Path) -> None:
    src = """
class Card:
    def __init__(self, suit: str, rank: int) -> None:
        self.suit = suit
        self.rank = rank

    def __eq__(self, other) -> bool:
        return isinstance(other, Card) and self.suit == other.suit and self.rank == other.rank

class SpecialCard(Card):
    def __init__(self, suit: str, rank: int) -> None:
        super().__init__(suit, rank)

class Stone:
    def __init__(self, w: int) -> None:
        self.w = w

def main() -> None:
    c1 = Card("spades", 1)
    c2 = Card("spades", 1)
    c3 = Card("hearts", 1)
    sp = SpecialCard("spades", 1)
    st = Stone(1)
    print(c1 == c2, c1 != c2)
    print(c1 == c3, c1 != c3)
    print(isinstance(sp, Card), isinstance(st, Card))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s67_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "True False",
        "False True",
        "True False",
    ]


def test_stage67_compat_eq_linux64_asm() -> None:
    src = """
class Card:
    def __init__(self, rank: int) -> None:
        self.rank = rank

    def __eq__(self, other) -> bool:
        return isinstance(other, Card) and self.rank == other.rank

def main() -> None:
    print(Card(2) == Card(2))
"""
    _, emit_res = compile_to_asm(
        src, filename="s67_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "format ELF64" in emit_res.asm
