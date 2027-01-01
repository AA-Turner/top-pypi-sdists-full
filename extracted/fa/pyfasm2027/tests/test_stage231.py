"""Stage 231 tests: `after_cancel`, `wm_*`, `attributes`, and `tree.delete(*items)`."""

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
def test_stage231_tooltip_and_treeview_starred_delete_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    root = tk.Tk()
    lbl = tk.Label(root, text="tip")
    lbl.after_cancel("1")
    tw = tk.Toplevel(lbl)
    tw.wm_overrideredirect(True)
    tw.wm_geometry("+12+34")
    tw.attributes("-topmost", True)
    tv = ttk.Treeview(root, columns=("k",), show="headings")
    tv.insert("", tk.END, values=("a",))
    tv.insert("", tk.END, values=("b",))
    before = len(tv.get_children())
    tv.delete(*tv.get_children())
    after = len(tv.get_children())
    print(before, after, tw.geom)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s231_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2 0 +12+34"


def test_stage231_strict_rejects_starred_list_call() -> None:
    src = """
def take(x: str) -> None:
    print(x)

def main() -> None:
    xs: list[str] = ["a"]
    take(*xs)

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage231_linux64_tooltip_and_delete_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    r = tk.Tk()
    lbl = tk.Label(r, text="ok")
    lbl.after_cancel("0")
    tv = ttk.Treeview(r, columns=("a",), show="headings")
    tv.insert("", tk.END, values=("x",))
    tv.delete(*tv.get_children())
    print(len(tv.get_children()))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s231_linux64.py"
    elf = tmp_path / "s231_linux64"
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
