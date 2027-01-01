"""Stage 148 tests: CTk color-var pair normalization across if/elif/else & str module consts."""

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
def test_stage148_ctk_color_if_else_and_str_const_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s148_colors",
        """
from typing import Any
import customtkinter as ctk

COLOR_OK = "#10b981"
COLOR_TAG = ("#e2e8f0", "#334155")
COLOR_MUTED = ("#64748b", "#94a3b8")

def badge(root: ctk.CTk, ok: bool, n: int) -> tuple[str, str]:
    if ok:
        bg = COLOR_OK
        fg = "#ffffff"
    elif n > 0:
        bg = COLOR_TAG
        fg = COLOR_TAG
    else:
        bg = COLOR_MUTED
        fg = COLOR_MUTED
    lbl = ctk.CTkLabel(root, text=str(n), fg_color=bg, text_color=fg)
    return (lbl.fg_color[0], lbl.text_color[1])

def main() -> None:
    root = ctk.CTk()
    a = badge(root, True, 3)
    b = badge(root, False, 2)
    c = badge(root, False, 0)
    tags_a: Any = ["a", "b", "c", "d"]
    s_a: Any = "hello"
    t_a: Any = (10, 20, 30)
    print(
        a[0], a[1], b[0], b[1], c[0], c[1],
        len(tags_a[:2]), tags_a[1:3][1], s_a[:3], t_a[1:][0],
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "#10b981 #ffffff #e2e8f0 #334155 #64748b #94a3b8 2 c hel 20"

    proc_bad = _build_and_run(
        tmp_path,
        "s148_bad_slc",
        """
from typing import Any

def main() -> None:
    x: Any = 42
    print(x[:1])

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc_bad.returncode == 43


def test_stage148_strict_rejects_mixed_str_and_tuple() -> None:
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            """
def f(flag: bool) -> str:
    if flag:
        c = "#10b981"
    else:
        c = ("#1", "#2")
    return c
""",
            filename="s148_strict.py",
            target="win64",
            compat=False,
        )


def test_stage148_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any

def main() -> None:
    xs: Any = ["a", "b", "c"]
    s: Any = "hello"
    t: Any = (10, 20, 30)
    print(len(xs[:2]), s[1:4], t[1:][0])
"""
    py_path = tmp_path / "s148_l64.py"
    out_path = tmp_path / "s148_l64"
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
