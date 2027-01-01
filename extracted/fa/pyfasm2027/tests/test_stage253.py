"""Stage 253 tests: flat `tk.Text` border handling and `button`/`label` text clipping."""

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


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage253_flat_text_and_clipping_win64(tmp_path: Path) -> None:
    src = """
import customtkinter as ctk
import tkinter as tk
from pygame._core import Surface

def main() -> None:
    root = ctk.CTk()
    root.abs_x = 0
    root.abs_y = 0
    root.abs_w = 400
    root.abs_h = 300
    root.fg_color = ("#FFFFFF", "#FFFFFF")

    flat_txt = tk.Text(root, width=200, height=100, bg="#FFFFFF", relief="flat", borderwidth=0)
    flat_txt.place(x=20, y=20, width=200, height=100)

    brd_txt = tk.Text(root, width=100, height=60, bg="#FFFFFF", relief="solid", borderwidth=2)
    brd_txt.place(x=20, y=140, width=100, height=60)

    narrow_btn = ctk.CTkButton(
        root,
        text="VERY_LONG_BUTTON_CAPTION_XYZ",
        width=40,
        height=30,
        fg_color=("#2563EB", "#2563EB"),
        text_color=("#FFFFFF", "#FFFFFF"),
        corner_radius=0,
    )
    narrow_btn.place(x=250, y=20, width=40, height=30)

    narrow_lbl = ctk.CTkLabel(
        root,
        text="VERY_LONG_LABEL_CAPTION_XYZ",
        width=40,
        height=24,
        text_color=("#000000", "#000000"),
    )
    narrow_lbl.place(x=250, y=70, width=40, height=24)

    ctk._measure_tree(root)
    ctk._layout_children(root)

    surf = Surface(400, 300)
    surf.fill_rgb((255, 255, 255))
    ctk._render_node(surf, root, "light", False)

    px_flat_edge = surf.get_at(20, 20)
    px_brd_edge = surf.get_at(20, 140)
    px_btn_leak_r = surf.get_at(295, 35)
    px_btn_leak_l = surf.get_at(245, 35)
    px_lbl_leak_r = surf.get_at(295, 82)
    px_lbl_leak_l = surf.get_at(245, 82)

    print("FLAT_META", flat_txt.border_width, flat_txt.corner_radius)
    print("BRD_META", brd_txt.border_width)
    print("FLAT_EDGE_WHITE", px_flat_edge == (255, 255, 255))
    print("BRD_EDGE_NONWHITE", px_brd_edge[0] < 240 or px_brd_edge[1] < 240 or px_brd_edge[2] < 240)
    print("BTN_NO_LEAK", px_btn_leak_l == (255, 255, 255) and px_btn_leak_r == (255, 255, 255))
    print("LBL_NO_LEAK", px_lbl_leak_l == (255, 255, 255) and px_lbl_leak_r == (255, 255, 255))

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s253_clip.py"
    exe_path = tmp_path / "s253_clip.exe"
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
    assert proc.stdout.strip().splitlines() == [
        "FLAT_META 0 0",
        "BRD_META 2",
        "FLAT_EDGE_WHITE True",
        "BRD_EDGE_NONWHITE True",
        "BTN_NO_LEAK True",
        "LBL_NO_LEAK True",
    ]


def test_stage253_linux64_rejects_win32_tk_text() -> None:
    src = """
import customtkinter as ctk
import tkinter as tk

def main() -> None:
    root = ctk.CTk()
    t = tk.Text(root, relief="flat", borderwidth=0)
    print(t.border_width)
"""
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        compile_to_asm(
            src,
            filename="s253_l64.py",
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            compat=False,
        )
