"""Stage 181 tests: `TableStyle` heterogeneous literal (`--compat`) & `datetime` methods."""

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
def test_stage181_tablestyle_literal_and_datetime_methods_win64(tmp_path: Path) -> None:
    src = """
from datetime import date, datetime, time
from reportlab.platypus import Paragraph, Table, TableStyle

def main() -> None:
    dt: datetime = datetime.strptime("2026-12-25 14:30:05", "%Y-%m-%d %H:%M:%S")
    d: date = dt.date()
    t: time = dt.time()
    dt2: datetime = datetime.combine(d, t)
    wrap_table = Table([[Paragraph("X")]], colWidths=[80.0])
    wrap_table.setStyle(
        TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ])
    )
    print(d.isoformat(), t.isoformat(), dt2.isoformat(" "), len(wrap_table.colWidths))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s181_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2026-12-25 14:30:05 2026-12-25 14:30:05 1"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage181_strict_datetime_and_rejects_bad_tablestyle(tmp_path: Path) -> None:
    src_dt = """
from datetime import datetime

def main() -> None:
    dt: datetime = datetime.strptime("2026-05-09", "%Y-%m-%d")
    print(dt.date().isoformat(), dt.time().isoformat())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s181_strict_dt", src_dt, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2026-05-09 00:00:00"

    src_ts = """
from reportlab.platypus import TableStyle

def main() -> None:
    _s = TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PAD", (0, 0), (-1, -1), 2)])
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src_ts,
            filename="strict_ts.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage181_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from datetime import datetime
from reportlab.platypus import TableStyle

def main() -> None:
    dt: datetime = datetime.strptime("2026-01-02 03:04:05", "%Y-%m-%d %H:%M:%S")
    _s = TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("PAD", (0, 0), (-1, -1), 1)])
    print(dt.date().isoformat())

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s181_linux.py"
    elf = tmp_path / "s181_linux.elf"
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
