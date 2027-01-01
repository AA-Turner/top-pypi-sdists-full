"""Stage 209 tests: `h_probe` `compat` flag & `lambda: [f(), g()]` callback unrolling."""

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
def test_stage209_helper_field_compat_and_list_lambda_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

class Dlg(tk.Toplevel):
    marked: int
    btn_cid: int

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self.marked = 0
        self.btn_cid = 0
        self._build_ui()
        self.txt_query.focus_set()
        self._dispatch_cb(self.btn_cid, "")

    def _build_ui(self) -> None:
        row = ttk.Frame(self)
        self.txt_query = ttk.Entry(row, font=("Segoe UI", 10))
        btn = ttk.Button(
            row,
            text="Sort",
            command=lambda: [self._mark(), self.destroy()],
        )
        self.btn_cid = btn.cb_id

    def _mark(self) -> None:
        self.marked = 42

def main() -> None:
    win = tk.Tk()
    dlg = Dlg(win)
    print(dlg.txt_query.font.size, dlg.marked, 1 if dlg.destroyed else 0)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s209_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "10 42 1"


def test_stage209_strict_still_rejects_none_list_elements() -> None:
    src = """
def noop() -> None:
    return

def main() -> None:
    [noop(), noop()]
"""
    with pytest.raises(CompileTypeError, match="List elements cannot have type None"):
        compile_to_asm(
            src,
            filename="strict_none_list.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage209_linux64_helper_compat_field(tmp_path: Path) -> None:
    src = """
class Box:
    def __init__(self) -> None:
        self._setup()
        print(len(self.xs))

    def _setup(self) -> None:
        raw: dict[str, int] = {"a": 1, "b": 2}
        self.xs = list(raw.keys())

def main() -> None:
    Box()

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s209_linux.py"
    elf = tmp_path / "s209_linux.elf"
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
