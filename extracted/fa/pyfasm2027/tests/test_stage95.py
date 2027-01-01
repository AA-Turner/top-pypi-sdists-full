"""Stage 95 tests: functools.partial, openpyxl.styles/worksheet, ttkbootstrap."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_win64(tmp_path: Path, name: str, src: str) -> Path:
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
    )
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage95_styles_worksheet_partial_ttkbootstrap_win64(tmp_path: Path) -> None:
    src = """
from functools import partial

import ttkbootstrap as ttk
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.worksheet import Worksheet
from ttkbootstrap.constants import PRIMARY, SUCCESS

def main() -> None:
    p = partial(7, "save")
    f = Font("Segoe UI", 12.0, True)
    al = Alignment("center", "center", True)
    fl = PatternFill("solid", "FF112233")
    bd = Border(Side("thin", "FF000000"))
    ws = Worksheet("Plan")
    ws.cell(1, 1, "SKU")

    win = ttk.Window("darkly", "XLSX")
    st = ttk.Style("flatly")
    st.configure("TButton", "#ffffff", "#2563eb")
    tv = ttk.Treeview(win, ["colA", "colB"])
    tv.heading("colA", "Name")
    rid: str = tv.insert("", "end", "", ["Item1", "42"])
    tv.selection_set(rid)

    print(
        p[0],
        p[1],
        f.name,
        f.bold,
        al.horizontal,
        fl.fgColor,
        bd.left.style,
        ws.title,
        ws.cell(1, 1).value,
        st.theme_use(),
        len(tv.get_children()),
        tv.item_values(rid)[1],
        PRIMARY,
        SUCCESS,
    )

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s95_all", src)
    proc = subprocess.run(
        [str(exe)], capture_output=True, text=True, encoding="utf-8", check=False
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == (
        "7 save Segoe UI True center FF112233 thin Plan SKU flatly 1 42 primary success"
    )


def test_stage95_linux64_cross_compile() -> None:
    src = """
from functools import partial
from openpyxl.styles import Alignment, Font
from ttkbootstrap.constants import SUCCESS

def main() -> None:
    p = partial(1, "x")
    f = Font("Arial", 10.0)
    al = Alignment("left")
    print(p[0], f.name, al.horizontal, SUCCESS)
"""
    _, emit_res = compile_to_asm(
        src, filename="s95_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
