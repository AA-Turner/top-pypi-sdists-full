"""Stage 196 tests: compat `isinstance(..., bytes/set/tuple)` & `ttk.Checkbutton(variable=...)`."""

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
def test_stage196_isinstance_bytes_and_checkbutton_var_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    b: bytes = b"hi"
    s: str = "ok"
    t: tuple[int, int] = (1, 2)
    st: set[int] = {3}
    win = tk.Tk()
    var = tk.BooleanVar(value=False)
    cb = ttk.Checkbutton(win, text="Match case", variable=var)
    before: int = 1 if var.get() else 0
    cb.invoke()
    after: int = 1 if var.get() else 0
    print(
        1 if isinstance(b, bytes) else 0,
        1 if isinstance(s, bytes) else 0,
        1 if isinstance(t, tuple) else 0,
        1 if isinstance(st, set) else 0,
        1 if isinstance(s, (str, bytes)) else 0,
        before,
        after,
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s196_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 0 1 1 1 0 1"


def test_stage196_strict_rejects_isinstance_bytes() -> None:
    src = """
def check(x: bytes) -> bool:
    return isinstance(x, bytes)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_isinstance_bytes.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage196_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    b: bytes = b"abc"
    print(1 if isinstance(b, bytes) else 0)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s196_linux.py"
    elf = tmp_path / "s196_linux.elf"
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
