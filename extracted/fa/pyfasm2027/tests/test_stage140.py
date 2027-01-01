"""Stage 140 tests: super() font norm, insert tag tuples, min/max(Any), Text.count/cget_int."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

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
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage140_font_super_insert_tags_minmax_any_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s140_all",
        """
from typing import Any
import tkinter as tk
import customtkinter as ctk

class RichBox(tk.Text):
    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master, width=100, height=5, font=("Segoe UI", 12))
        self.insert("end", "hi", ("bold", "p"))

def main() -> None:
    app = ctk.CTk()
    rb = RichBox(app)
    dlines = rb.count("1.0", "end-1c", "displaylines")
    h_val: int = rb.cget("height")
    w_val: int = rb.cget("width")
    blk: dict[str, Any] = {"level": 5}
    lvl: Any = blk.get("level", 1)
    hdr_tag: str = f"h{min(max(lvl, 1), 3)}"
    a1: Any = 7
    a2: Any = 3
    print(hdr_tag, max(a1, a2), min(a1, a2), dlines[0], h_val, w_val, rb.get())

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "h3 7 3 1 5 100 hi"


def test_stage140_strict_still_rejects_bad_minmax() -> None:
    with pytest.raises(CompileTypeError, match="numeric arguments"):
        compile_to_asm(
            """
def main() -> None:
    print(max("a", 1))
""",
            filename="s140_strict.py",
            target="win64",
            compat=False,
        )


def test_stage140_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any

def main() -> None:
    d: dict[str, Any] = {"n": 9}
    v: Any = d["n"]
    w: Any = 4
    print(min(max(v, 1), 6), max(v, w), min(v, w))
"""
    py_path = tmp_path / "s140_l64.py"
    out_path = tmp_path / "s140_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
    if HAS_WIN64_FASM:
        res = build_file(
            py_path,
            out_path,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=True,
        )
        assert res.assemble_result.output_path.stat().st_size > 0
