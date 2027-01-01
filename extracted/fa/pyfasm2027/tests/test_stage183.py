"""Stage 183 tests: `date`/`time`/`datetime` comparisons, `replace`, & `docx` properties."""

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
def test_stage183_date_ops_and_docx_props_win64(tmp_path: Path) -> None:
    src = """
from datetime import date, datetime, time
import docx

def main() -> None:
    d1: date = date(2025, 3, 10)
    d2: date = date(2026, 3, 15)
    d_adj: date = d1.replace(year=d2.year)
    dt1: datetime = datetime(2026, 1, 1, 8, 0, 0)
    dt2: datetime = datetime(2026, 1, 1, 9, 0, 0)
    t1: time = time(7, 30, 0)
    t2: time = time(8, 0, 0)
    doc = docx.Document()
    cp = doc.core_properties
    sec_n: int = len(doc.sections)
    kids_n: int = len(doc.element.body.iterchildren())
    print(
        1 if d1 < d2 else 0,
        1 if d2 > d1 else 0,
        (d2 - d_adj).days,
        1 if dt1 < dt2 else 0,
        1 if t1 < t2 else 0,
        len(cp.title),
        sec_n,
        kids_n,
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s183_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 1 5 1 1 0 1 0"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage183_strict_date_comparisons_and_diff(tmp_path: Path) -> None:
    src = """
from datetime import date

def main() -> None:
    a: date = date(2024, 1, 1)
    b: date = date(2024, 1, 11)
    print(1 if a <= b and a != b else 0, (b - a).days, b.replace(month=2).isoformat())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s183_strict", src, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 10 2024-02-11"


def test_stage183_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from datetime import date
import docx

def main() -> None:
    a: date = date(2025, 5, 1)
    b: date = date(2025, 5, 9)
    doc = docx.Document()
    print(1 if a < b else 0, (b - a).days, len(doc.sections))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s183_linux.py"
    elf = tmp_path / "s183_linux.elf"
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
