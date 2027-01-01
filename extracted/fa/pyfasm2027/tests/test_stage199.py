"""Stage 199 tests: compat `re.finditer(bytes, bytes)` and `tk.Listbox` kwargs."""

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
def test_stage199_re_finditer_bytes_and_listbox_kwargs_win64(tmp_path: Path) -> None:
    src = """
import re
import tkinter as tk

def main() -> None:
    data: bytes = b"abc 123 def 456"
    hits: list[str] = []
    for m in re.finditer(b"[0-9]+", data):
        hits.append(m.group(0))
    win = tk.Tk()
    lb = tk.Listbox(
        win,
        font=("Segoe UI", 10),
        selectmode=tk.SINGLE,
        height=7,
        exportselection=False,
    )
    lb.insert(tk.END, "SUM")
    print(",".join(hits), lb.size())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s199_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "123,456 1"


def test_stage199_strict_rejects_re_finditer_bytes() -> None:
    src = """
import re

def main() -> None:
    for m in re.finditer(b"a+", b"aaa"):
        print(m.group(0))
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_re_bytes.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage199_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import re

def main() -> None:
    n: int = 0
    for _m in re.finditer(b"[a-z]+", b"hello 42 world"):
        n += 1
    print(n)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s199_linux.py"
    elf = tmp_path / "s199_linux.elf"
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
