"""Stage 236 tests: `ttk.Menubutton.menu` and `--compat` `mbtn["menu"] = menu`."""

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
def test_stage236_menubutton_menu_subscript_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    root = tk.Tk()
    mb = ttk.Menubutton(root, text="More")
    menu = tk.Menu(mb, tearoff=0)
    mb["menu"] = menu
    print(mb.text, mb.menu is not None)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s236_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "More True"


def test_stage236_strict_rejects_menubutton_subscript() -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    r = tk.Tk()
    mb = ttk.Menubutton(r, text="M")
    m = tk.Menu(mb, tearoff=0)
    mb["menu"] = m

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage236_linux64_menubutton_menu_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    r = tk.Tk()
    mb = ttk.Menubutton(r, text="M")
    m = tk.Menu(mb, tearoff=0)
    mb["menu"] = m

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s236_linux64.py"
    elf = tmp_path / "s236_linux64"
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
