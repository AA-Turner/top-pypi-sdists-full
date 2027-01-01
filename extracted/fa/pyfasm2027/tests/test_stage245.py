"""Stage 245 tests: CTkBaseClass config kwargs/winfo_containing, Event.state, and Path -> str."""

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
def test_stage245_config_kwargs_event_state_and_path_to_str_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from pathlib import Path

def take_str(p: str) -> str:
    return "P:" + p

def main() -> None:
    root = tk.Tk()
    frame = tk.Frame(root)
    frame.config(
        bg="#2563eb",
        bd=3,
        relief=tk.SOLID,
        highlightbackground="#000000",
        insertbackground="#111111",
        padx=6,
        pady=4,
        spacing1=2,
        spacing2=1,
        spacing3=2,
    )
    hit = frame.winfo_containing(10, 20)
    ev = tk.Event(state=0x0101)
    p = Path("book.xlsx")
    print(
        frame.cget("bg"),
        frame.cget_int("bd"),
        frame.pad_l,
        frame.pad_t,
        hit is None,
        ev.state & 0x0001,
        take_str(p),
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s245_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "#2563eb 3 6 4 True 1 P:book.xlsx"


def test_stage245_strict_rejects_path_to_user_str_param() -> None:
    src = """
from pathlib import Path

def take_str(p: str) -> str:
    return p

def main() -> None:
    p: Path = Path("a.xlsx")
    print(take_str(p))
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage245_linux64_path_to_str_cross_compile(tmp_path: Path) -> None:
    src = """
from pathlib import Path

def take_str(p: str) -> str:
    return "L:" + p

def main() -> None:
    p = Path("sheet.xlsx")
    print(take_str(p))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s245_linux64.py"
    elf = tmp_path / "s245_linux64"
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
    data = res.assemble_result.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
