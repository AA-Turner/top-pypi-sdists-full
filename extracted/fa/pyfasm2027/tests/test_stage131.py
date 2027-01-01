"""Stage 131 tests: .bind() tk.Event tree-shake/infer, CTk widget lambdas, user mod_* hoisting."""

from __future__ import annotations

import ast
import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError
from pyfasmc.frontend.compat import normalize_compat_ast
from pyfasmc.frontend.compat_infer import infer_compat_annotations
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


def test_stage131_bind_tree_shake_and_infer_event(tmp_path: Path) -> None:
    """Tree-shaker keeps `_tk_event.Event` and compat_infer annotates `.bind()` handler `event`."""
    py_path = tmp_path / "s131_bind_infer.py"
    src = """
import customtkinter as ctk

class Widget(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master)
        self.bind("<Button-3>", self.show_menu)
        self.bind("<Enter>", self.on_enter)

    def show_menu(self, event):
        return event.x_root + event.y_root

    def on_enter(self, event=None):
        if event is not None:
            return event.delta
        return 0

def main() -> None:
    root: ctk.CTk = ctk.CTk()
    w: Widget = Widget(root)
    print(w.show_menu(ctk.Event(x_root=1, y_root=2)))
"""
    py_path.write_text(src, encoding="utf-8")
    merged = merge_local_imports(
        ast.parse(src, filename=str(py_path)),
        filename=str(py_path),
        base_dir=tmp_path,
        compat=True,
    )
    tree = normalize_compat_ast(merged.tree)
    infer_compat_annotations(tree)
    cls_names = [n.name for n in tree.body if isinstance(n, ast.ClassDef)]
    assert "mod__tk_event__Event" in cls_names or "mod_tkinter__Event" in cls_names
    widget_cls = next(
        n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Widget"
    )
    methods = {
        m.name: m for m in widget_cls.body if isinstance(m, ast.FunctionDef)
    }
    show_ann = methods["show_menu"].args.args[1].annotation
    enter_ann = methods["on_enter"].args.args[1].annotation
    assert show_ann is not None and "Event" in ast.unparse(show_ann)
    assert enter_ann is not None and "Event" in ast.unparse(enter_ann)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage131_ctk_widget_lambdas_menu_and_mod_lock_hoist_win64(tmp_path: Path) -> None:
    (tmp_path / "shared_state.py").write_text(
        """
import threading

class SharedRegistry:
    _lock = threading.Lock()
    _count = 0

    @classmethod
    def bump(cls) -> int:
        with cls._lock:
            cls._count += 1
            return cls._count
""",
        encoding="utf-8",
    )
    proc = _build_and_run(
        tmp_path,
        "s131_all",
        """
import tkinter as tk
import customtkinter as ctk
from shared_state import SharedRegistry

class Panel(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master)
        self.seen: int = 0
        self.note: str = ""
        self.txt: tk.Text = tk.Text(self)
        self.bind_all("<Control-k>", lambda e: self.mark("ctrlk"))
        url: str = "https://example.com"
        self.txt.tag_bind("lnk", "<Button-1>", lambda e, u=url: self.mark(u))
        self.txt.tag_bind("lnk", "<Enter>", lambda e: self.configure(cursor="hand2"))
        self.after(100, lambda: self.mark("tick"))

    def mark(self, s: str) -> None:
        self.note = s

    def _on_menu(self, event):
        menu = tk.Menu(self.txt, tearoff=0)
        menu.tk_popup(event.x_root, event.y_root)
        menu.grab_release()
        self.seen = event.x_root + event.y_root

    def _on_enter(self, event=None):
        if event is not None:
            self.seen = self.seen + event.delta

def main() -> None:
    app: ctk.CTk = ctk.CTk()
    p: Panel = Panel(app)
    p._on_menu(tk.Event(x_root=12, y_root=30))
    p._on_enter(tk.Event(delta=120))
    p._dispatch_cb(1, "")
    first: str = p.note
    p._dispatch_cb(2, "https://example.com")
    second: str = p.note
    p._dispatch_cb(4, "")
    print(p.seen, first, second, p.note, SharedRegistry.bump(), SharedRegistry.bump())

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "162 ctrlk https://example.com tick 1 2"


def test_stage131_strict_mode_unchanged() -> None:
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(
            """
def _on_click(event):
    print(event)
""",
            filename="s131_strict_ev.py",
            target="win64",
            compat=False,
        )
    with pytest.raises(UnsupportedFeatureError, match="Lambda"):
        compile_to_asm(
            """
def main() -> None:
    print(lambda e: 1)
""",
            filename="s131_strict_lam.py",
            target="win64",
            compat=False,
        )


def test_stage131_linux64_cross_compile(tmp_path: Path) -> None:
    (tmp_path / "l64_reg.py").write_text(
        """
import threading

class Reg:
    _lock = threading.Lock()
    _n = 0

    @classmethod
    def inc(cls) -> int:
        with cls._lock:
            cls._n += 1
            return cls._n
""",
        encoding="utf-8",
    )
    src = """
from _tk_event import Event
from l64_reg import Reg

def main() -> None:
    ev: Event = Event(x_root=5, y_root=7)
    print(ev.x_root, ev.y_root, Reg.inc())
"""
    py_path = tmp_path / "s131_l64.py"
    out_path = tmp_path / "s131_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        lib_paths=(tmp_path,),
        compat=True,
    )
    assert "mod_l64_reg__Reg" in emit_res.asm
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
