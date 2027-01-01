"""Stage 190 tests: transitive `Any`-param specialization & `Optional[date]` binop unwrap."""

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
def test_stage190_transitive_any_spec_and_opt_date_sub_win64(tmp_path: Path) -> None:
    src = """
from datetime import date
from typing import Any
import docx

def parse_d(tag: int) -> date | None:
    if tag == 1:
        return date(2026, 3, 20)
    if tag == 2:
        return date(2026, 3, 10)
    return None

class Reader:
    @classmethod
    def run(cls) -> int:
        doc = docx.Document()
        return cls._mid(doc)

    @classmethod
    def _mid(cls, doc: Any) -> int:
        return cls._leaf(doc)

    @classmethod
    def _leaf(cls, doc: Any) -> int:
        return len(doc.part.rels)

def main() -> None:
    diff: int = (parse_d(1) - parse_d(2)).days if parse_d(1) and parse_d(2) else -1
    miss: int = (parse_d(1) - parse_d(0)).days if parse_d(1) and parse_d(0) else -1
    print(diff, miss, Reader.run())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s190_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "10 -1 0"


def test_stage190_strict_rejects_opt_date_sub() -> None:
    src = """
from datetime import date

def diff(a: date | None, b: date | None) -> int:
    return (a - b).days
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_opt_date_sub.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage190_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from datetime import date

def pd(x: int) -> date | None:
    return date(2026, 1, x) if x > 0 else None

def main() -> None:
    d: int = (pd(10) - pd(4)).days if pd(10) and pd(4) else -1
    print(d)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s190_linux.py"
    elf = tmp_path / "s190_linux.elf"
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
