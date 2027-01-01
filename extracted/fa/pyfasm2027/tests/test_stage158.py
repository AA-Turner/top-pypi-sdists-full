"""Stage 158 tests: starred `GeneratorExp` in `min`/`max`, `math.prod(gen)`, & ttk/tk lambdas."""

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
def test_stage158_genexp_and_ttk_command_lambda_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s158_main",
        """
import math
import tkinter as tk
from tkinter import ttk

class Panel(ttk.Frame):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self.log: str = ""
        self.btn_prev = ttk.Button(
            self, text="Prev", command=lambda: self._do_find(forward=False)
        )
        self.btn_next = tk.Button(
            self, text="Next", command=lambda: self._do_find(forward=True)
        )
        self.mnu = tk.Menu(self)
        p_val: str = "doc.docx"
        self.mnu.add_command(label="Open", command=lambda p=p_val: self._open_file(p))

    def _do_find(self, forward: bool) -> None:
        self.log = self.log + ("F" if forward else "B")

    def _open_file(self, path: str) -> None:
        self.log = self.log + ":" + path

def main() -> None:
    root = tk.Tk()
    p = Panel(root)
    p._dispatch_cb(p.btn_prev.cb_id, p.btn_prev.cb_arg)
    p._dispatch_cb(p.btn_next.cb_id, p.btn_next.cb_arg)
    p._dispatch_cb(3, "doc.docx")
    base_vals: list[int] = [1, 2, 3, 4, 5]
    ranges: list[list[int]] = [[1, 2, 3, 4], [1, 2, 3]]
    mn: int = min(len(base_vals), *(len(r) for r in ranges))
    mx: int = max(2, *(len(r) * 2 for r in ranges))
    pr: int = int(math.prod(float(x) for x in [2, 3, 4]))
    print(p.log, mn, mx, pr)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "BF:doc.docx 3 8 24"


def test_stage158_strict_rejects_starred_genexp() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
def f(a: int, xs: list[list[int]]) -> int:
    return min(a, *(len(r) for r in xs))
""",
            filename="s158_strict.py",
            target="win64",
            compat=False,
        )


def test_stage158_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import math

def main() -> None:
    ranges: list[list[int]] = [[1, 2, 3], [4, 5]]
    mn: int = min(10, *(len(r) for r in ranges))
    pr: int = int(math.prod(float(x) for x in [2, 5]))
    print(mn, pr)
"""
    py_path = tmp_path / "s158_l64.py"
    out_path = tmp_path / "s158_l64"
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
