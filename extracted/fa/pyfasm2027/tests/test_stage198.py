"""Stage 198 tests: pure-IR `str.istitle()` and `ttk.Combobox` kwargs/sync."""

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
def test_stage198_str_istitle_and_combobox_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def b(v: bool) -> int:
    return 1 if v else 0

def main() -> None:
    win = tk.Tk()
    sv = tk.StringVar()
    cb = ttk.Combobox(
        win, textvariable=sv, values=["All", "Math", "Text"], state="readonly", width=20
    )
    cb.current(1)
    print(
        b("Hello World".istitle()),
        b("123Abc".istitle()),
        b("Hello-World".istitle()),
        b("HELLO".istitle()),
        b("hello".istitle()),
        b("hEllo".istitle()),
        b("".istitle()),
        b("123".istitle()),
        sv.get(),
        cb.get(),
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s198_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 1 1 0 0 0 0 0 Math Math"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage198_strict_str_istitle_and_arity(tmp_path: Path) -> None:
    ok_src = """
def main() -> None:
    print(1 if "Pyfasm Compiler".istitle() else 0, 1 if "bad Case".istitle() else 0)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s198_strict", ok_src, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 0"

    with pytest.raises(CompileTypeError):
        compile_to_asm(
            'def main() -> None:\n    print("Ab".istitle(1))\n',
            filename="strict_istitle_arg.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage198_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    print(1 if "Title Case".istitle() else 0)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s198_linux.py"
    elf = tmp_path / "s198_linux.elf"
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
