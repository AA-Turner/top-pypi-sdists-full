"""Stage 76 tests: pure-TAC `str.lstrip([chars])`, `str.rstrip([chars])`, `str.strip(chars)`."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage76_str_trim_strict_win64(tmp_path: Path) -> None:
    src = """
def main() -> None:
    s: str = "  \\t\\u041f\\u0440\\u0438\\u0432\\u0435\\u0442\\t "
    print("[" + s.lstrip() + "]")
    print("[" + s.rstrip() + "]")
    print("[" + s.strip(" \\t") + "]")
    print("[" + "   ".rstrip() + "]")
    print("[" + "".lstrip() + "]")
    print("[" + "xxabyy".lstrip("xy") + "]")
    print("[" + "xxabyy".rstrip("xy") + "]")
    print("[" + "xxabyy".strip("xy") + "]")
    print("[" + "  hi  ".rstrip("") + "]")
    print("[" + "  hi  ".lstrip(None) + "]")

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s76_trim.py"
    exe_path = tmp_path / "s76_trim.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    hello = "\u041f\u0440\u0438\u0432\u0435\u0442"
    assert proc.stdout.strip().splitlines() == [
        f"[{hello}\t ]",
        f"[  \t{hello}]",
        f"[{hello}]",
        "[]",
        "[]",
        "[abyy]",
        "[xxab]",
        "[ab]",
        "[  hi  ]",
        "[hi  ]",
    ]


def test_stage76_str_trim_linux64_asm() -> None:
    src = """
def main() -> None:
    print("  abc  ".rstrip(), "--x--".lstrip("-"))
"""
    _, emit_res = compile_to_asm(
        src, filename="s76_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm
