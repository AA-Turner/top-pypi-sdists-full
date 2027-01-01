"""Stage 200 tests: compat `.decode(enc, errors=...)` and 2->3 font tuple widening."""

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
def test_stage200_decode_kwargs_and_font_tuple_widen_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk

class Cfg:
    FONT = ("Segoe UI", 10)

def main() -> None:
    s: str = "hello"
    s2: str = s.decode("utf-16le", errors="ignore")
    b: bytes = b"world"
    b2: str = b.decode("cp1251", errors="ignore")
    win = tk.Tk()
    lb = tk.Listbox(win, font=Cfg.FONT, height=5)
    lb.insert(tk.END, s2)
    print(s2, b2, lb.size())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s200_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "hello world 1"


def test_stage200_strict_rejects_decode_kwargs() -> None:
    src = """
def main() -> None:
    b: bytes = b"hi"
    print(b.decode("utf-8", errors="ignore"))
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_decode_kw.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage200_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    b: bytes = b"ok"
    s: str = b.decode("cp1251", errors="ignore")
    print(s.decode("utf-16le", errors="ignore"))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s200_linux.py"
    elf = tmp_path / "s200_linux.elf"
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
