"""Stage 224 tests: `tk.Spinbox` & `ttk.Spinbox` `textvariable=IntVar`, `cb_id`, `cb_arg`, `to_`."""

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
def test_stage224_spinbox_intvar_and_cb_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

class Dlg(tk.Toplevel):
    hits: int

    def __init__(self, parent: tk.Tk) -> None:
        super().__init__(parent)
        self.hits = 0
        self.v1 = tk.IntVar(value=3)
        self.v2 = tk.IntVar(value=25)
        self.s1 = tk.Spinbox(
            self,
            from_=1,
            to=99,
            width=5,
            textvariable=self.v1,
            command=self._on_spin,
        )
        self.s2 = ttk.Spinbox(
            self,
            from_=20,
            to_=1600,
            width=8,
            textvariable=self.v2,
            command=self._on_spin,
        )

    def _on_spin(self) -> None:
        self.hits += 1

def main() -> None:
    root = tk.Tk()
    d = Dlg(root)
    d._dispatch_cb(d.s1.cb_id, d.s1.cb_arg)
    d._dispatch_cb(d.s2.cb_id, d.s2.cb_arg)
    print(d.v1.get(), int(d.s2.to_val), d.hits)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s224_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "3 1600 2"


def test_stage224_strict_rejects_str_for_spinbox_intvar() -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    r = tk.Tk()
    _s = ttk.Spinbox(r, textvariable=tk.StringVar(value="bad"))

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage224_linux64_spinbox_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    r = tk.Tk()
    v = tk.IntVar(value=5)
    s = ttk.Spinbox(r, from_=0, to_=50, textvariable=v)
    print(int(s.to_val), v.get())

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s224_linux64.py"
    elf = tmp_path / "s224_linux64"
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
