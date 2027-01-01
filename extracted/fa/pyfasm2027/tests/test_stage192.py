"""Stage 192 tests: pure-IR `dict.copy()` and `docx` `Table._tbl` / `Row._tr`."""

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
def test_stage192_dict_copy_and_docx_table_xml_win64(tmp_path: Path) -> None:
    src = """
import docx

def main() -> None:
    d: dict[str, int] = {"a": 1, "b": 2}
    dc: dict[str, int] = d.copy()
    dc["a"] = 99
    dc["c"] = 3
    m: dict[tuple[int, int], str] = {(0, 1): "=SUM(A1)", (1, 0): "=B1"}
    mc: dict[tuple[int, int], str] = m.copy()
    mc[(0, 1)] = "=CHANGED"
    empty: dict[str, int] = {}
    ec: dict[str, int] = empty.copy()
    doc = docx.Document()
    tbl = doc.add_table(2, 2)
    has_pr: int = 1 if tbl._tbl.tblPr is not None else 0
    print(
        d["a"],
        dc["a"],
        len(d),
        len(dc),
        m[(0, 1)],
        mc[(0, 1)],
        len(ec),
        tbl._tbl.tag,
        tbl.rows[0]._tr.tag,
        has_pr,
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s192_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 99 2 3 =SUM(A1) =CHANGED 0 tbl tr 0"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage192_strict_dict_copy_and_arity_check(tmp_path: Path) -> None:
    ok_src = """
def main() -> None:
    d: dict[str, int] = {"x": 10}
    c: dict[str, int] = d.copy()
    c["x"] = 20
    print(d["x"], c["x"])

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s192_strict", ok_src, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "10 20"

    bad_src = """
def main() -> None:
    d: dict[str, int] = {"x": 1}
    c: dict[str, int] = d.copy(1)
    print(len(c))
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            bad_src,
            filename="strict_dict_copy_arg.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage192_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import docx

def main() -> None:
    m: dict[tuple[int, int], str] = {(1, 2): "=A1"}
    mc: dict[tuple[int, int], str] = m.copy()
    tbl = docx.table.Table(1, 1)
    print(mc[(1, 2)], tbl._tbl.tag, tbl.rows[0]._tr.tag)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s192_linux.py"
    elf = tmp_path / "s192_linux.elf"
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
