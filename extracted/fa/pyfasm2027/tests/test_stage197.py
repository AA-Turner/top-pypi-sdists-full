"""Stage 197 tests: compat `IfExp` constant short-circuit & `ttk` `bootstyle` kwargs."""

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
def test_stage197_ifexp_short_circuit_and_ttk_bootstyle_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    title: str = "Report"
    decoded: str = title.decode("utf-8", "ignore") if isinstance(title, bytes) else str(title)
    win = tk.Tk()
    b = ttk.Button(win, text="OK", bootstyle="primary")
    lbl = ttk.Label(win, text=decoded, bootstyle="info")
    cb = ttk.Checkbutton(win, text="Flag", bootstyle="success")
    print(decoded, b.text, lbl.text, cb.text)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s197_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "Report OK Report Flag"


def test_stage197_strict_does_not_skip_dead_ifexp_branch() -> None:
    src = """
def main() -> None:
    title: str = "Report"
    out: str = title.decode("utf-8") if isinstance(title, bytes) else str(title)
    print(out)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_ifexp_dead.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage197_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    t: str = "Doc"
    s: str = t.decode("utf-8") if isinstance(t, bytes) else str(t)
    print(s)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s197_linux.py"
    elf = tmp_path / "s197_linux.elf"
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
