"""Stage 45 tests: str.split(sep/None, maxsplit), Enum[name], cache Dict RGBA key."""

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
def test_stage45_split_maxsplit_strict_win64(tmp_path: Path) -> None:
    src = """
def main() -> None:
    print("|".join("diff_EASY_EXTRA".split("_", 1)))
    print("|".join("a_b_c".split("_", 0)))
    print("|".join("a_b_c".split("_", -1)))
    print("|".join("a::b::c".split("::", 1)))
    print("|".join("a_".split("_", 1)))
    print("|".join("  a  b  c  ".split(None, 1)))
    print("|".join("  a  b  ".split(None, 0)))
    print(len("   ".split(None, 1)))
    try:
        print(len("a".split("", 1)))
    except ValueError:
        print("empty_sep_err")

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s45_split", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "diff|EASY_EXTRA",
        "a_b_c",
        "a|b|c",
        "a|b::c",
        "a|",
        "a|b  c  ",
        "a  b  ",
        "0",
        "empty_sep_err",
    ]


def test_stage45_split_maxsplit_linux64_asm() -> None:
    src = """
def main() -> None:
    parts = "diff_HARD_1".split("_", 1)
    ws = "  one  two  three".split(None, 1)
    print(parts[1], ws[1])
"""
    _, emit_res = compile_to_asm(
        src, filename="s45_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "_rt_str_find" in emit_res.asm
    assert "_rt_str_slice" in emit_res.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage45_enum_getitem_and_rgba_cache_win64(tmp_path: Path) -> None:
    src = """
from enum import Enum, auto
from typing import Dict, Optional, Tuple
import pygame

class Suit(Enum):
    HEARTS = auto()
    SPADES = auto()

class Diff(Enum):
    EASY = "Novice"
    MASTER = "Master"

class BadgeCache:
    def __init__(self) -> None:
        self._cache: Dict[Tuple[Suit, int, Tuple[int, ...]], pygame.Surface] = {}

    def get_badge(
        self, suit: Suit, size: int, color: Optional[Tuple[int, ...]] = None
    ) -> pygame.Surface:
        if color is None:
            color = (220, 40, 40) if suit == Suit.HEARTS else (20, 20, 20)
        key = (suit, size, color)
        if key in self._cache:
            return self._cache[key]
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(surf, color, (size // 2, size // 2), size // 3)
        self._cache[key] = surf
        return surf

def main() -> None:
    d_name = "diff_MASTER".split("_", 1)[1]
    d: Diff = Diff[d_name]
    print("d", d.value, d.name)
    print("s", Suit["SPADES"].value, Suit["HEARTS"].name)
    try:
        bad = Diff["NOPE"]
        print("bad", bad)
    except KeyError:
        print("missing_ok")
    bc = BadgeCache()
    s1 = bc.get_badge(Suit.HEARTS, 16, None)
    s2 = bc.get_badge(Suit.HEARTS, 16, (220, 40, 40))
    s3 = bc.get_badge(Suit.SPADES, 16, (10, 20, 30, 128))
    print("sz", s1.get_width(), s2.get_width(), s3.get_width())

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s45_enum_cache", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "d Master MASTER",
        "s 2 HEARTS",
        "missing_ok",
        "sz 16 16 16",
    ]
