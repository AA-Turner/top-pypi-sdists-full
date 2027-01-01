"""Stage 203 tests: `expand_import_guards` `handler.name` & font-tuple -> `CTkFont` coerce."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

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
def test_stage203_import_guard_err_name_and_ctkfont_coerce_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

class Cfg:
    FONT = ("Segoe UI", 10)
    FONT_BOLD = ("Segoe UI", 12, "bold")

def main() -> None:
    msg: str = "OK"
    try:
        import _nonexistent_optional_pdf_lib_s203
        msg = "FOUND"
    except Exception as e:
        msg = f"ERR:{e}"
    win = tk.Tk()
    l1 = ttk.Label(win, text="A", font=Cfg.FONT)
    l2 = ttk.Label(win, text="B", font=Cfg.FONT_BOLD)
    print(msg, l1.font.size, l1.font.weight, l2.font.size, l2.font.weight, l2.font.family)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s203_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "ERR:ModuleNotFoundError 10 normal 12 bold Segoe UI"


def test_stage203_strict_rejects_tuple_for_ctkfont() -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    win = tk.Tk()
    lbl = ttk.Label(win, text="Hi", font=("Segoe UI", 10, "bold"))
    print(lbl.text)
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_ctkfont_tuple.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage203_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    msg: str = "OK"
    try:
        import _nonexistent_optional_pdf_lib_s203
        msg = "FOUND"
    except Exception as e:
        msg = f"ERR:{e}"
    print(msg)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s203_linux.py"
    elf = tmp_path / "s203_linux.elf"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        elf,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size > 0
