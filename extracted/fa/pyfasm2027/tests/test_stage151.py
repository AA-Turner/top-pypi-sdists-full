"""Stage 151 tests: static `inspect.signature` lowering and `tk.Spinbox`/`ttk.Scale`."""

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
def test_stage151_inspect_signature_and_spinbox_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s151_inspect",
        """
import tkinter as tk
from tkinter import ttk
from typing import Callable

class NineArgDialog:
    def __init__(self, on_insert: Callable[..., None]) -> None:
        self.on_insert = on_insert

    def confirm(self, r: int, c: int) -> None:
        try:
            import inspect

            sig = inspect.signature(self.on_insert)
            if len(sig.parameters) >= 9:
                self.on_insert(r, c, "blue", True, "all", True, "std", "solid", 2)
            elif len(sig.parameters) >= 4:
                self.on_insert(r, c, "blue", True)
            else:
                self.on_insert(r, c)
        except ValueError:
            pass

class TwoArgDialog:
    def __init__(self, on_insert: Callable[..., None]) -> None:
        self.on_insert = on_insert

    def confirm(self, r: int, c: int) -> None:
        from inspect import signature as get_sig

        sig = get_sig(self.on_insert)
        if len(sig.parameters) >= 9:
            self.on_insert(r, c, "x", True, "all", True, "std", "solid", 2)
        elif len(sig.parameters) >= 3:
            self.on_insert(r, c, "x")
        else:
            self.on_insert(r, c)

class App:
    def __init__(self) -> None:
        self.last: str = ""

    def run(self) -> None:
        def _insert_nine(
            r: int,
            c: int,
            style: str = "a",
            hdr: bool = False,
            brd: str = "none",
            grid: bool = False,
            kind: str = "s",
            btype: str = "s",
            bw: int = 1,
        ) -> None:
            self.last = f"{r}x{c}:{style}:{hdr}:{brd}:{grid}:{kind}:{btype}:{bw}"

        def _insert_two(r: int, c: int) -> None:
            self.last = f"two:{r}x{c}"

        d9 = NineArgDialog(on_insert=_insert_nine)
        d9.confirm(3, 4)
        print(self.last)

        d2 = TwoArgDialog(on_insert=_insert_two)
        d2.confirm(5, 6)
        print(self.last)

        sp = tk.Spinbox(None, from_=1, to=10, width=4)
        sp.delete(0, tk.END)
        sp.insert(0, "7")
        sc = ttk.Scale(None, from_=0.0, to=200.0, value=125.0)
        print(sp.get(), int(sc.get()), tk.GROOVE, tk.RIDGE, tk.SOLID, tk.INSERT)

def main() -> None:
    app = App()
    app.run()

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "3x4:blue:True:all:True:std:solid:2",
        "two:5x6",
        "7 125 groove ridge solid insert",
    ]


def test_stage151_strict_and_unsupported_inspect_rejected() -> None:
    src_sig = """
def target(a: int, b: int) -> int:
    return a + b

def check() -> int:
    import inspect
    sig = inspect.signature(target)
    return len(sig.parameters)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(src_sig, filename="s151_strict.py", target="win64", compat=False)

    src_getsource = """
def target(a: int) -> int:
    return a

def check() -> str:
    import inspect
    return inspect.getsource(target)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(src_getsource, filename="s151_bad.py", target="win64", compat=True)


def test_stage151_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Runner:
    def __init__(self, fn: Callable[..., None]) -> None:
        self.fn = fn

    def go(self, a: int, b: int) -> None:
        import inspect
        sig = inspect.signature(self.fn)
        if len(sig.parameters) >= 4:
            self.fn(a, b, "ok", 9)
        else:
            self.fn(a, b)

def cb4(a: int, b: int, s: str, n: int) -> None:
    print(a, b, s, n)

def main() -> None:
    r = Runner(cb4)
    r.go(1, 2)
"""
    py_path = tmp_path / "s151_l64.py"
    out_path = tmp_path / "s151_l64"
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
