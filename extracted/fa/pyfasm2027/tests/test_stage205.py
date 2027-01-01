"""Stage 205 tests: compat `open(Path(...))` and `ttk.Frame` `relief`/`borderwidth`."""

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
def test_stage205_open_path_and_ttk_frame_relief_win64(tmp_path: Path) -> None:
    target = (tmp_path / "cfg.txt").as_posix()
    src = f"""
from pathlib import Path
import tkinter as tk
from tkinter import ttk

def main() -> None:
    p = Path("{target}")
    with open(p, "w", encoding="utf-8") as fw:
        fw.write("saved")
    with open(p, "r", encoding="utf-8") as fr:
        data: str = fr.read()
    win = tk.Tk()
    frm = ttk.Frame(win, relief="solid", borderwidth=1, padding=5)
    print(data, frm.widget_kind)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s205_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "saved frame"


def test_stage205_strict_rejects_open_path() -> None:
    src = """
from pathlib import Path

def main() -> None:
    p = Path("x.txt")
    with open(p, "r") as f:
        print(f.read())
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_open_path.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage205_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from pathlib import Path

def main() -> None:
    p = Path("/tmp/nonexistent_s205.txt")
    with open(p, "r") as f:
        print(f.read())

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s205_linux.py"
    elf = tmp_path / "s205_linux.elf"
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
