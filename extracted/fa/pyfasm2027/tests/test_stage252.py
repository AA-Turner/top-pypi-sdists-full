"""Stage 252 tests: `Treeview` render/`bbox`, `place()`, `pack_weight`, and `Combobox` sync."""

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
def test_stage252_treeview_place_weight_combo_win64(tmp_path: Path) -> None:
    src = """
import customtkinter as ctk
from tkinter import ttk
from pygame._core import Surface

def main() -> None:
    root = ctk.CTk()
    root.abs_x = 0
    root.abs_y = 0
    root.abs_w = 600
    root.abs_h = 400

    top = ttk.Frame(root, height=40)
    top.pack(side="top", fill="x")
    cbo = ttk.Combobox(top, values=["Arial", "Segoe UI"], width=10)
    cbo.set("Segoe UI")
    cbo.pack(side="left")

    pw = ttk.Panedwindow(root, orient="horizontal")
    pw.pack(fill="both", expand=True)
    left_p = ttk.Frame(pw)
    right_p = ttk.Frame(pw)
    pw.add(left_p, weight=1)
    pw.add(right_p, weight=5)

    tv = ttk.Treeview(right_p, show="headings")
    tv["columns"] = ["#", "A", "B"]
    tv.column("#", width=40)
    tv.column("A", width=90)
    tv.column("B", width=110)
    tv.heading("#", text="#")
    tv.heading("A", text="A")
    tv.heading("B", text="B")
    iid1 = tv.insert("", "end", values=["1", "Hello", "42"])
    tv.insert("", "end", values=["2", "World", "99"])
    tv.selection_set(iid1)
    tv.pack(fill="both", expand=True)

    bx, by, bw, bh = tv.bbox(iid1, "A")
    hl = ctk.CTkFrame(tv, fg_color=("#00FF00", "#00FF00"))
    hl.place(x=bx, y=by, width=bw, height=2)
    hidden = ctk.CTkFrame(tv, fg_color=("#FF0000", "#FF0000"))
    hidden.place(x=0, y=0, width=20, height=20)
    hidden.place_forget()

    ctk._measure_tree(root)
    ctk._layout_children(root)

    print("CBO", cbo.entry_text, cbo.is_combo, cbo.req_w)
    print("PW_SPLIT", left_p.abs_w, right_p.abs_w, right_p.abs_w > left_p.abs_w * 2)
    print("BBOX", bx, by, bw, bh)
    print("HL", hl.abs_x == tv.abs_x + 40, hl.abs_y == tv.abs_y + 24, hl.abs_w == 90, hl.abs_h == 2)
    print("HIDDEN", hidden.abs_w, hidden.abs_h)

    surf = Surface(600, 400)
    surf.fill_rgb((0, 0, 0))
    ctk._render_node(surf, root, "dark", False)
    px_hl = surf.get_at(hl.abs_x + 10, hl.abs_y)
    px_hdr = surf.get_at(tv.abs_x + 5, tv.abs_y + 5)
    print("PX_HL", px_hl[1] > 200 and px_hl[0] < 40)
    print("PX_HDR", px_hdr[0] > 0 or px_hdr[1] > 0 or px_hdr[2] > 0)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s252_tv.py"
    exe_path = tmp_path / "s252_tv.exe"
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
        "CBO Segoe UI True 98",
        "PW_SPLIT 60 540 True",
        "BBOX 40 24 90 24",
        "HL True True True True",
        "HIDDEN 0 0",
        "PX_HL True",
        "PX_HDR True",
    ]


def test_stage252_linux64_rejects_win32_treeview_render() -> None:
    src = """
from tkinter import ttk
import customtkinter as ctk

def main() -> None:
    root = ctk.CTk()
    tv = ttk.Treeview(root, columns=["A"])
    print(len(tv.columns))
"""
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        compile_to_asm(
            src,
            filename="s252_l64.py",
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            compat=False,
        )
