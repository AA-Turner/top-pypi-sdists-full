"""Stage 206 tests: `Any` list `.remove()`/`.clear()`/`.reverse()` & ttk Check/Radio `command=`."""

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
def test_stage206_any_list_remove_and_check_radio_cmd_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
from typing import Any

class Dlg(tk.Toplevel):
    cb_ok: int
    rb_ok: int

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self._v = tk.BooleanVar(value=True)
        c = ttk.Checkbutton(self, text="All", variable=self._v, command=self._noop)
        r = ttk.Radiobutton(self, text="Opt", value="a", command=self._noop)
        self.cb_ok = 1 if c.cb_id > 0 else 0
        self.rb_ok = 1 if r.cb_id > 0 else 0

    def _noop(self) -> None:
        return

def edit_recent(xs: Any) -> int:
    xs.remove("b")
    xs.reverse()
    return len(xs)

def main() -> None:
    raw: list[str] = ["a", "b", "c"]
    n: int = edit_recent(raw)
    win = tk.Tk()
    dlg = Dlg(win)
    print(n, dlg.cb_ok, dlg.rb_ok)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s206_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2 1 1"


def test_stage206_strict_rejects_any_import() -> None:
    src = """
from typing import Any

def edit_recent(xs: Any) -> None:
    xs.remove("b")
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_any_remove.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage206_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any

def mutate(xs: Any) -> int:
    xs.remove("x")
    xs.reverse()
    return len(xs)

def main() -> None:
    print(mutate(["x", "y", "z"]))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s206_linux.py"
    elf = tmp_path / "s206_linux.elf"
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
