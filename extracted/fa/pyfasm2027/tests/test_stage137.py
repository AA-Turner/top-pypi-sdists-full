"""Stage 137 tests: CTk/tk kwargs & methods, widget subclass command=/scroll/bind lowering."""

from __future__ import annotations

import ast
import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file
from pyfasmc.frontend.compat import normalize_compat_ast
from pyfasmc.frontend.loader import merge_local_imports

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
def test_stage137_ctk_tk_kwargs_and_widget_callbacks_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s137_gui",
        """
import tkinter as tk
import customtkinter as ctk

class CodePanel(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master, fg_color="#111827", border_color="#334155", border_width=1)
        self.clicks: int = 0
        self.pack(fill="both", expand=True, side="top", anchor="nw", padx=4, pady=4)
        self.pack_propagate(False)
        self.grid_propagate(False)
        self.btn = ctk.CTkButton(
            self,
            text="Copy",
            border_color="#475569",
            border_width=1,
            command=self._on_copy,
        )
        self.btn.pack(side="left")
        self.lbl = ctk.CTkLabel(
            self,
            text="hi",
            fg_color="transparent",
            corner_radius=4,
            wraplength=200,
        )
        self.entry = ctk.CTkEntry(self, border_width=1, placeholder_text="search")
        self.entry.insert(0, "abc")
        self.entry.select_range(0, "end")
        self.opt = ctk.CTkOptionMenu(
            self,
            values=["a", "b"],
            button_color="#1d4ed8",
            button_hover_color="#1e40af",
            dropdown_fg_color="#1e293b",
            dropdown_text_color="#f8fafc",
            corner_radius=6,
        )
        self.tabs = ctk.CTkTabview(
            self,
            segmented_button_fg_color="#1e293b",
            segmented_button_selected_color="#2563eb",
            segmented_button_selected_hover_color="#1d4ed8",
            segmented_button_unselected_color="#1e293b",
            segmented_button_unselected_hover_color="#334155",
        )
        self.scr = ctk.CTkScrollbar(self, orientation="vertical", command=self._on_copy)
        self.txt = tk.Text(
            self,
            bg="#0f172a",
            fg="#e2e8f0",
            bd=0,
            relief="flat",
            highlightthickness=0,
            cursor="xterm",
            padx=6,
            pady=4,
            selectbackground="#2563eb",
            selectforeground="#ffffff",
            spacing1=2,
            spacing3=2,
            wrap="word",
            font=("Consolas", 11, "bold"),
        )
        self.txt.configure(xscrollcommand=self.scr.set, yscrollcommand=self.scr.set, state="normal")
        self.txt.tag_configure("k", foreground="#60a5fa", lmargin1=4, lmargin2=8, spacing1=1)
        self.txt.bind("<MouseWheel>", self._on_wheel, add="+")
        self.txt.yview("scroll", -2, "units")
        self.txt.xview("scroll", 1, "units")
        self.after(100, self._on_copy)
        menu = tk.Menu(self.txt, tearoff=0)
        menu.add_command(label="Copy", command=self._on_copy)

    def _on_copy(self) -> None:
        self.clicks += 1

    def _on_wheel(self, event) -> None:
        self.clicks += event.delta

def main() -> None:
    app = ctk.CTk()
    app.iconbitmap("app.ico")
    app.wm_iconphoto(True, None)
    p = CodePanel(app)
    p._dispatch_cb(1, "")
    p._on_wheel(tk.Event(delta=3))
    print(
        p.clicks,
        p.winfo_exists(),
        p.winfo_ismapped(),
        p.master is not None,
        len(p.txt.tag_ranges("k")),
        len(p.txt.tag_ranges("missing")),
        p.winfo_screenwidth(),
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "4 True True True 2 0 1920"


def test_stage137_lower_remaining_tk_binds_and_scroll_ast(tmp_path: Path) -> None:
    py_path = tmp_path / "s137_ast.py"
    src = """
import tkinter as tk

class Box(tk.Frame):
    def __init__(self, master: tk.Frame) -> None:
        super().__init__(master, bg="#111111")
        self.t: tk.Text = tk.Text(self)
        self.t.bind("<Button-1>", self._on_click, add="+")
        self.t.yview("scroll", 3, "units")
        self.t.xview("scroll", -1, "units")
        self.after(25, self._on_tick)

    def _on_click(self, event):
        return event.x_root

    def _on_tick(self) -> None:
        return
"""
    py_path.write_text(src, encoding="utf-8")
    merged = merge_local_imports(
        ast.parse(src, filename=str(py_path)),
        filename=str(py_path),
        base_dir=tmp_path,
        target="linux64",
        compat=True,
    )
    tree = normalize_compat_ast(merged.tree, target="linux64")
    dumped = ast.unparse(tree)
    assert "bind_cb('<Button-1>', 1" in dumped and "bind_owner=self" in dumped
    assert "yview_scroll(3, 'units')" in dumped
    assert "xview_scroll(-1, 'units')" in dumped
    assert "after_cb(25, 2" in dumped
    assert "self._on_tick()" in dumped
    assert "event: mod__tk_event__Event" in dumped or "event: mod_tkinter__Event" in dumped
