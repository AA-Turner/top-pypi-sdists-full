"""Stage 250 tests: `CTkFont` tuple coercion vtable fix and `argparse` version exit."""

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
def test_stage250_ctkfont_tuple_coercion_vtable_win64(tmp_path: Path) -> None:
    src = """
from typing import Any
import customtkinter as ctk

class Tag:
    x: int

    def __init__(self, x: int) -> None:
        self.x = x

def check_obj(obj: Any) -> bool:
    return isinstance(obj, Tag)

def main() -> None:
    app = ctk.CTk()
    lbl = ctk.CTkLabel(app, text="Hi", font=("Segoe UI", 13, "bold"))
    w, h = ctk._measure_text_cached(lbl, "Hi")
    f = lbl.font.to_font()
    print("OBJ", check_obj(Tag(1)))
    print("FONT", lbl.font.cget("family"), lbl.font.cget_int("size"), lbl.font.cget("weight"))
    print("MEAS", w > 0, h > 0, f.get_height() > 0)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s250_ctkfont.py"
    exe_path = tmp_path / "s250_ctkfont.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "OBJ True",
        "FONT Segoe UI 13 bold",
        "MEAS True True True",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage250_argparse_version_exits_zero_win64(tmp_path: Path) -> None:
    src = """
import argparse

def main() -> None:
    p = argparse.ArgumentParser(prog="viewer-demo")
    p.add_argument("-v", "--version", action="version", version="%(prog)s 1.2.3")
    _ = p.parse_args(["--version"])
    print("SHOULD_NOT_RUN")

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s250_ver.py"
    exe_path = tmp_path / "s250_ver.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == ["viewer-demo 1.2.3"]


def test_stage250_linux64_asm() -> None:
    src = """
import argparse

def main() -> None:
    p = argparse.ArgumentParser(prog="l64")
    p.add_argument("-v", "--version", action="version", version="%(prog)s 0.1")
    _ = p.parse_args(["--version"])
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s250_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64 executable 3" in emit_res.asm
