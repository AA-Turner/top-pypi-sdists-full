"""Stage 72 tests: `JsonValue.get(key, {})` and `--compat` folded const-expr defaults."""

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
def test_stage72_json_get_empty_dict_and_const_default_win64(tmp_path: Path) -> None:
    src = """
import json

BASE_R = 10.0
STEP = 3

def calc(r: float = BASE_R - 1.5, off: int = -STEP) -> float:
    return r + off

def main() -> None:
    data = json.loads('{"present": {"a": 42}}')
    miss = data.get("missing", {})
    pres = data.get("present", {})
    print(len(miss), len(pres), pres.get_int("a", 0))
    print(calc(), calc(5.0, 2))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s72_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "0 1 42",
        "5.5 7.0",
    ]


def test_stage72_linux64_asm() -> None:
    src = """
import json

R0 = 8.0

def f(x: float = R0 * 0.5) -> float:
    return x

def main() -> None:
    d = json.loads("{}")
    sub = d.get("sub", {})
    print(len(sub), f())
"""
    _, emit_res = compile_to_asm(
        src, filename="s72_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "format ELF64" in emit_res.asm
