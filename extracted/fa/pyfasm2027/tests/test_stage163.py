"""Stage 163 tests: imported-module ribbon defunctionalization & helper `.bind` lambdas."""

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


def _build_and_run_dir(
    tmp_path: Path,
    name: str,
    files: dict[str, str],
    *,
    compat: bool = True,
) -> subprocess.CompletedProcess[str]:
    for rel, content in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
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


_MOD_WIDGETS = """
import tkinter as tk
from tkinter import ttk
from typing import Callable

class MyRibbon(ttk.Frame):
    def __init__(self, parent: tk.Tk, callbacks: dict[str, Callable]) -> None:
        super().__init__(parent)
        self.callbacks = callbacks
        self.pick_color("#123456")

    def pick_color(self, c: str) -> None:
        self.callbacks.get("set_color", lambda x: None)(c)

class CellEditor:
    def __init__(self, parent: tk.Tk) -> None:
        self.cancelled: int = 0
        self._entry = tk.Entry(parent)
        self._entry.bind("<Escape>", lambda e: self.cancel())

    def cancel(self) -> None:
        self.cancelled += 1
"""

_MOD_APP = """
import tkinter as tk
from app_widgets import CellEditor, MyRibbon

class Viewer(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.last_color: str = ""
        callbacks = {
            "set_color": self.action_set_color,
        }
        self.ribbon = MyRibbon(self, callbacks)
        self.editor = CellEditor(self)

    def action_set_color(self, color: str) -> None:
        self.last_color = color
"""


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage163_imported_ribbon_and_helper_bind_win64(tmp_path: Path) -> None:
    proc = _build_and_run_dir(
        tmp_path,
        "s163_main",
        {
            "app_widgets.py": _MOD_WIDGETS,
            "app_gui.py": _MOD_APP,
            "s163_main.py": """
from app_gui import Viewer

def main() -> None:
    v = Viewer()
    v.editor._dispatch_cb(1, "")
    print(v.last_color, v.editor.cancelled)

if __name__ == "__main__":
    main()
""",
        },
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "#123456 1"


def test_stage163_strict_rejects_helper_bind_lambda() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
import tkinter as tk
class Helper:
    def __init__(self, p: tk.Tk) -> None:
        self.e = tk.Entry(p)
        self.e.bind("<Escape>", lambda e: self.cancel())
    def cancel(self) -> None:
        return
""",
            filename="s163_strict.py",
            target="win64",
            compat=False,
        )


def test_stage163_linux64_cross_compile(tmp_path: Path) -> None:
    (tmp_path / "l64_w.py").write_text(
        """
from typing import Callable
class Rib:
    def __init__(self, cbs: dict[str, Callable]) -> None:
        self.cbs = cbs
    def fire(self, v: str) -> None:
        self.cbs.get("go", lambda x: None)(v)
""",
        encoding="utf-8",
    )
    src = """
from l64_w import Rib
class App:
    def __init__(self) -> None:
        self.val: str = ""
        cbs = {"go": self.on_go}
        self.r = Rib(cbs)
    def on_go(self, s: str) -> None:
        self.val = s
def main() -> None:
    a = App()
    a.r.fire("ok")
    print(a.val)
"""
    py_path = tmp_path / "s163_l64.py"
    out_path = tmp_path / "s163_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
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
