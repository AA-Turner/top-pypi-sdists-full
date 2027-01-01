"""Stage 162 tests: `--compat` Ribbon `callbacks: dict[str, Callable]` defunctionalization."""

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
def test_stage162_ribbon_callbacks_defunctionalization_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s162_main",
        """
import tkinter as tk
from tkinter import ttk
from typing import Callable

class Ribbon(ttk.Frame):
    def __init__(self, parent: tk.Tk, callbacks: dict[str, Callable]) -> None:
        super().__init__(parent)
        self.callbacks = callbacks
        self.btns: list[ttk.Button] = []
        self._build()

    def _btn(
        self,
        parent: ttk.Frame,
        text: str = "",
        command: Callable | None = None,
    ) -> ttk.Button:
        b = ttk.Button(parent, text=text)
        self.btns.append(b)
        return b

    def _build(self) -> None:
        self._btn(self, text="Undo", command=self.callbacks.get("undo"))
        self._btn(self, text="Left", command=self.callbacks.get("align_left"))
        self._btn(
            self,
            text="Upper",
            command=lambda: self.callbacks.get("change_case", lambda c: None)("upper"),
        )
        key_val: str = "h1"
        self._btn(
            self,
            text="H1",
            command=lambda k=key_val: self.callbacks.get("apply_style", lambda s: None)(k),
        )
        self._btn(self, text="Zoom", command=lambda: self.callbacks.get("set_zoom")(150))

class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.log: str = ""
        callbacks = {
            "undo": self.act_undo,
            "align_left": lambda: self.act_align("left"),
            "change_case": self.act_case,
            "apply_style": self.act_style,
            "set_zoom": self.act_zoom,
        }
        self.ribbon = Ribbon(self, callbacks)

    def act_undo(self) -> None:
        self.log = self.log + "U"

    def act_align(self, mode: str) -> None:
        self.log = self.log + ":" + mode

    def act_case(self, mode: str) -> None:
        self.log = self.log + ":" + mode

    def act_style(self, st: str) -> None:
        self.log = self.log + ":" + st

    def act_zoom(self, pct: int) -> None:
        self.log = self.log + ":" + str(pct)

def main() -> None:
    app = App()
    app._dispatch_ribbon_0(app.ribbon.callbacks["undo"])
    app._dispatch_ribbon_0(app.ribbon.callbacks["align_left"])
    app.ribbon._dispatch_cb(1, "")
    app.ribbon._dispatch_cb(2, "h1")
    app.ribbon._dispatch_cb(3, "")
    print(app.log, len(app.ribbon.btns))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "U:left:upper:h1:150 5"


def test_stage162_strict_rejects_ribbon_callback_dict() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
from typing import Callable
class R:
    def __init__(self, cbs: dict[str, Callable]) -> None:
        self.cbs = cbs
""",
            filename="s162_strict.py",
            target="win64",
            compat=False,
        )


def test_stage162_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Panel:
    def __init__(self, cbs: dict[str, Callable]) -> None:
        self.cbs = cbs

    def trigger(self, name: str) -> None:
        self.cbs.get("inc")()

class Host:
    def __init__(self) -> None:
        self.n: int = 0
        cbs = {"inc": self.inc}
        self.p = Panel(cbs)

    def inc(self) -> None:
        self.n += 1

def main() -> None:
    h = Host()
    h.p.trigger("inc")
    print(h.n)
"""
    py_path = tmp_path / "s162_l64.py"
    out_path = tmp_path / "s162_l64"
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
