"""Stage 202 tests: pure-IR `bytes.fromhex()` and `ttk.Scrollbar(command=...)`."""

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
def test_stage202_bytes_fromhex_and_ttk_scrollbar_cmd_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    b1: bytes = bytes.fromhex("48 65 6c6c6f\\n21")
    b2: bytes = bytes.fromhex("0A ff")
    b3: bytes = bytes.fromhex("")
    win = tk.Tk()
    dlg = Dlg(win)
    print(b1.decode(), b2.hex(), len(b3), dlg.orient_val)

class Dlg(tk.Toplevel):
    orient_val: str

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self._lb = tk.Listbox(self)
        vsb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self._lb.yview)
        self.orient_val = vsb.orientation

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s202_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "Hello! 0aff 0 vertical"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage202_strict_bytes_fromhex_and_invalid(tmp_path: Path) -> None:
    ok_src = """
def main() -> None:
    print(bytes.fromhex("de AD").hex())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s202_strict_ok", ok_src, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "dead"

    for idx, bad in enumerate(("a", "0 a", "zz")):
        bad_src = f"""
def main() -> None:
    print(bytes.fromhex("{bad}").hex())

if __name__ == "__main__":
    main()
"""
        proc_bad = _build_and_run(tmp_path, f"s202_strict_bad_{idx}", bad_src, compat=False)
        assert proc_bad.returncode == 7, (bad, proc_bad.returncode, proc_bad.stderr)


def test_stage202_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    b: bytes = bytes.fromhex("41 42")
    print(b.decode())

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s202_linux.py"
    elf = tmp_path / "s202_linux.elf"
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
