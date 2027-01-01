"""Stage 179 tests: `str.index()` (strict + compat) & ReportLab `Table`/`TableStyle` compat."""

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
def test_stage179_str_index_and_table_compat_win64(tmp_path: Path) -> None:
    src = """
from typing import Any
from reportlab.platypus import Flowable, Paragraph, Table, TableStyle

def main() -> None:
    expr: str = "SUM(A1:A5) + SUM(B1:B5)"
    i1: int = expr.index("(")
    i2: int = expr.index("(", i1 + 1)
    i3: int = expr.index("SUM", 10, 20)
    data_matrix: list[list[Any]] = [[Paragraph("A"), Paragraph("B")]]
    cmds: list[tuple] = []
    cmds.append(("SPAN", (0, 0), (1, 0)))
    t_style = [("PAD", (0, 0), (-1, -1), 3)]
    t_style.extend(cmds)
    tbl = Table(data_matrix, colWidths=[50.0, 50.0], style=TableStyle(t_style))
    wrap_tbl = Table([[Paragraph("X")]], colWidths=[80.0])
    print(i1, i2, i3, len(tbl.colWidths), len(wrap_tbl.colWidths))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s179_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "3 16 13 2 1"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage179_strict_str_index_raises_and_table_rejects_bad_list(tmp_path: Path) -> None:
    src_idx = """
def main() -> None:
    s: str = "abc"
    print(s.index("z"))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s179_idx_err", src_idx, compat=False)
    assert proc.returncode == 7

    src_tbl = """
from reportlab.platypus import Paragraph, Table

def main() -> None:
    tbl = Table([[Paragraph("X")]])
    print(len(tbl.colWidths))
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src_tbl,
            filename="strict_tbl.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage179_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from reportlab.platypus import Paragraph, Table, TableStyle

def main() -> None:
    s: str = "FUNC(1, 2)"
    pos: int = s.index("(")
    cmds: list[tuple] = []
    cmds.append(("GRID", (0, 0), (-1, -1), 1))
    tbl = Table([[Paragraph("OK")]], colWidths=[40.0], style=TableStyle(cmds))
    print(pos, len(tbl.colWidths))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s179_linux.py"
    elf = tmp_path / "s179_linux.elf"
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
