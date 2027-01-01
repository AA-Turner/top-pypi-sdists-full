"""Stage 225 tests: `Canvas.create_text(justify=...)` & `ttk.Combobox(IntVar, list[int])`."""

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
def test_stage225_create_text_justify_and_combobox_intvar_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    root = tk.Tk()
    cv = tk.Canvas(root, width=160, height=180)
    tid = cv.create_text(
        80, 160, text="hi", font=("Segoe UI", 7, "italic"), fill="#0284c7", justify=tk.CENTER
    )
    sv = tk.IntVar(value=10)
    sizes = [8, 10, 12]
    cb = ttk.Combobox(root, textvariable=sv, values=sizes, state="readonly", width=5)
    cb.current(2)
    print(tid, sv.get(), cb.get())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s225_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 12 12"


def test_stage225_strict_rejects_intvar_for_combobox_textvariable() -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    r = tk.Tk()
    _cb = ttk.Combobox(r, textvariable=tk.IntVar(value=10), values=["10"])

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage225_linux64_combobox_and_canvas_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    r = tk.Tk()
    cv = tk.Canvas(r, width=100, height=100)
    _t = cv.create_text(10, 10, text="ok", justify=tk.LEFT)
    v = tk.IntVar(value=8)
    cb = ttk.Combobox(r, textvariable=v, values=[8, 12])
    print(cb.get())

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s225_linux64.py"
    elf = tmp_path / "s225_linux64"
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
