"""Stage 160 tests: `Var.trace_add_cb` and `--compat` `trace_add('write', lambda *a: ...)`."""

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
def test_stage160_trace_add_vararg_lambda_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s160_main",
        """
import tkinter as tk
from tkinter import ttk

class Editor(ttk.Frame):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self.cap = tk.StringVar(value="a")
        self.dec = tk.IntVar(value=2)
        self.flag = tk.BooleanVar(value=True)
        self.rate = tk.DoubleVar(value=1.5)
        self.hits: int = 0
        self.tid: str = self.cap.trace_add("write", lambda *a: self._on_change())
        self.dec.trace_add("write", lambda *a: self._on_change())
        self.flag.trace_add("write", lambda *a: self._on_change())
        self.rate.trace_add("write", lambda *a: self._on_change())

    def _on_change(self) -> None:
        self.hits += 1

def main() -> None:
    root = tk.Tk()
    ed = Editor(root)
    ed._dispatch_cb(ed.cap.trace_cbs[0], "")
    ed._dispatch_cb(ed.dec.trace_cbs[0], "")
    print(
        ed.tid,
        ed.cap.trace_modes[0],
        len(ed.cap.trace_cbs),
        len(ed.dec.trace_cbs),
        len(ed.flag.trace_cbs),
        len(ed.rate.trace_cbs),
        ed.hits,
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "trace_1 write 1 1 1 1 2"


def test_stage160_strict_and_used_vararg_rejected() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
import tkinter as tk
class D(tk.Toplevel):
    def __init__(self, m: tk.Tk) -> None:
        super().__init__(m)
        v = tk.StringVar()
        v.trace_add("write", lambda *a: self.destroy())
""",
            filename="s160_strict.py",
            target="win64",
            compat=False,
        )

    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
import tkinter as tk
class D(tk.Toplevel):
    def __init__(self, m: tk.Tk) -> None:
        super().__init__(m)
        v = tk.StringVar()
        v.trace_add("write", lambda *a: print(len(a)))
""",
            filename="s160_used.py",
            target="win64",
            compat=True,
        )


def test_stage160_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
class Var:
    trace_modes: list[str]
    trace_cbs: list[int]

    def __init__(self) -> None:
        self.trace_modes = []
        self.trace_cbs = []

    def trace_add_cb(self, mode: str, cb_id: int = 0) -> str:
        self.trace_modes.append(mode)
        self.trace_cbs.append(cb_id)
        return "trace_" + str(len(self.trace_cbs))

def main() -> None:
    v = Var()
    tid: str = v.trace_add_cb("write", 1)
    print(tid, len(v.trace_cbs))
"""
    py_path = tmp_path / "s160_l64.py"
    out_path = tmp_path / "s160_l64"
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
