"""Stage 303 tests: universal GUI control wiring, interactive widgets, native dialogs,
clipboard roundtrip, and compiler/runtime bug fixes (Win64 E2E + Linux64 cross-asm)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()
HAS_LINUX64_FASM = HAS_WIN64_FASM or (SDK_DIR / "bin" / "fasm").is_file()


def _build_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False, opt_level: int = 2
) -> Path:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=opt_level,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    return res.assemble_result.output_path


def _run_win64(exe: Path, *, headless: bool = True) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    if headless:
        env["PYFASMC_HEADLESS_DIALOG"] = "1"
    return subprocess.run(
        [str(exe)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
        timeout=20,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage303_controller_composite_widget_and_after_closures(tmp_path: Path) -> None:
    """Controller classes (not subclassing Tk/CTk), composite widgets, and after() cb_arg."""
    src = """
import tkinter as tk


class ModernBtn(tk.Frame):
    def __init__(self, parent, text, command=None):
        super().__init__(parent, bg="#2563EB")
        self._cmd = command
        self._hover_count = 0
        self._release_count = 0
        self._last_xy = 0
        self.lbl = tk.Label(self, text=text, fg="#FFFFFF", bg="#2563EB")
        self.lbl.pack(padx=12, pady=6)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.lbl.bind("<ButtonRelease-1>", self._on_release)

    def _on_enter(self, e):
        self._hover_count += 1

    def _on_leave(self, e):
        self._hover_count += 10

    def _on_release(self, e):
        self._release_count += 1
        self._last_xy = e.x * 100 + e.y
        if self._cmd is not None:
            self._cmd()


class AppController:
    def __init__(self, root):
        self.root = root
        self.logs = []
        self.clicks = 0
        self.btn = ModernBtn(root, "Run", command=self._on_run)
        self.btn.pack()

    def _on_run(self):
        self.clicks += 1

    def _log(self, msg):
        self.logs.append(msg)

    def enqueue(self, line):
        self.root.after(0, lambda m=line: self._log(m))


def main() -> None:
    root = tk.Tk()
    app = AppController(root)
    # Trigger composite widget bindings directly via dispatch table.
    print("BINDS", len(app.btn.bind_seqs), len(app.btn.lbl.bind_seqs))
    bi = 0
    while bi < len(app.btn.bind_seqs):
        seq = app.btn.bind_seqs[bi]
        cb = app.btn.bind_cbs[bi]
        own = app.btn.bind_owners[bi]
        if own is not None:
            own._dispatch_cb(cb, "10,20,100,30,0,1,a,a")
        bi += 1
    print("HOVER_REL", app.btn._hover_count, app.btn._release_count, app.clicks, app.btn._last_xy)
    app.enqueue("first")
    app.enqueue("second")
    # Fire queued after_cb timers.
    for t in list(root.timers):
        own_t = t[4]
        if own_t is not None:
            own_t._dispatch_cb(t[1], t[3])
    print("LOGS", len(app.logs), app.logs[0], app.logs[1])


if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s303_ctrl", src, compat=True)
    proc = _run_win64(exe)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "BINDS 3 1",
        "HOVER_REL 11 1 1 1020",
        "LOGS 2 first second",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage303_interactive_widgets_win64(tmp_path: Path) -> None:
    """Verify Checkbutton, Radiobutton, Entry, Text, Treeview, Listbox, Combobox,
    OptionMenu, Menu, Scale, Spinbox, Progressbar interactive state and APIs."""
    src = """
import tkinter as tk
from tkinter import ttk


class WidgetLab:
    def __init__(self, root):
        self.root = root
        self.events = []
        self.chk_var = tk.BooleanVar(value=False)
        self.chk = tk.Checkbutton(root, text="Opt", variable=self.chk_var, command=self._on_chk)
        self.chk.pack()
        self.chk_t = ttk.Checkbutton(root, text="TtkOpt", variable=self.chk_var)
        self.chk_t.pack()

        self.mode_var = tk.StringVar(value="zip")
        self.rb1 = tk.Radiobutton(
            root, text="ZIP", variable=self.mode_var, value="zip", command=self._on_rb
        )
        self.rb2 = ttk.Radiobutton(
            root, text="TAR", variable=self.mode_var, value="tar", command=self._on_rb
        )
        self.rb1.pack()
        self.rb2.pack()

        self.pw = tk.Entry(root, show="*")
        self.pw.insert(0, "secret")
        self.pw.pack()
        self.ro = tk.Entry(root, state="readonly")
        self.ro.pack()

        self.txt = tk.Text(root, height=4)
        self.txt.pack()
        self.txt.insert("end", "line1\\nline2\\nline3")
        self.txt.see("end")
        self.txt.configure(state="disabled")
        self.txt.configure(state="normal")

        self.tv = ttk.Treeview(root, columns=("name", "size"), show="headings")
        self.tv.heading("name", text="Name", command=lambda: self._on_head("name"))
        self.tv.insert("", "end", iid="r1", values=("a.py", "10"))
        self.tv.insert("", "end", iid="r2", values=("b.py", "20"))
        self.tv.selection_set("r2")
        self.tv.pack()

        self.lb = tk.Listbox(root)
        self.lb.insert("end", "alpha")
        self.lb.insert("end", "beta")
        self.lb.pack()

        self.cb = ttk.Combobox(root, values=("one", "two", "three"))
        self.cb.pack()

        self.opt_var = tk.StringVar(value="A")
        self.om = tk.OptionMenu(root, self.opt_var, "A", "B", "C")
        self.om.pack()

        self.menu = tk.Menu(root, tearoff=0)
        self.menu.add_command(label="Open", command=lambda: self._on_menu("open"))

        self.sc = tk.Scale(root, from_=0, to=100)
        self.sc.pack()
        self.sp = tk.Spinbox(root, from_=1, to=10)
        self.sp.pack()
        self.pb = ttk.Progressbar(root, mode="indeterminate")
        self.pb.start(10)
        self.pb.stop()
        self.pb.pack()

    def _on_chk(self):
        self.events.append("chk")

    def _on_rb(self):
        self.events.append("rb:" + self.mode_var.get())

    def _on_head(self, col):
        self.events.append("head:" + col)

    def _on_menu(self, item):
        self.events.append("menu:" + item)


def main() -> None:
    root = tk.Tk()
    lab = WidgetLab(root)
    print("KIND_CHK", lab.chk.widget_kind, lab.chk_t.widget_kind)
    print("KIND_RB", lab.rb1.widget_kind, lab.rb2.widget_kind, lab.rb2.radio_val)
    print("PW", lab.pw.show_char, lab.pw.get())
    lab.pw.configure(show="")
    print("PW_SHOW", len(lab.pw.show_char))
    print("RO_STATE", lab.ro.state_str)
    print("TXT_STATE", lab.txt.state_str)
    sel1 = lab.tv.selection()
    print("TV_SEL1", len(sel1), sel1[0])
    lab.tv.delete("r2")
    print("TV_AFTER_DEL", len(lab.tv.selection()), len(lab.tv.tv_iids))
    print("LB", lab.lb.widget_kind, len(lab.lb.list_items))
    print("CB", lab.cb.is_combo, len(lab.cb.values))
    print("OM", lab.om.widget_kind, len(lab.om.values))
    print("MENU", len(lab.menu.menu_labels), lab.menu.menu_labels[0])
    print("SC_SP_PB", lab.sc.widget_kind, lab.sp.widget_kind, lab.pb.widget_kind)


if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s303_widgets", src, compat=True)
    proc = _run_win64(exe)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "KIND_CHK checkbox checkbox",
        "KIND_RB radiobutton radiobutton tar",
        "PW * secret",
        "PW_SHOW 0",
        "RO_STATE readonly",
        "TXT_STATE normal",
        "TV_SEL1 1 r2",
        "TV_AFTER_DEL 0 1",
        "LB listbox 2",
        "CB True 3",
        "OM optionmenu 3",
        "MENU 1 Open",
        "SC_SP_PB slider spinbox progressbar",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage303_headless_dialogs_tk_and_qt6(tmp_path: Path) -> None:
    """Headless-guarded native dialogs return safe defaults without blocking."""
    tk_src = """
from tkinter import colorchooser, filedialog, messagebox, simpledialog


def main() -> None:
    f1 = filedialog.askopenfilename(title="Open")
    f2 = filedialog.asksaveasfilename(title="Save")
    f3 = filedialog.askdirectory(title="Dir")
    f4 = filedialog.askopenfilenames(title="Multi")
    print("FD", len(f1), len(f2), len(f3), len(f4))
    messagebox.showinfo("Info", "Hello")
    messagebox.showwarning("Warn", "Careful")
    messagebox.showerror("Err", "Boom")
    yn = messagebox.askyesno("Q", "Yes?")
    oc = messagebox.askokcancel("Q", "Ok?")
    print("MB", yn, oc)
    col = colorchooser.askcolor("#3B82F6")
    print("CC", col[1])
    s = simpledialog.askstring("Name", "Enter:", initialvalue="demo")
    iv = simpledialog.askinteger("Count", "Enter:", initialvalue=42)
    print("SD", s, iv)


if __name__ == "__main__":
    main()
"""
    exe_tk = _build_win64(tmp_path, "s303_dlg_tk", tk_src, compat=True)
    proc_tk = _run_win64(exe_tk, headless=True)
    assert proc_tk.returncode == 0, proc_tk.stderr + proc_tk.stdout
    assert proc_tk.stdout.strip().splitlines() == [
        "FD 0 0 0 0",
        "[INFO] Info: Hello",
        "[WARN] Warn: Careful",
        "[ERROR] Err: Boom",
        "MB False False",
        "CC #3B82F6",
        "SD demo 42",
    ]

    qt_src = """
from PyQt6.QtWidgets import QApplication, QFileDialog, QMessageBox


def main() -> None:
    app = QApplication([])
    p, _f = QFileDialog.getOpenFileName(None, "Open", "", "All (*)")
    d = QFileDialog.getExistingDirectory(None, "Dir", "C:/tmp")
    r = QMessageBox.question(None, "Q", "Continue?")
    cb = app.clipboard()
    print("QT", len(p), d, r, len(cb.text()))


if __name__ == "__main__":
    main()
"""
    exe_qt = _build_win64(tmp_path, "s303_dlg_qt", qt_src, compat=True)
    proc_qt = _run_win64(exe_qt, headless=True)
    assert proc_qt.returncode == 0, proc_qt.stderr + proc_qt.stdout
    assert proc_qt.stdout.strip() == "QT 0 C:/tmp 65536 0"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage303_win32_clipboard_utf8_roundtrip(tmp_path: Path) -> None:
    """Native Win32 clipboard_set + clipboard_get round-trips UTF-8 & Cyrillic."""
    src = """
import tkinter as tk


def main() -> None:
    root = tk.Tk()
    msg: str = "Привет NovaArchiver 2027!"
    root.clipboard_clear()
    root.clipboard_append(msg)
    got: str = root.clipboard_get()
    print("EQ", got == msg)
    print("GOT", got)


if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s303_clip", src, compat=True)
    proc = _run_win64(exe, headless=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "EQ True",
        "GOT Привет NovaArchiver 2027!",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage303_compiler_and_runtime_bug_fixes(tmp_path: Path) -> None:
    """Verify exc ctor .msg, exact small-int pow, round(x, ndigits), dataclass global default,
    and --compat empty dict/list inference inside annotated main()."""
    src_strict = """
import math
import zipfile
import zlib
from dataclasses import dataclass

DEFAULT_ROOT: str = "/opt/nova"


@dataclass
class AppCfg:
    root: str = str(DEFAULT_ROOT)


def main() -> None:
    ze: zlib.error = zlib.error("bad")
    bz: zipfile.BadZipFile = zipfile.BadZipFile("corrupt")
    print("EXC", ze.msg, bz.msg)
    print("POW", math.pow(10.0, -1.0) == 0.1, math.pow(10.0, 6.0) == 1000000.0)
    print("RND", round(3.456, 2), round(1250.0, -2))
    cfg = AppCfg()
    print("CFG", cfg.root)


if __name__ == "__main__":
    main()
"""
    exe_s = _build_win64(tmp_path, "s303_comp_strict", src_strict, compat=True)
    proc_s = _run_win64(exe_s)
    assert proc_s.returncode == 0, proc_s.stderr + proc_s.stdout
    assert proc_s.stdout.strip().splitlines() == [
        "EXC bad corrupt",
        "POW True True",
        "RND 3.46 1300.0",
        "CFG /opt/nova",
    ]

    src_compat = """
def main() -> None:
    b: dict[str, str | None] = {"a": "ok", "b": None}
    vis = {}
    for k, el in b.items():
        vis[k] = el is not None
    xs = []
    xs.append(10)
    print("INF", len(vis), 1 if vis["a"] else 0, xs[0])


if __name__ == "__main__":
    main()
"""
    exe_c = _build_win64(tmp_path, "s303_comp_inf", src_compat, compat=True)
    proc_c = _run_win64(exe_c)
    assert proc_c.returncode == 0, proc_c.stderr + proc_c.stdout
    assert proc_c.stdout.strip() == "INF 2 1 10"


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="FASM not available")
def test_stage303_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import math
import zlib


def main() -> None:
    ze: zlib.error = zlib.error("bad")
    print(ze.msg, math.pow(10.0, -1.0), round(3.456, 2))


if __name__ == "__main__":
    main()
"""
    _ir, emit_res = compile_to_asm(src, filename="s303_l64.py", target="linux64", sdk_path=SDK_DIR)
    assert "format ELF64" in emit_res.asm
    assert "_rt_groot_start" in emit_res.asm
    assert "_rt_gv_start" not in emit_res.asm
    entry = tmp_path / "s303_l64.py"
    elf = tmp_path / "s303_l64.elf"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        elf,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    data = res.assemble_result.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2
