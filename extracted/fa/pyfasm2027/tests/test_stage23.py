"""Stage 23 tests: os.makedirs, sys.argv, random.sample, copy.deepcopy, min/max default."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_win64(tmp_path: Path, name: str, src: str) -> Path:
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
    )
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_os_makedirs_and_sys_argv_win64(tmp_path: Path) -> None:
    nested = tmp_path / "deep" / "a" / "b"
    src = f"""
import os
import sys

def main() -> None:
    os.makedirs(r"{nested}", exist_ok=True)
    os.makedirs(r"{nested}", exist_ok=True)
    dup_err: bool = False
    try:
        os.makedirs(r"{nested}", exist_ok=False)
    except OSError:
        dup_err = True
    print("dir", os.path.isdir(r"{nested}"), dup_err)
    print("argv", len(sys.argv), "--verify" in sys.argv, "two words" in sys.argv)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s23_os_sys", src)
    proc = subprocess.run(
        [str(exe), "--verify", "two words"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "dir True True"
    assert lines[1] == "argv 3 True True"
    assert nested.is_dir()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_random_sample_deepcopy_and_minmax_default_win64(tmp_path: Path) -> None:
    src = """
import copy
import random

def main() -> None:
    random.seed(42)
    nums: list[int] = [10, 20, 30, 40, 50]
    got_i: list[int] = random.sample(nums, 3)
    bad_k: bool = False
    try:
        random.sample(nums, 9)
    except ValueError:
        bad_k = True
    uniq: set[int] = set()
    for x in got_i:
        uniq.add(x)
    print("samp_i", len(got_i), len(uniq), len(nums), bad_k)

    strs: list[str] = ["a", "b", "c", "d"]
    got_s: list[str] = random.sample(strs, 2)
    print("samp_s", len(got_s), len(strs), got_s[0] != got_s[1])

    board: list[list[int]] = [[1, 2], [3, 4]]
    snap: list[list[int]] = copy.deepcopy(board)
    snap[0][0] = 99
    dm: dict[str, list[int]] = {"k": [7, 8]}
    dm_copy: dict[str, list[int]] = copy.deepcopy(dm)
    dm_copy["k"].append(9)
    tp: tuple[list[int], int] = ([5], 1)
    tp_copy: tuple[list[int], int] = copy.deepcopy(tp)
    tp_copy[0].append(6)
    print(
        "dc",
        board[0][0],
        snap[0][0],
        len(dm["k"]),
        len(dm_copy["k"]),
        len(tp[0]),
        len(tp_copy[0]),
    )

    empty_pairs: list[tuple[int, int]] = []
    full_pairs: list[tuple[int, int]] = [(2, 2), (5, 5), (3, 3)]
    p_def: tuple[int, int] = max(empty_pairs, default=(-1, -1))
    p_hi: tuple[int, int] = max(full_pairs, default=(-1, -1))
    empty_nums: list[int] = []
    n_def: int = min(empty_nums, default=77)
    print("mm", p_def[0], p_def[1], p_hi[0], p_hi[1], n_def)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s23_ir", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "samp_i 3 3 5 True"
    assert lines[1] == "samp_s 2 4 True"
    assert lines[2] == "dc 1 99 2 3 1 2"
    assert lines[3] == "mm -1 -1 5 5 77"


def test_stage23_linux64_cross_compile() -> None:
    src = """
import copy
import os
import random
import sys

def main() -> None:
    os.makedirs("/tmp/pyfasm_s23", exist_ok=True)
    xs: list[int] = [1, 2, 3]
    ys: list[int] = random.sample(xs, 2)
    zs: list[int] = copy.deepcopy(ys)
    empty: list[int] = []
    print(len(sys.argv), len(zs), max(empty, default=0))
"""
    _, emit_res = compile_to_asm(
        src, filename="s23_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "_rt_os_mkdir:" in emit_res.asm
    assert "_rt_sys_cmdline:" in emit_res.asm
