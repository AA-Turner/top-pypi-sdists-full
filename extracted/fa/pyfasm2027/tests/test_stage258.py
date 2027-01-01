"""Stage 258 tests: vertical stacking of embedded Text.window_create widgets
and checkbox width reservation against trailing side='right' buttons.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError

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
def test_stage258_textbox_stacking_and_checkbox_reserve_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk


def main() -> None:
    root = ctk.CTk()
    root.abs_x = 0
    root.abs_y = 0
    root.abs_w = 500
    root.abs_h = 400

    # 1. Two widgets placed inside tk.Text at overlapping y must stack vertically
    txt = tk.Text(root, width=400, height=300, padx=16, pady=12)
    txt.pack(side="top")
    txt.insert("end", "Intro\\n")
    w1 = tk.Frame(txt, width=200, height=90)
    w2 = tk.Frame(txt, width=180, height=50)
    txt.window_create("end", window=w1, pady=4)
    txt.window_create("end", window=w2, pady=4)

    # 2. Long checkbox on left must yield space to trailing side='right' buttons
    bar = ctk.CTkFrame(root, width=320, height=40)
    bar.pack(side="bottom", fill="x")
    cb = ttk.Checkbutton(
        bar,
        text="A very long checkbox label that would otherwise crowd buttons",
        checked=True,
    )
    cb.pack(side="left")
    b1 = ttk.Button(bar, text="Cancel", width=8)
    b1.pack(side="right")
    b2 = ttk.Button(bar, text="Insert", width=8)
    b2.pack(side="right")

    ctk._measure_tree(root)
    ctk._layout_children(root)

    stacked_ok: bool = w2.abs_y >= w1.abs_y + w1.abs_h + 12
    no_overlap_b1: bool = cb.abs_x + cb.abs_w <= b2.abs_x
    print(stacked_ok, no_overlap_b1, b1.abs_w == b1.meas_w, b2.abs_w == b2.meas_w)


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s258_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "True True True True"


def test_stage258_linux64_rejects_win32_ctk() -> None:
    src = """
import customtkinter as ctk
def main() -> None:
    root = ctk.CTk()
    root.mainloop()
"""
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        compile_to_asm(
            src,
            filename="s258_l64.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=True,
        )
