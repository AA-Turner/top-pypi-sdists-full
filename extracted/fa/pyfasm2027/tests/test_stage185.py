"""Stage 185 tests: `date ± timedelta` & caller-based `param: Any` class specialization."""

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
def test_stage185_date_timedelta_and_any_param_spec_win64(tmp_path: Path) -> None:
    src = """
from datetime import date, timedelta
from typing import Any
import docx
from docx.text.paragraph import Paragraph as DocxParagraph

class Conv:
    @classmethod
    def run(cls) -> str:
        doc = docx.Document()
        p = DocxParagraph("Hello", "Heading 1")
        return cls._fmt(p, doc)

    @classmethod
    def _fmt(cls, p: Any, doc: Any) -> str:
        st_name: str = p.style.name if p.style else "Normal"
        _n: int = len(doc.sections)
        return st_name

def main() -> None:
    d0: date = date(2026, 3, 1)
    prev_d: date = d0 - timedelta(days=1)
    next_d: date = d0 + timedelta(days=10)
    print(prev_d.isoformat(), next_d.isoformat(), Conv.run())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s185_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2026-02-28 2026-03-11 Heading 1"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage185_strict_date_sub_and_add_timedelta(tmp_path: Path) -> None:
    src = """
from datetime import date, timedelta

def main() -> None:
    d: date = date(2024, 3, 1)
    prev_d: date = d - timedelta(days=1)
    next_d: date = prev_d + timedelta(days=2)
    print(prev_d.isoformat(), next_d.isoformat())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s185_strict", src, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2024-02-29 2024-03-02"


def test_stage185_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from datetime import date, timedelta

def main() -> None:
    d: date = date(2025, 1, 1) - timedelta(days=1)
    print(d.isoformat())

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s185_linux.py"
    elf = tmp_path / "s185_linux.elf"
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
