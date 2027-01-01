"""Stage 41 tests: Optional in set/dict + discard, enumerate(tuple), `if not self.attr: return`."""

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
def test_stage41_features_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class Card:
    suit: str
    rank: int

class Sector:
    kind: str

    def __init__(self, kind: str) -> None:
        self.kind = kind

class Wheel:
    selected: Optional[Sector]

    def __init__(self, selected: Optional[Sector]) -> None:
        self.selected = selected

    def active_kind(self) -> str:
        if not self.selected:
            return "none"
        return self.selected.kind

def main() -> None:
    hidden: set[Card] = {Card("H", 9), Card("S", 14)}
    c_hit: Optional[Card] = Card("H", 9)
    c_none: Optional[Card] = None
    print("in", c_hit in hidden, c_none in hidden, c_none not in hidden)
    hidden.discard(c_none)
    print("len1", len(hidden))
    hidden.discard(c_hit)
    print("len2", len(hidden), c_hit in hidden)

    labels: tuple[str, str, str] = ("easy", "mid", "hard")
    acc: str = ""
    for i, lbl in enumerate(labels):
        acc += f"{i}:{lbl},"
    print("enum", acc)

    print("wheel", Wheel(None).active_kind(), Wheel(Sector("blitz")).active_kind())

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s41_win64", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "in True False True",
        "len1 2",
        "len2 1 False",
        "enum 0:easy,1:mid,2:hard,",
        "wheel none blitz",
    ]


def test_stage41_linux64() -> None:
    src = """
from typing import Optional

def check(s: set[str], x: Optional[str]) -> bool:
    if x in s:
        s.discard(x)
        return True
    return False

def main() -> None:
    t: tuple[str, str] = ("a", "b")
    for i, v in enumerate(t):
        print(i, v)
    print(check({"a"}, "a"))
"""
    _, emit_res = compile_to_asm(
        src, filename="s41_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "check" in emit_res.asm
