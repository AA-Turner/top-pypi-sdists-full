"""Stage 58 tests: infer Optional[T] for `x = None` assigned from `for` / `enumerate` target."""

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
def test_stage58_strict_win64(tmp_path: Path) -> None:
    src = """
def find_slot(items: list[tuple[str, int]], flag: bool) -> int:
    if flag:
        best_slot = None
        for i, (k, v) in enumerate(items):
            if k == "hit" and v > 0:
                best_slot = i
        if best_slot is not None:
            return best_slot
    return -1

def find_label(items: list[str]) -> str:
    hit = None
    for s in items:
        if len(s) == 3:
            hit = s
    return hit if hit is not None else "none"

def main() -> None:
    print(find_slot([("a", 1), ("hit", 5)], True))
    print(find_slot([("a", 1)], True))
    print(find_slot([("hit", 5)], False))
    print(find_label(["ab", "xyz", "c"]))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s58_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "1",
        "-1",
        "-1",
        "xyz",
    ]


def test_stage58_linux64_asm() -> None:
    src = """
def pick(xs: list[int]) -> int:
    found = None
    for i in range(len(xs)):
        if xs[i] == 42:
            found = i
    return -1 if found is None else found

def main() -> None:
    print(pick([1, 42, 3]))
"""
    _, emit_res = compile_to_asm(
        src, filename="s58_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "found" in emit_res.asm or "pick" in emit_res.asm
