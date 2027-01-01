"""Stage 195 tests: compat `ET.fromstring(bytes)` and `ttk.Frame(..., padding=...)`."""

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
def test_stage195_et_fromstring_bytes_and_ttk_frame_padding_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
import xml.etree.ElementTree as ET

def main() -> None:
    raw: bytes = b"<root><title>Hello</title></root>"
    root_el = ET.fromstring(raw)
    t_el = root_el.find("title")
    txt: str = t_el.text if t_el is not None else "MISS"
    win = tk.Tk()
    frm = ttk.Frame(win, padding=10)
    print(root_el.tag, txt, frm.widget_kind)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s195_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "root Hello frame"


def test_stage195_strict_rejects_et_fromstring_bytes() -> None:
    src = """
import xml.etree.ElementTree as ET

def main() -> None:
    raw: bytes = b"<root/>"
    el: ET.Element = ET.fromstring(raw)
    print(el.tag)
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_et_bytes.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage195_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import xml.etree.ElementTree as ET

def main() -> None:
    el = ET.fromstring(b"<doc><name>ok</name></doc>")
    print(el.tag)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s195_linux.py"
    elf = tmp_path / "s195_linux.elf"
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
