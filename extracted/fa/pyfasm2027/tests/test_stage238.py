"""Stage 238 tests: ribbon `float` loop capture & `functools.partial` command dispatch."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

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
def test_stage238_ribbon_float_loop_and_partial_cb_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from functools import partial
from tkinter import ttk
from typing import Callable

class Ribbon(ttk.Frame):
    def __init__(self, master: tk.Tk, callbacks: dict[str, Callable]) -> None:
        super().__init__(master)
        self.callbacks = callbacks
        self.selected: str = ""
        self._build_ui()

    def _build_ui(self) -> None:
        m = tk.Menu(self, tearoff=0)
        for sp in [1.0, 1.5, 2.0]:
            m.add_command(
                label=str(sp),
                command=lambda s=sp: self.callbacks.get("set_spacing", lambda v: None)(s),
            )
        m.add_command(
            label="SUM",
            command=partial(self.callbacks.get("insert_fx"), "=SUM("),
        )
        btn = ttk.Button(self, text="Tab", command=partial(self._select, "Sheet1"))
        self.tab_btn = btn
        self.chk_btn = ttk.Checkbutton(
            self, text="Bar", command=self.callbacks.get("toggle_bar")
        )

    def _select(self, name: str) -> None:
        self.selected = name

class App(tk.Tk):
    spacing: float
    fx: str
    bar_toggled: bool

    def __init__(self) -> None:
        super().__init__()
        self.spacing = 0.0
        self.fx = ""
        self.bar_toggled = False
        callbacks = {
            "set_spacing": self.action_set_spacing,
            "insert_fx": self._insert_fx,
            "toggle_bar": self.toggle_bar,
        }
        self.ribbon = Ribbon(self, callbacks)

    def action_set_spacing(self, spacing: float) -> None:
        self.spacing = spacing

    def _insert_fx(self, prefix: str) -> None:
        self.fx = prefix

    def toggle_bar(self) -> None:
        self.bar_toggled = True

def main() -> None:
    app = App()
    app.ribbon._dispatch_cb(2, "1.5")
    app.ribbon._dispatch_cb(4, "=SUM(")
    app.ribbon._dispatch_cb(app.ribbon.tab_btn.cb_id, app.ribbon.tab_btn.cb_arg)
    app.ribbon._dispatch_cb(app.ribbon.chk_btn.cb_id, "")
    print(app.spacing, app.fx, app.ribbon.selected, app.bar_toggled)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s238_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1.5 =SUM( Sheet1 True"


def test_stage238_strict_rejects_partial_button_command() -> None:
    src = """
import tkinter as tk
from functools import partial
from tkinter import ttk

class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        _b = ttk.Button(self, text="Tab", command=partial(self._select, "S1"))

    def _select(self, name: str) -> None:
        print(name)

def main() -> None:
    _a = App()

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage238_linux64_ribbon_float_and_partial_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from functools import partial
from tkinter import ttk
from typing import Callable

class Ribbon(ttk.Frame):
    def __init__(self, master: tk.Tk, callbacks: dict[str, Callable]) -> None:
        super().__init__(master)
        self.callbacks = callbacks
        self._build_ui()

    def _build_ui(self) -> None:
        m = tk.Menu(self, tearoff=0)
        for sp in [1.0, 1.5]:
            m.add_command(
                label=str(sp),
                command=lambda s=sp: self.callbacks.get("set_spacing", lambda v: None)(s),
            )
        m.add_command(
            label="SUM",
            command=partial(self.callbacks.get("insert_fx"), "=SUM("),
        )
        _b = ttk.Button(self, text="Tab", command=partial(self._sel, "Sheet1"))
        _c = ttk.Checkbutton(self, text="Bar", command=self.callbacks.get("toggle_bar"))

    def _sel(self, name: str) -> None:
        print(name)

class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        callbacks = {
            "set_spacing": self.set_sp,
            "insert_fx": self.ins_fx,
            "toggle_bar": self.toggle_bar,
        }
        self.ribbon = Ribbon(self, callbacks)

    def set_sp(self, spacing: float) -> None:
        print(spacing)

    def ins_fx(self, prefix: str) -> None:
        print(prefix)

    def toggle_bar(self) -> None:
        print("bar")

def main() -> None:
    _a = App()

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s238_linux64.py"
    elf = tmp_path / "s238_linux64"
    entry.write_text(src, encoding="utf-8")
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        build_file(
            entry,
            elf,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=True,
        )
