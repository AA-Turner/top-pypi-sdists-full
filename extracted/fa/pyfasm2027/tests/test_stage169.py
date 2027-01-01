"""Stage 169 tests: `subprocess.Popen[bytes]` type rewrite & nested `sort(key=...)` annotation."""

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
def test_stage169_popen_generic_and_sort_key_nested_win64(tmp_path: Path) -> None:
    src = """
import subprocess
from typing import Any

def maybe_spawn(flag: bool) -> subprocess.Popen[bytes] | None:
    if flag:
        return None
    return None

def sort_rows(rows: list[list[Any]], col_idx: int) -> list[list[Any]]:
    def key_fn(row):
        val = row[col_idx] if col_idx < len(row) else ""
        return str(val).lower()

    rows.sort(key=key_fn, reverse=False)
    return rows

def main() -> None:
    p: subprocess.Popen[bytes] | None = maybe_spawn(False)
    rows: list[list[Any]] = [["pear"], ["Apple"], ["banana"]]
    out = sort_rows(rows, 0)
    print(1 if p is None else 0, out[0][0], out[1][0], out[2][0])

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s169_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 Apple banana pear"


def test_stage169_strict_rejects_unannotated_nested_sort_key() -> None:
    src = """
def sort_items(xs: list[list[int]]) -> None:
    def key_fn(row):
        return row[0]

    xs.sort(key=key_fn)
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_key.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage169_linux64_cross_compile_popen_and_sort_key(tmp_path: Path) -> None:
    src = """
import subprocess
from typing import Any

def maybe_proc() -> subprocess.Popen[bytes] | None:
    return None

def main() -> None:
    rows: list[list[Any]] = [["z"], ["a"]]
    def k(row):
        return str(row[0])

    rows.sort(key=k)
    p = maybe_proc()
    print(1 if p is None else 0, rows[0][0])

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s169_linux.py"
    elf = tmp_path / "s169_linux.elf"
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
