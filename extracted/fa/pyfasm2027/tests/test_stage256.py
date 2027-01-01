"""Stage 256 tests: pack cavity reservation for trailing siblings, ttk.Checkbutton
checkbox rendering + cb_owner, and Text.window_create embedded widget placement.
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


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage256_pack_reserve_checkbutton_and_window_create_win64(tmp_path: Path) -> None:
    src = """
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk
import xml.etree.ElementTree as ET
from pygame._core import Surface

def main() -> None:
    root = ctk.CTk()
    root.abs_x = 0
    root.abs_y = 0
    root.abs_w = 400
    root.abs_h = 300

    # 1. Earlier tall expand=True widget must NOT squash trailing side='bottom' status bar
    top = ctk.CTkFrame(root, width=400, height=40)
    top.pack(side="top", fill="x")
    body = ctk.CTkFrame(root, width=400, height=500)
    body.pack(side="top", fill="both", expand=True)
    status = ctk.CTkFrame(root, width=400, height=28)
    status.pack(side="bottom", fill="x")

    # 2. ttk.Checkbutton uses widget_kind='checkbox' with req_h=26
    cb = ttk.Checkbutton(top, text="Formula Bar", checked=True)
    cb.pack(side="left")

    # 3. tk.Text.window_create places embedded frame below existing lines
    txt = tk.Text(body, width=300, height=200, padx=16, pady=12)
    txt.pack(side="top")
    txt.insert("end", "Line 1\\nLine 2\\n")
    tbl = tk.Frame(txt, width=120, height=40, bg="#E2E8F0")
    txt.window_create("end", tbl)

    ctk._measure_tree(root)
    ctk._layout_children(root)

    print("CAVITY", top.abs_h, body.abs_h, status.abs_h, status.abs_y + status.abs_h)
    print("CHK", cb.widget_kind, cb.checked, cb.req_h)
    print("WIN_CREATE", tbl.layout_kind, tbl.place_x, tbl.place_y > 12)

    surf = Surface(400, 300)
    surf.fill_rgb((15, 23, 42))
    ctk._render_node(surf, cb, "dark", False)
    blue_px = 0
    py = cb.abs_y
    while py < cb.abs_y + cb.abs_h:
        px = cb.abs_x
        while px < cb.abs_x + 28:
            c = surf.get_at(px, py)
            if c[2] > 180 and c[0] < 100:
                blue_px += 1
            px += 1
        py += 1
    print("CHK_BOX", blue_px > 20)

    # 4. ElementTree .// descendant find & findall
    root_el = ET.fromstring("<p><r><t>Item</t></r><r><t>Value</t></r></p>")
    first_t = root_el.find(".//t")
    all_t = root_el.findall(".//t")
    print("XML_DESC", first_t.text if first_t is not None else "", len(all_t), all_t[1].text)

    # 5. tk.Entry relief='flat' with bd=0 drops border and corner radius
    flat_e = tk.Entry(body, relief="flat", bd=0)
    print("ENTRY_FLAT", flat_e.border_width, flat_e.corner_radius)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s256_ui.py"
    exe_path = tmp_path / "s256_ui.exe"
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
        "CAVITY 40 232 28 300",
        "CHK checkbox True 26",
        "WIN_CREATE place 16 True",
        "CHK_BOX True",
        "XML_DESC Item 2 Value",
        "ENTRY_FLAT 0 0",
    ]


def test_stage256_linux64_rejects_win32_checkbutton() -> None:
    src = """
import customtkinter as ctk
from tkinter import ttk

def main() -> None:
    root = ctk.CTk()
    cb = ttk.Checkbutton(root, text="Show")
    print(cb.widget_kind)

if __name__ == "__main__":
    main()
"""
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        compile_to_asm(
            src, filename="s256_linux.py", target="linux64", sdk_path=SDK_DIR, compat=False
        )
