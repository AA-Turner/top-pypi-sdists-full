"""Stage 50 tests: divmod(), dict literal value widening, isinstance(JsonValue, (int, float))."""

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
def test_stage50_strict_win64(tmp_path: Path) -> None:
    src = """
import json

def main() -> None:
    q, r = divmod(17, 5)
    nq, nr = divmod(-7, 3)
    fq, fr = divmod(7.5, 2.0)
    print(q, r)
    print(nq, nr)
    print(f"{fq:.1f} {fr:.1f}")

    pips = {
        6: [(-1, -1), (1, 1)],
        7: [(-1, -1), (0, -0.5)],
        8: [(0.0, 0.5), (1, -1)],
    }
    total = 0.0
    for px, py in pips[6]:
        total += px + py
    for px, py in pips[7]:
        total += px + py
    print(f"{total:.1f}")

    data = json.loads('{"a": 12, "b": 3.5, "c": "hi", "d": true}')
    for k in ("a", "b", "c", "d"):
        v = data.get(k)
        is_num = isinstance(v, (int, float)) and not isinstance(v, bool)
        print(k, is_num)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s50_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "3 2",
        "-3 2",
        "3.0 1.5",
        "-2.5",
        "a True",
        "b True",
        "c False",
        "d False",
    ]


def test_stage50_linux64_asm() -> None:
    src = """
import json

def main() -> None:
    q, r = divmod(13, 4)
    tbl = {1: [(0, 1)], 2: [(0, 0.5)]}
    d = json.loads('{"x": 4.2}')
    v = d.get("x")
    ok = isinstance(v, (int, float))
    print(q, r, tbl[1][0][1], ok)
"""
    _, emit_res = compile_to_asm(
        src, filename="s50_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "isj_h" in emit_res.asm
