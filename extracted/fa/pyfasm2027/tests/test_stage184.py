"""Stage 184 tests: multi-var `guard_exit` narrowing & `docx` `(ET.Element, doc)` constructors."""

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
def test_stage184_multi_guard_exit_and_docx_element_ctors_win64(tmp_path: Path) -> None:
    src = """
import xml.etree.ElementTree as ET
from datetime import date
import docx
from docx.table import Table as DocxTable
from docx.text.paragraph import Paragraph as DocxParagraph

def day_diff(a: date | None, b: date | None) -> int:
    if not a or not b or a > b:
        return -1
    return (b - a).days

def main() -> None:
    el: ET.Element = ET.fromstring("<p>hi</p>")
    doc = docx.Document()
    p = DocxParagraph(el, doc)
    t = DocxTable(el, doc)
    print(
        day_diff(date(2026, 1, 1), date(2026, 1, 16)),
        day_diff(None, date(2026, 1, 16)),
        day_diff(date(2026, 2, 1), date(2026, 1, 1)),
        len(p.text),
        len(t.rows),
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s184_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "15 -1 -1 0 0"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage184_strict_multi_guard_exit_and_rejects_docx_el(tmp_path: Path) -> None:
    src_ok = """
from datetime import date

def day_diff(a: date | None, b: date | None) -> int:
    if a is None or b is None or a > b:
        return -1
    return (b - a).days

def main() -> None:
    print(day_diff(date(2026, 5, 1), date(2026, 5, 8)))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s184_strict", src_ok, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "7"

    src_bad = """
import xml.etree.ElementTree as ET
import docx
from docx.text.paragraph import Paragraph as DocxParagraph

def main() -> None:
    el: ET.Element = ET.fromstring("<p/>")
    doc = docx.Document()
    _p = DocxParagraph(el, doc)
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src_bad,
            filename="strict_docx_el.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage184_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import xml.etree.ElementTree as ET
from datetime import date
import docx
from docx.text.paragraph import Paragraph as DocxParagraph

def diff_days(a: date | None, b: date | None) -> int:
    if not a or not b or a > b:
        return -1
    return (b - a).days

def main() -> None:
    el: ET.Element = ET.fromstring("<p/>")
    doc = docx.Document()
    p = DocxParagraph(el, doc)
    print(diff_days(date(2026, 1, 1), date(2026, 1, 5)), len(p.text))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s184_linux.py"
    elf = tmp_path / "s184_linux.elf"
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
