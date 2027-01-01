"""Stage 221 tests: `Entry.insert(tk.INSERT)`, `config(image=...)` & local `cmd=w.yview`."""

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
def test_stage221_entry_insert_config_image_and_local_yview_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

class Dlg(tk.Toplevel):
    txt: str
    sb_arg: str

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self.txt = ""
        self.sb_arg = ""
        self._build_ui()

    def _build_ui(self) -> None:
        ent = ttk.Entry(self)
        ent.insert(tk.INSERT, "abc")
        self.txt = ent.get()
        lbl = ttk.Label(self, text="init")
        lbl.config(image="", text="ok")
        canvas = tk.Canvas(self, width=80, height=40)
        sb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=canvas.yview)
        self.sb_arg = sb.cb_arg
        self._dispatch_cb(sb.cb_id, sb.cb_arg)
        self.txt = self.txt + ":" + lbl.text

def main() -> None:
    win = tk.Tk()
    dlg = Dlg(win)
    print(dlg.txt, dlg.sb_arg)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s221_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "abc:ok 0"


def test_stage221_strict_rejects_str_for_int_insert_index() -> None:
    src = """
class EntryStub:
    def insert(self, index: int, text: str) -> None:
        return

def main() -> None:
    e = EntryStub()
    e.insert("insert", "abc")
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_entry_ins.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage221_linux64_entry_index_untouched(tmp_path: Path) -> None:
    src = """
class EntryStub:
    def insert(self, index: int, text: str) -> int:
        return index + len(text)

def main() -> None:
    e = EntryStub()
    print(e.insert(0, "ok"))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s221_linux.py"
    elf = tmp_path / "s221_linux.elf"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        elf,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size > 0
