"""Stage 255 tests: destroy() child removal, Treeview show='tree' render & delete sync,
tk.Text defaults/padx/word-wrap, and Combobox chevron width padding.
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
def test_stage255_destroy_tree_wrap_and_combo_win64(tmp_path: Path) -> None:
    src = """
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk
from pygame._core import Surface

def main() -> None:
    root = ctk.CTk()
    root.abs_x = 0
    root.abs_y = 0
    root.abs_w = 500
    root.abs_h = 400
    root.fg_color = ("#0F172A", "#0F172A")

    # 1. destroy() removes child from parent.children
    holder = ctk.CTkFrame(root, width=200, height=40)
    b1 = ctk.CTkButton(holder, text="Sheet1")
    b2 = ctk.CTkButton(holder, text="Ozon")
    before_n = len(holder.children)
    b1.destroy()
    print("DESTROY", before_n, len(holder.children), holder.children[0].text)

    # 2. Combobox width scaling (width * 7 + 28 for 0 < width < 30)
    cb = ttk.Combobox(root, values=["Segoe UI", "Arial"], width=10)
    print("COMBO_W", cb.req_w)

    # 3. Treeview show='tree' stores text separately, syncs on delete(), renders pixels
    tv = ttk.Treeview(root, show="tree")
    tv.place(x=10, y=10, width=220, height=100)
    id1 = tv.insert("", "end", text="FirstHeading", values=["0"])
    tv.insert("", "end", text="SecondHeading", values=["1"])
    tv.delete(id1)
    print("TV_SYNC", len(tv.rows), len(tv.tv_rows), tv.tv_rows[0][0], tv.item(tv.rows[0][0])[0])

    # 4. tk.Text defaults (680, 560), padx/pady, and pixel word-wrap
    t_def = tk.Text(root)
    print("TXT_DEF", t_def.req_w, t_def.req_h)

    t_wrap = tk.Text(
        root, width=200, height=160, padx=16, pady=12, bg="#FFFFFF", relief="flat", borderwidth=0
    )
    t_wrap.place(x=250, y=10, width=200, height=160)
    t_wrap.insert("end", "Alpha Beta Gamma Delta Epsilon Zeta Eta Theta Iota Kappa")

    ctk._measure_tree(root)
    ctk._layout_children(root)
    surf = Surface(500, 400)
    surf.fill_rgb((15, 23, 42))
    ctk._render_node(surf, tv, "dark", False)
    ctk._render_node(surf, t_wrap, "light", False)

    tv_lit = 0
    py = 14
    while py < 34:
        px = 18
        while px < 180:
            c = surf.get_at(px, py)
            if c[0] > 120 and c[1] > 120 and c[2] > 120:
                tv_lit += 1
            px += 1
        py += 1

    print("TV_PIX", tv_lit > 20)
    print("WRAP_LINES", len(t_wrap.txt_cache_surfs) >= 2, t_wrap.txt_pad_x, t_wrap.txt_pad_y)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s255_ui.py"
    exe_path = tmp_path / "s255_ui.exe"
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
        "DESTROY 2 1 Ozon",
        "COMBO_W 98",
        "TV_SYNC 1 1 SecondHeading 1",
        "TXT_DEF 680 560",
        "TV_PIX True",
        "WRAP_LINES True 16 12",
    ]


def test_stage255_linux64_rejects_win32_treeview_and_text() -> None:
    src = """
import customtkinter as ctk
from tkinter import ttk

def main() -> None:
    root = ctk.CTk()
    tv = ttk.Treeview(root, show="tree")
    tv.insert("", "end", text="Heading", values=["0"])
    print(len(tv.tv_rows))

if __name__ == "__main__":
    main()
"""
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        compile_to_asm(
            src, filename="s255_linux.py", target="linux64", sdk_path=SDK_DIR, compat=False
        )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage255_cb_owner_and_ribbon_btn_forward_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

class MiniRibbon(ttk.Frame):
    def __init__(self, parent: tk.Tk, callbacks: dict[str, Callable]) -> None:
        super().__init__(parent)
        self._cb = callbacks
        self.btns: list[ttk.Button] = []
        self._build()

    def _btn(
        self,
        parent: ttk.Frame,
        text: str = "",
        command: Callable | None = None,
    ) -> ttk.Button:
        kwargs: dict[str, Any] = {"text": text}
        if command is not None:
            kwargs["command"] = command
        b = ttk.Button(parent, **kwargs)
        self.btns.append(b)
        return b

    def _build(self) -> None:
        self._btn(self, text="Add", command=self._cb.get("add"))
        self._btn(self, text="Demo", command=self._cb.get("demo"))

class MiniApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.log: str = ""
        cbs = {"add": self.on_add, "demo": self.on_demo}
        self.rib = MiniRibbon(self, cbs)

    def on_add(self) -> None:
        self.log = self.log + "A"

    def on_demo(self) -> None:
        self.log = self.log + "D"

def main() -> None:
    app = MiniApp()
    b_add = app.rib.btns[0]
    b_demo = app.rib.btns[1]
    own0 = b_add.cb_owner if b_add.cb_owner is not None else app
    own1 = b_demo.cb_owner if b_demo.cb_owner is not None else app
    own0._dispatch_cb(b_add.cb_id, b_add.cb_arg)
    own1._dispatch_cb(b_demo.cb_id, b_demo.cb_arg)
    print(b_add.cb_id < 0, b_demo.cb_id < 0, own0 is app.rib, app.log)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s255_cb_owner.py"
    exe_path = tmp_path / "s255_cb_owner.exe"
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
    assert proc.stdout.strip() == "True True True AD"
