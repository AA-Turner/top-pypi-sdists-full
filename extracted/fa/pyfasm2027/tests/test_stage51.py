"""Stage 51 tests: while-is-not-None narrow, min/max key=func, JsonValue numeric narrowing."""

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
def test_stage51_strict_win64(tmp_path: Path) -> None:
    src = """
import json
import math

def main() -> None:
    parents: dict[tuple[int, int], tuple[int, int] | None] = {
        (0, 0): None,
        (0, 1): (0, 0),
        (1, 1): (0, 1),
    }
    path: list[tuple[int, int]] = []
    cur: tuple[int, int] | None = (1, 1)
    while cur is not None:
        path.append(cur)
        cur = parents[cur]
    path.reverse()
    print(len(path), path[0], path[2])

    words: list[str] = ["pear", "a", "banana", "fig"]
    def word_len(s: str) -> int:
        return len(s)
    print(min(words, key=word_len), max(words, key=word_len))

    data = json.loads('{"a": 12, "b": 3.5, "c": "hi", "d": true, "e": -2}')
    for k in ("a", "b", "c", "d", "e"):
        v = data.get(k)
        if (
            isinstance(v, (int, float))
            and not isinstance(v, bool)
            and math.isfinite(v)
            and v >= 0
        ):
            print(k, f"{float(v):.1f}")
        else:
            print(k, "skip")

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s51_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "3 (0, 0) (1, 1)",
        "a banana",
        "a 12.0",
        "b 3.5",
        "c skip",
        "d skip",
        "e skip",
    ]


def test_stage51_linux64_asm() -> None:
    src = """
import json
import math

def score(x: int) -> int:
    return -x

def main() -> None:
    xs = [1, 5, 3]
    print(min(xs, key=score))
    d = json.loads('{"k": 7}')
    v = d.get("k")
    if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0:
        print(f"{float(v):.1f}")
"""
    _, emit_res = compile_to_asm(
        src, filename="s51_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "jn_i" in emit_res.asm
