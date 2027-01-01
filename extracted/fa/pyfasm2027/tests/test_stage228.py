"""Stage 228 tests: `Widget.winfo_rootx`/`winfo_rooty` and `--compat` `str or None`."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = True,
) -> subprocess.CompletedProcess[str]:
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage228_winfo_root_and_str_or_none_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from typing import Any

def build_cfg(bg: str, fg: str) -> dict[str, Any]:
    return {
        "bg": bg or None,
        "fg": fg or None,
    }

def main() -> None:
    root = tk.Tk()
    root.abs_x = 120
    root.abs_y = 85
    c1 = build_cfg("", "#112233")
    print(root.winfo_rootx(), root.winfo_rooty(), c1["bg"] is None, c1["fg"])

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s228_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "120 85 True #112233"


def test_stage228_strict_rejects_str_or_none_as_str() -> None:
    src = """
def f(s: str) -> str:
    return s or None

def main() -> None:
    print(f(""))

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage228_linux64_str_or_none_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any

def pack(a: str, b: str) -> dict[str, Any]:
    return {"a": a or None, "b": b or None}

def main() -> None:
    d = pack("", "ok")
    print(d["a"] is None, d["b"])

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s228_linux64.py"
    elf = tmp_path / "s228_linux64"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        elf,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    assert res.assemble_result.output_path.exists()
