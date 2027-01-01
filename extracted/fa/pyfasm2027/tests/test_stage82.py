"""Stage 82 tests: list ordering/unpack/count, str.isdigit, and `--compat` rewrites."""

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


def test_stage82_strict_still_rejects_callable_and_lambda() -> None:
    src = """
from typing import Callable, Optional
from dataclasses import dataclass

@dataclass
class Anim:
    on_done: Optional[Callable[[], None]] = None

def main() -> None:
    print(Anim().on_done is None)
"""
    with pytest.raises(PyFasmcError):
        compile_to_asm(src, filename="s82_strict.py", sdk_path=SDK_DIR, compat=False)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage82_ir_list_and_str_features_win64(tmp_path: Path) -> None:
    src = """
def main() -> None:
    a: list[int] = [1, 2, 3]
    b: list[int] = [1, 2, 4]
    c: list[int] = [1, 2]
    print(a < b, b > a, c < a, a <= a, a >= b)

    hi, lo = sorted((3, 9), reverse=True)
    print(hi, lo)

    vals: list[int] = [5, 1, 5, 2, 5]
    print(vals.count(5), vals.count(9))

    print("".isdigit(), "0".isdigit(), "1234".isdigit(), "12a".isdigit())

if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s82_ir", src, compat=False)
    assert out == [
        "True True True True False",
        "9 3",
        "3 0",
        "False True True False",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage82_compat_spider_poker_shashki_fom_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

@dataclass
class Anim:
    label: str
    on_arrive: Optional[Callable[[], None]] = None

class Game:
    total: int
    def __init__(self) -> None:
        self.total = 0

    def _add_pair(self, x: int, y: int) -> None:
        self.total += x + y

    def run_anim(self) -> int:
        anims: List[Anim] = []
        for flag in (0, 1):
            cb = None
            if flag == 1:
                cb = lambda a=10, b=32: self._add_pair(a, b)
            anims.append(Anim(label="c", on_arrive=cb))
        for anim in anims:
            if anim.on_arrive:
                anim.on_arrive()
        return self.total

def eval_hand(xs: List[int]) -> Tuple[int, Tuple[int, ...]]:
    ordered = tuple(v for v in sorted(xs, reverse=True))
    return (len(xs), ordered)

def board_sig(board: List[List[int]], player: int) -> Tuple:
    return (player, tuple(tuple(row) for row in board))

def fallback_list(xs: List[str]) -> List[str]:
    return xs or ["empty"]

def pick_power(power: Optional[float] = None) -> float:
    return power if power is not None else 5.0

def sum_aug(x: int) -> int:
    p = x * 2
    p += 1.5
    return int(p)

def main() -> None:
    g = Game()
    print(g.run_anim())

    h1 = eval_hand([2, 9])
    h2 = eval_hand([2, 5])
    print(h1[0], h1[1][0], h1 > h2)

    seen: Dict[Tuple, int] = {}
    s = board_sig([[1, 0], [0, 2]], 1)
    seen[s] = 7
    print(seen[board_sig([[1, 0], [0, 2]], 1)], len(seen))

    extra = [3, 4]
    acc = 0
    for n in (1, 2, *extra):
        acc += n
    print(acc)

    empty: List[str] = []
    print(fallback_list(empty)[0], int(pick_power()), sum_aug(4))

if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s82_compat", src, compat=True)
    assert out == [
        "42",
        "2 9 True",
        "7 1",
        "10",
        "empty 5 9",
    ]
