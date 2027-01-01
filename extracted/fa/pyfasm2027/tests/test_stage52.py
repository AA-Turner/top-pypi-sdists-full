"""Stage 52 tests: set.update(), float('inf'/'-inf'/'nan'), json.dumps float/Optional dict."""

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
def test_stage52_strict_win64(tmp_path: Path) -> None:
    src = """
import json
import math
from typing import Optional

def main() -> None:
    pts: set[tuple[int, int]] = set()
    pts.update([(0, 1), (1, 2)])
    pts.update(((1, 2), (3, 4)))
    other: set[tuple[int, int]] = {(5, 6)}
    pts.update(other)
    print(len(pts), (1, 2) in pts, (5, 6) in pts)

    pos_inf = float("inf")
    neg_inf = float("-inf")
    nan_v = float("nan")
    print(pos_inf > 1e9, neg_inf < -1e9, math.isnan(nan_v))

    print(json.dumps(2.5))
    df: dict[str, float] = {"a": 1.5}
    print(json.dumps(df))
    scores: dict[str, Optional[float]] = {"easy": 12.5, "hard": None}
    print(json.dumps(scores, indent=2, ensure_ascii=False))
    opt_i: dict[str, Optional[int]] = {"x": 7, "y": None}
    print(json.dumps(opt_i))
    opt_s: dict[str, Optional[str]] = {"k": "v", "n": None}
    print(json.dumps(opt_s))
    opt_b: dict[str, Optional[bool]] = {"t": True, "n": None}
    print(json.dumps(opt_b))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s52_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "4 True True",
        "True True True",
        "2.5",
        '{"a": 1.5}',
        '{"easy": 12.5, "hard": null}',
        '{"x": 7, "y": null}',
        '{"k": "v", "n": null}',
        '{"t": true, "n": null}',
    ]


def test_stage52_linux64_asm() -> None:
    src = """
import json
from typing import Optional

def main() -> None:
    s: set[int] = set()
    s.update([1, 2])
    inf_v = float("inf")
    d: dict[str, Optional[float]] = {"a": 1.0, "b": None}
    print(len(s), inf_v > 0.0, json.dumps(d))
"""
    _, emit_res = compile_to_asm(
        src, filename="s52_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "dumps_dict_str_opt_float" in emit_res.asm
