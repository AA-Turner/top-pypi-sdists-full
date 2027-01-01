"""Stage 139 tests: implicit None -> Optional[T] return, widget clipboard, Text.insert tags."""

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
def test_stage139_optional_implicit_return_and_widget_clipboard_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s139_all",
        """
import tkinter as tk
import customtkinter as ctk

def maybe_break(flag: bool):
    if flag:
        return "break"

def maybe_num(flag: bool):
    if not flag:
        return
    return 42

class EditorPanel(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master)
        self.txt = tk.Text(self)
        self.txt.insert("end", "def f():", "tok_kw")
        self.clipboard_clear()
        self.clipboard_append("ok")

def main() -> None:
    app = ctk.CTk()
    ed = EditorPanel(app)
    a = maybe_break(True)
    b = maybe_break(False)
    c = maybe_num(True)
    d = maybe_num(False)
    print(
        a if a is not None else "NONE",
        b if b is not None else "NONE",
        c if c is not None else -1,
        d if d is not None else -1,
        ed.clip_buf,
        ed.txt.get(),
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "break NONE 42 -1 ok def f():"


def test_stage139_strict_still_rejects_missing_return() -> None:
    with pytest.raises(CompileTypeError, match="may exit without returning"):
        compile_to_asm(
            """
def f(flag: bool) -> str:
    if flag:
        return "break"
""",
            filename="s139_strict.py",
            target="win64",
            compat=False,
        )


def test_stage139_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def handler(x: int):
    if x > 0:
        return "break"
    if x == 0:
        return

def main() -> None:
    r1 = handler(1)
    r2 = handler(0)
    r3 = handler(-1)
    print(
        r1 if r1 is not None else "-",
        r2 if r2 is not None else "-",
        r3 if r3 is not None else "-",
    )
"""
    py_path = tmp_path / "s139_l64.py"
    out_path = tmp_path / "s139_l64"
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
