"""Stage 161 tests: `--compat` `ttk.Button`/`Menubutton(parent, **kwargs)` & `.pack(**pk)`."""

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
def test_stage161_ttk_kwargs_dict_calls_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s161_main",
        """
import tkinter as tk
from tkinter import ttk
from typing import Any

class Ribbon(ttk.Frame):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)

    def make_btn(
        self,
        parent: ttk.Frame,
        text: str = "",
        width: int | None = None,
        side: str | None = None,
        fill: str | None = None,
        padx: int = 2,
        pady: int = 3,
    ) -> ttk.Button:
        kwargs: dict[str, Any] = {}
        if width is not None:
            kwargs["width"] = width
        if text:
            kwargs["text"] = text
        btn = ttk.Button(parent, **kwargs)
        pack_kwargs: dict[str, Any] = {"padx": padx, "pady": pady}
        if side is not None:
            pack_kwargs["side"] = side
        if fill is not None:
            pack_kwargs["fill"] = fill
        btn.pack(**pack_kwargs)
        return btn

    def make_mbtn(
        self,
        parent: ttk.Frame,
        text: str = "",
        width: int | None = None,
        side: str = "left",
        padx: int = 1,
        pady: int = 1,
    ) -> ttk.Menubutton:
        kwargs: dict[str, Any] = {}
        if width is not None:
            kwargs["width"] = width
        if text:
            kwargs["text"] = text
        mbtn = ttk.Menubutton(parent, **kwargs)
        pack_kwargs: dict[str, Any] = {"side": side, "padx": padx, "pady": pady}
        mbtn.pack(**pack_kwargs)
        return mbtn

def main() -> None:
    root = tk.Tk()
    rib = Ribbon(root)
    b1 = rib.make_btn(rib, text="Save", width=42, side="left")
    b2 = rib.make_btn(rib, text="Load")
    mb = rib.make_mbtn(rib, text="File", width=30)
    print(b1.text, b1.req_w, b2.text, b2.req_w, mb.text, mb.req_w)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "Save 42 Load 0 File 30"


def test_stage161_strict_and_arbitrary_kwargs_rejected() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
import tkinter as tk
from tkinter import ttk
from typing import Any
def mk(p: tk.Widget, text: str) -> ttk.Button:
    kw: dict[str, Any] = {"text": text}
    return ttk.Button(p, **kw)
""",
            filename="s161_strict.py",
            target="win64",
            compat=False,
        )

    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
def foo(a: int = 1) -> int:
    return a
def bar(kw: dict[str, int]) -> int:
    return foo(**kw)
""",
            filename="s161_arb.py",
            target="win64",
            compat=True,
        )


def test_stage161_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    print("ok")
"""
    py_path = tmp_path / "s161_l64.py"
    out_path = tmp_path / "s161_l64"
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
