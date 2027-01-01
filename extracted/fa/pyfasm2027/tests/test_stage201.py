"""Stage 201 tests: `Path.read_text`/`write_text` `errors=` & `ttk.Scrollbar(orient=...)`."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file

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
def test_stage201_path_errors_and_scrollbar_orient_win64(tmp_path: Path) -> None:
    sample = (tmp_path / "sample.txt").as_posix()
    src = f"""
from pathlib import Path
import tkinter as tk
from tkinter import ttk

def main() -> None:
    p = Path("{sample}")
    p.write_text("hello", encoding="utf-8", errors="ignore")
    txt: str = p.read_text(encoding="utf-8", errors="replace")
    win = tk.Tk()
    sb = ttk.Scrollbar(win, orient=tk.VERTICAL)
    print(txt, sb.orientation)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s201_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "hello vertical"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage201_strict_path_errors_validation(tmp_path: Path) -> None:
    sample = (tmp_path / "bad.txt").as_posix()
    src = f"""
from pathlib import Path

def main() -> None:
    p = Path("{sample}")
    p.write_text("ok", encoding="utf-8", errors="bad")

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s201_strict", src, compat=False)
    assert proc.returncode == 38
    assert "LookupError" in proc.stderr


def test_stage201_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from pathlib import Path

def main() -> None:
    p = Path("/tmp/nonexistent_s201.txt")
    print(p.name)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s201_linux.py"
    elf = tmp_path / "s201_linux.elf"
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
