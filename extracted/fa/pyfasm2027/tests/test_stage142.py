"""Stage 142 tests: CTkFont cget, exact Any isinstance(Cls), Any->tuple, font widening."""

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
def test_stage142_ctkfont_isinstance_any_tuple_and_font_widening(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s142_all",
        """
from typing import Any
import tkinter as tk
import customtkinter as ctk

class Alpha:
    def __init__(self, tag: str) -> None:
        self.tag = tag

class Beta:
    def __init__(self, n: int) -> None:
        self.n = n

class Base:
    def kind(self) -> str:
        return "base"

class Sub(Base):
    def kind(self) -> str:
        return "sub"

class FontBox(tk.Text):
    def __init__(self, master: Any, font: Any = ("Segoe UI", 12)) -> None:
        if isinstance(font, ctk.CTkFont):
            f_family = font.cget("family")
            f_size = font.cget("size")
            f_weight = font.cget("weight")
            f_slant = font.cget("slant")
            font_spec = (f_family, f_size)
            if f_weight and f_weight != "normal":
                font_spec = (f_family, f_size, f_weight)
            elif f_slant and f_slant != "roman":
                font_spec = (f_family, f_size, f_slant)
        else:
            font_spec = font
        self.font_spec = font_spec

def describe(x: Any) -> str:
    if isinstance(x, Alpha):
        return "A:" + x.tag
    if isinstance(x, Sub):
        return "SUB"
    if isinstance(x, Base):
        return "BASE"
    if isinstance(x, Beta):
        return "B:" + str(x.n)
    return "OTHER"

def main() -> None:
    cf = ctk.CTkFont(size=14, weight="bold", family="Consolas", slant="italic")
    b1 = FontBox(None, cf)
    b2 = FontBox(None)
    b3 = FontBox(None, font=("Arial", 10))
    t_any: Any = ("Mono", 11, "italic")
    t3: tuple[str, int, str] = t_any
    print(
        cf.cget("family"),
        cf.cget("size"),
        cf.cget("weight"),
        cf.cget("slant"),
        b1.font_spec[0],
        b1.font_spec[1],
        b1.font_spec[2],
        b2.font_spec[0],
        b2.font_spec[1],
        b2.font_spec[2],
        b3.font_spec[0],
        b3.font_spec[1],
        b3.font_spec[2],
        t3[0],
        t3[1],
        t3[2],
        describe(Alpha("ok")),
        describe(Beta(7)),
        describe(Base()),
        describe(Sub()),
        describe("txt"),
        describe(42),
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert (
        proc.stdout.strip()
        == "Consolas 14 bold italic Consolas 14 bold Segoe UI 12 normal Arial 10 normal "
        "Mono 11 italic A:ok B:7 BASE SUB OTHER OTHER"
    )

    proc_bad = _build_and_run(
        tmp_path,
        "s142_bad_tup",
        """
from typing import Any

def main() -> None:
    t_any: Any = ("Mono", 11)
    t3: tuple[str, int, str] = t_any
    print(t3[0])

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc_bad.returncode == 43


def test_stage142_strict_rejects_mixed_tuple_and_any() -> None:
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            """
def main() -> None:
    x: tuple[str, int] = ("a", 1)
    x = ("a", 1, "bold")
""",
            filename="s142_strict_tup.py",
            target="win64",
            compat=False,
        )
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
from typing import Any

def f(x: Any) -> int:
    return 1
""",
            filename="s142_strict_any.py",
            target="win64",
            compat=False,
        )


def test_stage142_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any

class One:
    def __init__(self, v: int) -> None:
        self.v = v

class Two:
    def __init__(self, s: str) -> None:
        self.s = s

def check(x: Any) -> int:
    if isinstance(x, One):
        return x.v
    return 0

def main() -> None:
    t_any: Any = ("A", 9, "bold")
    t3: tuple[str, int, str] = t_any
    print(check(One(5)), check(Two("x")), t3[0], t3[1], t3[2])
"""
    py_path = tmp_path / "s142_l64.py"
    out_path = tmp_path / "s142_l64"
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
