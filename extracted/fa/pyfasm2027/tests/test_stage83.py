"""Stage 83 tests: dynamic chr/ord, array.extend_array, strict Optional soundness, and compat."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import PyFasmcError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _run_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False
) -> list[str]:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=1,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / f"cache_{name}",
        use_cache=False,
        compat=compat,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip().splitlines()


def test_stage83_strict_rejects_unguarded_optional_and_mismatches() -> None:
    cases = [
        # Unguarded Optional attribute read
        """
from dataclasses import dataclass
from typing import Optional

@dataclass
class Box:
    val: int

def f(b: Optional[Box]) -> int:
    return b.val
""",
        # Unguarded Optional numeric arithmetic
        """
from typing import Optional

def f(x: Optional[int]) -> int:
    return 1 - x
""",
        # Unguarded Optional numeric comparison
        """
from typing import Optional

def f(x: Optional[int]) -> bool:
    return 1.5 < x
""",
        # bool identity (`is False`) rejected in strict mode
        """
def f(flag: bool) -> bool:
    return flag is False
""",
        # Tuple[int, int] vs tuple[float, float]
        """
def g(rel: tuple[int, int]) -> float:
    return rel[0] + rel[1]

def main() -> None:
    print(g((1.5, 2.5)))
""",
        # Mismatched dict key tuple arity
        """
class Cache:
    data: dict[tuple[str, int, int, int], int]
    def __init__(self) -> None:
        self.data = {}
    def put(self, a: str, b: int, c: int) -> None:
        k = (a, b, c)
        self.data[k] = 1
""",
    ]
    for idx, src in enumerate(cases):
        with pytest.raises(PyFasmcError):
            compile_to_asm(src, filename=f"s83_strict_{idx}.py", sdk_path=SDK_DIR, compat=False)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage83_dynamic_chr_ord_and_array_extend_win64(tmp_path: Path) -> None:
    src = """
import array

def main() -> None:
    # Dynamic chr/ord across 1-byte, 2-byte, 3-byte, and 4-byte UTF-8 codepoints.
    chars: list[str] = []
    for code in (65, 1040, 8364, 128512):
        ch: str = chr(code)
        chars.append(ch)
        print(ord(ch))
    print(ord("a"), chr(ord("a") + 2))

    a = array.array("h")
    a.append(10)
    a.append(20)
    b = array.array("h")
    b.append(30)
    a.extend(b)
    print(len(a), a[0], a[1], a[2])

if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s83_chr_ord", src, compat=False)
    assert out == [
        "65",
        "1040",
        "8364",
        "128512",
        "97 c",
        "3 10 20 30",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage83_compat_patterns_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

MODES = [
    {"id": "classic", "name": "Classic", "limit": 10},
    {"id": "blitz", "name": "Blitz", "limit": 5},
]

@dataclass
class Snap:
    score: int

class Widget:
    snap: Optional[Snap]
    winner: Optional[int]
    note_cache: Dict[Tuple[str, int, int, int], int]
    menu_idx: int
    pause_idx: int

    def __init__(self) -> None:
        self.snap = Snap(42)
        self.winner = 1
        self.note_cache = {}
        self.menu_idx = 0
        self.pause_idx = 1

    def check_motion(self, rel: Tuple[int, int]) -> float:
        return rel[0] * 2.0 + rel[1]

    def cache_val(self, timbre: str, freq: int, n: int) -> int:
        key = (timbre, freq, n)
        if key not in self.note_cache:
            self.note_cache[key] = freq + n
        return self.note_cache[key]

    def bump(self, attr_name: str, delta: int) -> int:
        cur = getattr(self, attr_name)
        setattr(self, attr_name, cur + delta)
        return cur + delta

def main() -> None:
    w = Widget()
    scale = {"D4": 293.0, None: 0.0}
    melody = [("D4", 1), (None, 2)]
    total_f: float = 0.0
    for note, beats in melody:
        total_f += scale[note] * beats
    flag: bool = False
    print(w.snap.score, 1 - w.winner, flag is False, int(total_f))
    print(w.check_motion((3 / 2, 1 / 2)))
    print(w.cache_val("piano", 440, 22))
    print(w.bump("menu_idx", 2), w.bump("pause_idx", 3))
    labels: Dict[str, str] = {m["id"]: m["name"] for m in MODES}
    for i, m in enumerate(MODES):
        print(i, labels[m["id"]])
    aoe = set()
    if True:
        aoe = {(1, 2)} | set([(2, 3)])
    print(len(aoe), (1, 2) in aoe)

if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s83_compat", src, compat=True)
    assert out == [
        "42 0 True 293",
        "3.5",
        "462",
        "2 4",
        "0 Classic",
        "1 Blitz",
        "2 True",
    ]
