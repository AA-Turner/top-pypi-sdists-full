"""Stage 103 tests: UTF-8 BOM fix, Counter, time.strftime, functools, tkinter, ImageEnhance."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
) -> str:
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
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage103_utf8_bom_entry_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s103_bom",
        '\ufeffdef main() -> None:\n'
        '    print("bom-ok")\n\n'
        'if __name__ == "__main__":\n'
        '    main()\n',
    )
    assert out == "bom-ok"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage103_stdlib_counter_strftime_functools_tk_pil_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s103_stdlib",
        """
import collections
import contextlib
import functools
import time
import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageEnhance

def main() -> None:
    c = collections.Counter(["a", "b", "a", "c", "a", "b"])
    top = c.most_common(2)
    print(c.total(), top[0][0], top[0][1], top[1][0], top[1][1])

    print(
        time.strftime("%Y-%m-%d %H:%M:%S", 0.0),
        time.strftime("%Y-%m-%d %H:%M:%S", 1700000000.0),
    )

    print(
        functools.reduce(0, [1, 2, 3, 4], "+"),
        functools.reduce(1, [2, 3, 4], "*"),
        functools.cached_property(7),
    )

    ctx = contextlib.contextmanager(0)
    ctx.close()

    f = tkfont.Font("Arial", 10)
    cb = tk.Checkbutton(None, "Opt", False)
    sc = tk.Scale(None, 0.0, 100.0, 25.0)
    print(f.measure("Hello"), cb.invoke(), int(sc.get()), tk.ROUND, tk.LAST)

    img = Image.new("RGBA", (2, 2), (100, 100, 100, 255))
    bright = ImageEnhance.Brightness(img).enhance(2.0)
    px = bright.getpixel_packed(0, 0)
    r = (px >> 16) & 255
    print(r)

if __name__ == "__main__":
    main()
""",
    )
    lines = out.splitlines()
    assert lines[0] == "6 a 3 b 2"
    assert lines[1] == "1970-01-01 00:00:00 2023-11-14 22:13:20"
    assert lines[2] == "10 24 7"
    assert lines[3] == "30 True 25 round last"
    assert lines[4] == "200"


def test_stage103_linux64_cross_compile() -> None:
    src = """\ufeffimport collections
import time
from PIL import Image, ImageEnhance

def main() -> None:
    c = collections.Counter(["x", "x", "y"])
    img = Image.new("RGBA", (2, 2), (50, 50, 50, 255))
    b = ImageEnhance.Brightness(img).enhance(2.0)
    print(c.total(), time.strftime("%Y", 0.0), b.width)
"""
    _, emit_res = compile_to_asm(
        src, filename="s103_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
