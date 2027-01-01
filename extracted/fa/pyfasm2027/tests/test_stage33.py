"""Stage 33 tests: bare container annotations (`tuple`/`dict`/`Dict`/`set`/`list`) in `--compat`."""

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


def test_bare_container_annotations_rejected_in_strict_mode() -> None:
    for ann in ("dict", "Dict", "set", "tuple", "list"):
        extra = "from typing import Dict\n" if ann == "Dict" else ""
        src = f"{extra}def f(x: {ann}) -> int:\n    return len(x)\n"
        with pytest.raises(UnsupportedFeatureError, match=f"Unsupported type annotation '{ann}'"):
            compile_to_asm(src, filename="strict.py", compat=False)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_bare_container_annotations_inferred_in_compat_win64(tmp_path: Path) -> None:
    src = """
from typing import Dict, List

class Board:
    def __init__(self) -> None:
        self.hits: set = set()
        self.buckets: List[set] = [set(), set()]
        self.cache: Dict[tuple, int] = {}
        self.nums: list = [10, 20, 30]

    def mark(self, r: int, c: int, player: int, suit: str) -> None:
        self.hits.add((r, c))
        self.buckets[player].add(suit)
        self.cache[(r, c)] = r * 10 + c
        self.nums[player] = self.nums[player] + 5

def rgb_sum(color: tuple, ignore: set) -> int:
    if color[0] in ignore:
        return 0
    return color[0] + color[1] + color[2]

def collect_ranks(vals: list[int]) -> set:
    out = set()
    for v in vals:
        out.add(v)
    return out

def make_cfg() -> dict:
    return {"a": 1, "b": 2}

def main() -> None:
    b = Board()
    b.mark(2, 3, 1, "hearts")
    s = collect_ranks([1, 2, 2, 5])
    cfg = make_cfg()
    print("hits", len(b.hits), (2, 3) in b.hits)
    print("bucket", "hearts" in b.buckets[1], "hearts" in b.buckets[0])
    print("cache", b.cache[(2, 3)])
    print("nums", b.nums[1])
    print("rgb", rgb_sum((10, 20, 30), s))
    print("cfg", cfg["a"] + cfg["b"])

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s33_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "hits 1 True",
        "bucket True False",
        "cache 23",
        "nums 25",
        "rgb 60",
        "cfg 3",
    ]


def test_bare_container_annotations_compat_linux64() -> None:
    src = """
from typing import Dict

def pick(color: tuple, seen: set) -> dict:
    cache: Dict[tuple, int] = {}
    if color[0] not in seen:
        cache[(color[0], color[1])] = color[0] + color[1]
    return cache

def main() -> None:
    s = set()
    s.add(9)
    d = pick((3, 4), s)
    print(len(d))
"""
    _, emit_res = compile_to_asm(
        src, filename="s33_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "main" in emit_res.asm
