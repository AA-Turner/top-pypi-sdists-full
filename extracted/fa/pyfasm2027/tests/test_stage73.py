"""Stage 73 tests: `float(JsonValue)` with strict string parsing and ValueError/TypeError."""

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
def test_stage73_float_json_value_strict_win64(tmp_path: Path) -> None:
    src = """
import json

def parse_one(v: json.JsonValue) -> str:
    try:
        x: float = float(v)
        return f"{x:.2f}"
    except ValueError:
        return "ValueError"
    except TypeError:
        return "TypeError"

def main() -> None:
    doc = json.loads(
        '{"i": 7, "f": 3.25, "b": true, "s": " -12.5 ", "e": "1.5e2", '
        '"bad": "1.2abc", "empty": "", "n": null, "arr": [1], "obj": {}}'
    )
    print(parse_one(doc["i"]))
    print(parse_one(doc["f"]))
    print(parse_one(doc["b"]))
    print(parse_one(doc["s"]))
    print(parse_one(doc["e"]))
    print(parse_one(doc["bad"]))
    print(parse_one(doc["empty"]))
    print(parse_one(doc["n"]))
    print(parse_one(doc["arr"]))
    print(parse_one(doc["obj"]))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s73_json_float", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "7.00",
        "3.25",
        "1.00",
        "-12.50",
        "150.00",
        "ValueError",
        "ValueError",
        "TypeError",
        "TypeError",
        "TypeError",
    ]


def test_stage73_float_json_value_linux64_asm() -> None:
    src = """
import json

def main() -> None:
    d = json.loads('{"x": "4.5"}')
    print(float(d["x"]))
"""
    _, emit_res = compile_to_asm(
        src, filename="s73_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm
