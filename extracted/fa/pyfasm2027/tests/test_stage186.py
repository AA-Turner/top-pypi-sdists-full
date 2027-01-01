"""Stage 186 tests: `expected=Any` ternary boxing (`--compat`) & `docx` `_element`/`part.rels`."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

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
def test_stage186_any_ternary_and_docx_element_win64(tmp_path: Path) -> None:
    src = """
from typing import Any
import docx
from docx.text.paragraph import Paragraph as DocxParagraph

def safe_avg(nums: list[float]) -> Any:
    return sum(nums) / len(nums) if nums else "#DIV/0!"

def main() -> None:
    doc = docx.Document()
    p = DocxParagraph("Hi")
    has_ppr: int = 1 if p._element.pPr is not None else 0
    cnt: int = 0
    for _ch in p._element:
        cnt += 1
    rel_n: int = len(doc.part.rels)
    print(str(safe_avg([10.0, 20.0])), str(safe_avg([])), has_ppr, cnt, rel_n)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s186_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "15 #DIV/0! 0 0 0" or proc.stdout.strip() == "15.0 #DIV/0! 0 0 0"


def test_stage186_strict_rejects_mixed_ternary() -> None:
    src = """
def f(flag: bool) -> float:
    return 1.5 if flag else "bad"
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(
            src,
            filename="strict_ternary.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage186_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any
import docx
from docx.text.paragraph import Paragraph as DocxParagraph

def safe_avg(nums: list[float]) -> Any:
    return sum(nums) / len(nums) if nums else "#DIV/0!"

def main() -> None:
    doc = docx.Document()
    p = DocxParagraph("Hi")
    print(str(safe_avg([])), len(doc.part.rels), 1 if p._element.pPr is None else 0)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s186_linux.py"
    elf = tmp_path / "s186_linux.elf"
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
