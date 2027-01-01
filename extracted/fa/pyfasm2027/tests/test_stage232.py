"""Stage 232 tests: `tk.Label(background/foreground)` & `ttk.Button(state=...)`."""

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
def test_stage232_label_bg_fg_and_button_state_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    root = tk.Tk()
    lbl = tk.Label(root, text="tip", background="#1e293b", foreground="#ffffff")
    btn = ttk.Button(root, text="Insert", state="disabled")
    print(lbl.fg_color[0], lbl.text_color[0], btn.text)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s232_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "#1e293b #ffffff Insert"


def test_stage232_strict_rejects_unknown_button_kwarg() -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    r = tk.Tk()
    _b = ttk.Button(r, text="X", nonexistent_opt="bad")

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage232_linux64_label_and_button_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    r = tk.Tk()
    _l = tk.Label(r, text="ok", background="#000000", foreground="#ffffff")
    _b = ttk.Button(r, text="Go", state="normal")

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s232_linux64.py"
    elf = tmp_path / "s232_linux64"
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
